import csv
import io
import re
from datetime import datetime
from functools import wraps
from urllib.parse import urlparse

from flask import abort, flash, redirect, request, url_for, Response
from flask_login import current_user

from models import db, ActivityLog, Machine, WorkOrder, User, utcnow


def admin_required(view):
    """Restrict route strictly to authenticated, active administrators."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            flash("Please sign in to access this page.", "warning")
            return redirect(url_for("auth.login", next=request.full_path))
        if not current_user.is_active:
            abort(403)
        if not current_user.is_admin:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def technician_required(view):
    """Restrict route strictly to authenticated, active technicians."""
    @wraps(view)
    def wrapped(*args, **kwargs):
        if not current_user.is_authenticated:
            flash("Please sign in to access this page.", "warning")
            return redirect(url_for("auth.login", next=request.full_path))
        if not current_user.is_active:
            abort(403)
        if not current_user.is_technician:
            abort(403)
        return view(*args, **kwargs)
    return wrapped


def is_safe_redirect_url(target: str | None) -> bool:
    """Prevent open-redirect vulnerabilities on login `next` parameter."""
    if not target:
        return False
    parsed = urlparse(target)
    return (not parsed.netloc and not parsed.scheme) and target.startswith("/") and not target.startswith("//")


def log_activity(
    action: str,
    description: str,
    entity_type: str | None = None,
    entity_id: str | None = None,
    user: User | None = None,
) -> None:
    """Record an audit log entry without failing the calling request."""
    try:
        actor = user if user is not None else (current_user if current_user.is_authenticated else None)
        entry = ActivityLog(
            user_id=actor.id if actor else None,
            action=action,
            entity_type=entity_type,
            entity_id=str(entity_id) if entity_id is not None else None,
            description=description[:300],
            ip_address=request.remote_addr if request else None,
            created_at=utcnow(),
        )
        db.session.add(entry)
    except Exception:
        pass


def generate_next_code(model, field_name: str, prefix: str, pad: int = 3) -> str:
    """Generate the next sequential human-readable code (e.g., MCH-101, TECH-101, WO-2026-001)."""
    column = getattr(model, field_name)
    existing = db.session.query(column).filter(column.like(f"{prefix}%")).all()
    max_num = 0
    pattern = re.compile(rf"^{re.escape(prefix)}(\d+)$")
    for (val,) in existing:
        if not val:
            continue
        match = pattern.match(val.strip())
        if match:
            max_num = max(max_num, int(match.group(1)))
    next_num = max_num + 1
    return f"{prefix}{str(next_num).zfill(pad)}"


def generate_work_order_id() -> str:
    year = datetime.now().year
    prefix = f"WO-{year}-"
    return generate_next_code(WorkOrder, "order_id", prefix, pad=3)


def generate_machine_id() -> str:
    return generate_next_code(Machine, "machine_id", "MCH-", pad=3)


def generate_tech_id() -> str:
    return generate_next_code(User, "tech_id", "TECH-", pad=3)


def sync_machine_status_for_work_order(work_order: WorkOrder, previous_status: str | None = None) -> None:
    """Keep machine status synchronized with critical maintenance lifecycle changes."""
    machine = work_order.machine
    if not machine:
        return

    if work_order.status == "In Progress":
        if work_order.maintenance_type == "Breakdown":
            machine.status = "Breakdown"
        elif machine.status == "Running":
            machine.status = "Under Maintenance"
    elif work_order.status == "Completed":
        # If no other active work orders remain for this machine, return it to Running
        other_active = (
            WorkOrder.query.filter(
                WorkOrder.machine_id == machine.id,
                WorkOrder.id != work_order.id,
                WorkOrder.status.in_(["Pending", "In Progress", "On Hold"]),
            ).count()
        )
        if other_active == 0 and machine.status in ("Under Maintenance", "Breakdown"):
            machine.status = "Running"
    elif work_order.status == "Pending" and work_order.maintenance_type == "Breakdown":
        if machine.status == "Running" and previous_status is None:
            machine.status = "Breakdown"


def sanitize_csv_cell(value) -> str:
    """Neutralize spreadsheet formula injection in exported CSV cells."""
    text = "" if value is None else str(value)
    if text and text[0] in ("=", "+", "-", "@", "\t", "\r"):
        return f"'{text}"
    return text


def build_csv_response(filename: str, headers: list[str], rows: list[list]) -> Response:
    """Stream a UTF-8 CSV file with safe download headers."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow([sanitize_csv_cell(h) for h in headers])
    for row in rows:
        writer.writerow([sanitize_csv_cell(cell) for cell in row])
    data = buffer.getvalue().encode("utf-8-sig")
    return Response(
        data,
        mimetype="text/csv; charset=utf-8",
        headers={
            "Content-Disposition": f'attachment; filename="{filename}"',
            "X-Content-Type-Options": "nosniff",
        },
    )


def get_badge_classes():
    """Consistent CSS class mappings for statuses and priorities across templates."""
    return {
        "machine_status": {
            "Running": "badge-success",
            "Under Maintenance": "badge-warning",
            "Breakdown": "badge-danger",
            "Inactive": "badge-muted",
        },
        "wo_status": {
            "Pending": "badge-warning",
            "In Progress": "badge-info",
            "On Hold": "badge-muted",
            "Completed": "badge-success",
            "Cancelled": "badge-danger",
        },
        "priority": {
            "Low": "badge-priority-low",
            "Medium": "badge-priority-medium",
            "High": "badge-priority-high",
            "Critical": "badge-priority-critical",
        },
    }
