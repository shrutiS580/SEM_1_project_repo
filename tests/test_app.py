import re
from datetime import date, timedelta
import pytest

import sys
import os
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from app import create_app
from config import TestingConfig
from models import db, User, Machine, WorkOrder, MaintenanceNote, ActivityLog
from utils import sanitize_csv_cell


def extract_csrf(response) -> str:
    html = response.data.decode("utf-8")
    match = re.search(r'name="csrf_token"\s+(?:type="hidden"\s+)?value="([^"]+)"', html)
    if not match:
        match = re.search(r'value="([^"]+)"\s+name="csrf_token"', html)
    assert match, f"CSRF token not found in response (status {response.status_code})"
    return match.group(1)


def login_as(client, email: str, password: str):
    page = client.get("/login")
    token = extract_csrf(page)
    return client.post(
        "/login",
        data={"csrf_token": token, "email": email, "password": password},
        follow_redirects=False,
    )


def logout(client):
    page = client.get("/profile")
    token = extract_csrf(page)
    return client.post("/logout", data={"csrf_token": token}, follow_redirects=False)


@pytest.fixture
def app():
    application = create_app(TestingConfig, seed=True)
    yield application


@pytest.fixture
def client(app):
    return app.test_client()


def test_passwords_are_hashed(app):
    with app.app_context():
        admin = User.query.filter_by(email="admin@maintainiq.local").first()
        assert admin is not None
        assert admin.password_hash != "Admin@123"
        assert admin.check_password("Admin@123")
        assert not admin.check_password("WrongPass")


def test_unauthenticated_access_redirects_to_login(client):
    for path in ["/admin/dashboard", "/admin/machines", "/admin/technicians", "/admin/work-orders", "/technician/dashboard", "/profile"]:
        resp = client.get(path, follow_redirects=False)
        assert resp.status_code == 302
        assert "/login" in resp.headers["Location"]


def test_login_logout_and_csrf_protection(client):
    # Missing CSRF token rejected
    bad_csrf = client.post("/login", data={"email": "admin@maintainiq.local", "password": "Admin@123"})
    assert bad_csrf.status_code == 400

    # Wrong password returns 401
    page = client.get("/login")
    token = extract_csrf(page)
    wrong = client.post("/login", data={"csrf_token": token, "email": "admin@maintainiq.local", "password": "badpassword"})
    assert wrong.status_code == 401

    # Valid admin login redirects to admin dashboard
    ok = login_as(client, "admin@maintainiq.local", "Admin@123")
    assert ok.status_code == 302
    assert "/admin/dashboard" in ok.headers["Location"]

    # GET logout is not allowed (405)
    assert client.get("/logout").status_code == 405

    # POST logout succeeds
    out = logout(client)
    assert out.status_code == 302
    assert "/login" in out.headers["Location"]


def test_deactivated_technician_cannot_login(client):
    resp = login_as(client, "sanjay.verma@maintainiq.local", "Tech@106")
    assert resp.status_code == 403
    assert b"deactivated" in resp.data


def test_rbac_blocks_cross_role_access(client):
    login_as(client, "rajesh.kulkarni@maintainiq.local", "Tech@101")
    for admin_path in [
        "/admin/dashboard",
        "/admin/machines",
        "/admin/machines/add",
        "/admin/technicians",
        "/admin/technicians/add",
        "/admin/work-orders",
        "/admin/maintenance-records",
        "/admin/reports",
        "/admin/reports/export/machines",
        "/admin/activity-log",
    ]:
        resp = client.get(admin_path)
        assert resp.status_code == 403, f"Technician should not access {admin_path}"

    logout(client)

    # Admin blocked from technician-only workspace
    login_as(client, "admin@maintainiq.local", "Admin@123")
    assert client.get("/technician/dashboard").status_code == 403


def test_idor_prevents_technician_viewing_or_updating_others_work_order(app, client):
    with app.app_context():
        priya = User.query.filter_by(tech_id="TECH-102").first()
        other_wo = WorkOrder.query.filter_by(technician_id=priya.id).first()
        assert other_wo is not None
        other_wo_id = other_wo.id

        # Machine assigned only to Priya / not Rajesh
        rajesh = User.query.filter_by(tech_id="TECH-101").first()
        rajesh_machine_ids = {
            w.machine_id for w in WorkOrder.query.filter_by(technician_id=rajesh.id).all()
        }
        unrelated_machine = Machine.query.filter(~Machine.id.in_(rajesh_machine_ids)).first()
        unrelated_machine_id = unrelated_machine.id

    login_as(client, "rajesh.kulkarni@maintainiq.local", "Tech@101")
    assert client.get(f"/technician/work-orders/{other_wo_id}").status_code == 403
    assert client.get(f"/technician/machines/{unrelated_machine_id}").status_code == 403

    # Also block POST status update even with valid CSRF token
    dash = client.get("/technician/dashboard")
    token = extract_csrf(dash)
    post_resp = client.post(
        f"/technician/work-orders/{other_wo_id}/status",
        data={"csrf_token": token, "status": "Completed"},
    )
    assert post_resp.status_code == 403


def test_admin_machine_crud_duplicate_and_safe_delete(app, client):
    login_as(client, "admin@maintainiq.local", "Admin@123")

    # Add a new machine
    add_page = client.get("/admin/machines/add")
    token = extract_csrf(add_page)
    create_resp = client.post(
        "/admin/machines/add",
        data={
            "csrf_token": token,
            "machine_id": "MCH-999",
            "name": "Test Laser Cutter",
            "machine_type": "CNC Lathe",
            "department": "Production",
            "location": "Hall Z - Bay 1",
            "installation_date": date.today().isoformat(),
            "status": "Running",
            "description": "Laser cutting cell for unit test verification.",
        },
        follow_redirects=True,
    )
    assert create_resp.status_code == 200
    assert b"MCH-999" in create_resp.data

    # Duplicate Machine ID (lowercase) rejected
    token = extract_csrf(client.get("/admin/machines/add"))
    dup_resp = client.post(
        "/admin/machines/add",
        data={
            "csrf_token": token,
            "machine_id": "mch-999",
            "name": "Duplicate Machine",
            "machine_type": "CNC Lathe",
            "department": "Production",
            "location": "Hall Z - Bay 2",
            "installation_date": date.today().isoformat(),
            "status": "Running",
        },
    )
    assert b"already exists" in dup_resp.data

    # Filter machines
    filt = client.get("/admin/machines?q=Laser&department=Production&status=Running")
    assert b"MCH-999" in filt.data

    # Machine with linked work orders cannot be deleted
    with app.app_context():
        linked_m = Machine.query.filter_by(machine_id="MCH-101").first()
        linked_id = linked_m.id
        unlinked_m = Machine.query.filter_by(machine_id="MCH-999").first()
        unlinked_id = unlinked_m.id

    token = extract_csrf(client.get(f"/admin/machines/{linked_id}"))
    blocked_del = client.post(f"/admin/machines/{linked_id}/delete", data={"csrf_token": token}, follow_redirects=True)
    assert b"Cannot delete MCH-101" in blocked_del.data

    # Unlinked machine can be deleted
    token = extract_csrf(client.get(f"/admin/machines/{unlinked_id}"))
    ok_del = client.post(f"/admin/machines/{unlinked_id}/delete", data={"csrf_token": token}, follow_redirects=True)
    assert b"was deleted" in ok_del.data


def test_admin_technician_lifecycle_and_toggle(app, client):
    login_as(client, "admin@maintainiq.local", "Admin@123")
    token = extract_csrf(client.get("/admin/technicians/add"))
    resp = client.post(
        "/admin/technicians/add",
        data={
            "csrf_token": token,
            "tech_id": "TECH-900",
            "name": "Neha Sharma",
            "email": "neha.sharma@maintainiq.local",
            "phone": "+91 98201 99900",
            "department": "Quality Control",
            "designation": "QC Maintenance Tech",
            "joining_date": date.today().isoformat(),
            "is_active_account": "1",
            "password": "Password900",
            "confirm_password": "Password900",
        },
        follow_redirects=True,
    )
    assert resp.status_code == 200
    assert b"Neha Sharma" in resp.data

    with app.app_context():
        neha = User.query.filter_by(tech_id="TECH-900").first()
        assert neha is not None
        neha_id = neha.id

    # Deactivate Neha
    token = extract_csrf(client.get(f"/admin/technicians/{neha_id}"))
    client.post(f"/admin/technicians/{neha_id}/toggle-status", data={"csrf_token": token})
    logout(client)

    # Confirm Neha cannot sign in when deactivated
    assert login_as(client, "neha.sharma@maintainiq.local", "Password900").status_code == 403


def test_technician_work_order_status_and_note_flow(app, client):
    with app.app_context():
        tech = User.query.filter_by(tech_id="TECH-101").first()
        wo = WorkOrder.query.filter_by(technician_id=tech.id, status="Pending").first()
        assert wo is not None
        wo_id = wo.id

    login_as(client, "rajesh.kulkarni@maintainiq.local", "Tech@101")
    detail = client.get(f"/technician/work-orders/{wo_id}")
    assert detail.status_code == 200
    token = extract_csrf(detail)

    # Update status to In Progress
    upd = client.post(
        f"/technician/work-orders/{wo_id}/status",
        data={"csrf_token": token, "status": "In Progress", "actual_hours": "1.5", "note_summary": "Started calibration check."},
        follow_redirects=True,
    )
    assert upd.status_code == 200
    assert b"In Progress" in upd.data

    # Add detailed maintenance note
    note_resp = client.post(
        f"/technician/work-orders/{wo_id}/notes",
        data={
            "csrf_token": token,
            "note_type": "Parts Replaced",
            "content": "Replaced worn torque sensor cable and verified signal continuity.",
            "parts_used": "Sensor Cable SC-12",
            "cost": "1250",
        },
        follow_redirects=True,
    )
    assert note_resp.status_code == 200
    assert b"Sensor Cable SC-12" in note_resp.data

    # Complete work order
    done = client.post(
        f"/technician/work-orders/{wo_id}/status",
        data={"csrf_token": token, "status": "Completed", "actual_hours": "2.5"},
        follow_redirects=True,
    )
    assert done.status_code == 200
    assert b"Completed" in done.data


def test_admin_dashboard_reports_and_csv_safety(client):
    login_as(client, "admin@maintainiq.local", "Admin@123")
    dash = client.get("/admin/dashboard")
    assert dash.status_code == 200
    for label in [
        b"Total Machines",
        b"Running Machines",
        b"Under Maintenance",
        b"Breakdown Machines",
        b"Total Technicians",
        b"Active Technicians",
        b"Pending Work Orders",
        b"In Progress Orders",
        b"Completed Orders",
        b"High Priority Orders",
    ]:
        assert label in dash.data

    rep = client.get("/admin/reports")
    assert rep.status_code == 200
    assert b"Technician Performance Summary" in rep.data

    for dataset in ["machines", "technicians", "work-orders", "maintenance-records"]:
        csv_resp = client.get(f"/admin/reports/export/{dataset}")
        assert csv_resp.status_code == 200
        assert "text/csv" in csv_resp.content_type

    # Formula injection neutralization check
    assert sanitize_csv_cell("=SUM(A1:A5)") == "'=SUM(A1:A5)"
    assert sanitize_csv_cell("+cmd|'/C calc'") == "'+cmd|'/C calc'"


def test_password_change_flow(client):
    login_as(client, "rajesh.kulkarni@maintainiq.local", "Tech@101")
    token = extract_csrf(client.get("/profile"))

    bad = client.post(
        "/profile",
        data={
            "csrf_token": token,
            "current_password": "WrongPassword",
            "new_password": "NewPassword99",
            "confirm_password": "NewPassword99",
        },
        follow_redirects=True,
    )
    assert b"incorrect" in bad.data

    good = client.post(
        "/profile",
        data={
            "csrf_token": token,
            "current_password": "Tech@101",
            "new_password": "NewPassword99",
            "confirm_password": "NewPassword99",
        },
        follow_redirects=True,
    )
    assert b"updated successfully" in good.data
    logout(client)

    assert login_as(client, "rajesh.kulkarni@maintainiq.local", "Tech@101").status_code == 401
    assert login_as(client, "rajesh.kulkarni@maintainiq.local", "NewPassword99").status_code == 302
