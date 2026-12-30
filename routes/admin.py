
from collections import defaultdict
from datetime import date, datetime, timedelta

from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import func, or_

from forms import MachineForm, TechnicianForm, WorkOrderForm, MaintenanceNoteForm
from models import (
    db,
    User,
    Machine,
    WorkOrder,
    MaintenanceNote,
    ActivityLog,
    DEPARTMENTS,
    MACHINE_STATUSES,
    WORK_ORDER_STATUSES,
    WORK_ORDER_PRIORITIES,
    MAINTENANCE_TYPES,
    NOTE_TYPES,
    utcnow,
)
from utils import (
    admin_required,
    build_csv_response,
    generate_machine_id,
    generate_tech_id,
    generate_work_order_id,
    log_activity,
    sync_machine_status_for_work_order,
)

admin_bp = Blueprint("admin", __name__, url_prefix="/admin")


def _month_labels(months: int = 6):
    """Return list of (year, month, label) tuples oldest -> newest."""
    today = date.today().replace(day=1)
    result = []
    y, m = today.year, today.month

    for _ in range(months):
        result.append((y, m, date(y, m, 1).strftime("%b %Y")))
        m -= 1
        if m == 0:
            m = 12
            y -= 1

    result.reverse()
    return result


def _populate_work_order_choices(
    form: WorkOrderForm,
    include_inactive_tech_id: int | None = None
):
    machines = Machine.query.order_by(Machine.machine_id.asc()).all()
    form.machine_id.choices = [
        (m.id, f"{m.machine_id} — {m.name} ({m.department})")
        for m in machines
    ]

    tech_query = User.query.filter_by(role="technician")

    if include_inactive_tech_id:
        techs = tech_query.filter(
            or_(
                User.is_active_account.is_(True),
                User.id == include_inactive_tech_id
            )
        ).order_by(User.name.asc()).all()
    else:
        techs = tech_query.filter_by(
            is_active_account=True
        ).order_by(User.name.asc()).all()

    form.technician_id.choices = [(0, "— Unassigned —")] + [
        (
            t.id,
            f"{t.name} ({t.tech_id} · {t.department})"
            + ("" if t.is_active_account else " [Inactive]")
        )
        for t in techs
    ]


# ── Dashboard ────────────────────────────────────────────────────────────────

@admin_bp.route("/dashboard")
@admin_required
def dashboard():
    stats = {
        "total_machines": Machine.query.count(),
        "running_machines": Machine.query.filter_by(status="Running").count(),
        "maintenance_machines": Machine.query.filter_by(status="Under Maintenance").count(),
        "breakdown_machines": Machine.query.filter_by(status="Breakdown").count(),
        "inactive_machines": Machine.query.filter_by(status="Inactive").count(),
        "total_technicians": User.query.filter_by(role="technician").count(),
        "active_technicians": User.query.filter_by(
            role="technician",
            is_active_account=True
        ).count(),
        "pending_wo": WorkOrder.query.filter_by(status="Pending").count(),
        "in_progress_wo": WorkOrder.query.filter_by(status="In Progress").count(),
        "on_hold_wo": WorkOrder.query.filter_by(status="On Hold").count(),
        "completed_wo": WorkOrder.query.filter_by(status="Completed").count(),
        "cancelled_wo": WorkOrder.query.filter_by(status="Cancelled").count(),
        "high_priority_wo": WorkOrder.query.filter(
            WorkOrder.priority.in_(["High", "Critical"]),
            WorkOrder.status.in_(["Pending", "In Progress", "On Hold"]),
        ).count(),
        "overdue_wo": WorkOrder.query.filter(
            WorkOrder.due_date < date.today(),
            WorkOrder.status.in_(["Pending", "In Progress", "On Hold"]),
        ).count(),
    }

    recent_activities = (
        ActivityLog.query.order_by(
            ActivityLog.created_at.desc()
        ).limit(8).all()
    )

    recent_work_orders = (
        WorkOrder.query.order_by(
            WorkOrder.created_at.desc()
        ).limit(7).all()
    )

    technicians = (
        User.query.filter_by(role="technician")
        .order_by(User.is_active_account.desc(), User.name.asc())
        .all()
    )

    tech_overview = []

    for tech in technicians:
        active_cnt = tech.assigned_work_orders.filter(
            WorkOrder.status.in_(["Pending", "In Progress", "On Hold"])
        ).count()

        completed_cnt = tech.assigned_work_orders.filter_by(
            status="Completed"
        ).count()

        tech_overview.append({
            "user": tech,
            "active_count": active_cnt,
            "completed_count": completed_cnt,
        })

    machine_status_counts = {
        s: Machine.query.filter_by(status=s).count()
        for s in MACHINE_STATUSES
    }

    priority_counts = {
        p: WorkOrder.query.filter_by(priority=p).count()
        for p in WORK_ORDER_PRIORITIES
    }

    wo_status_counts = {
        s: WorkOrder.query.filter_by(status=s).count()
        for s in WORK_ORDER_STATUSES
    }

    months = _month_labels(6)
    created_by_month = defaultdict(int)
    completed_by_month = defaultdict(int)

    all_wos = WorkOrder.query.all()

    for wo in all_wos:
        if wo.created_at:
            created_by_month[
                (wo.created_at.year, wo.created_at.month)
            ] += 1

        if wo.completed_at:
            completed_by_month[
                (wo.completed_at.year, wo.completed_at.month)
            ] += 1

    chart_data = {
        "machine_status": {
            "labels": list(machine_status_counts.keys()),
            "values": list(machine_status_counts.values()),
        },
        "priority": {
            "labels": list(priority_counts.keys()),
            "values": list(priority_counts.values()),
        },
        "wo_status": {
            "labels": list(wo_status_counts.keys()),
            "values": list(wo_status_counts.values()),
        },
        "monthly": {
            "labels": [label for _, _, label in months],
            "created": [
                created_by_month[(y, m)]
                for y, m, _ in months
            ],
            "completed": [
                completed_by_month[(y, m)]
                for y, m, _ in months
            ],
        },
    }

    return render_template(
        "admin/dashboard.html",
        stats=stats,
        recent_activities=recent_activities,
        recent_work_orders=recent_work_orders,
        tech_overview=tech_overview,
        machine_status_counts=machine_status_counts,
        priority_counts=priority_counts,
        chart_data=chart_data,
    )


# ── Machine Management ───────────────────────────────────────────────────────

@admin_bp.route("/machines")
@admin_required
def machines():
    search = (request.args.get("q") or "").strip()
    department = (request.args.get("department") or "").strip()
    status = (request.args.get("status") or "").strip()

    query = Machine.query

    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(
                Machine.machine_id.ilike(like),
                Machine.name.ilike(like),
                Machine.machine_type.ilike(like),
                Machine.location.ilike(like),
            )
        )

    if department in DEPARTMENTS:
        query = query.filter_by(department=department)

    if status in MACHINE_STATUSES:
        query = query.filter_by(status=status)

    machine_list = query.order_by(Machine.machine_id.asc()).all()

    return render_template(
        "admin/machines.html",
        machines=machine_list,
        departments=DEPARTMENTS,
        statuses=MACHINE_STATUSES,
        filters={
            "q": search,
            "department": department,
            "status": status
        },
    )


@admin_bp.route("/machines/add", methods=["GET", "POST"])
@admin_required
def machine_add():
    form = MachineForm()

    if request.method == "GET":
        form.machine_id.data = generate_machine_id()

    if form.validate_on_submit():
        machine = Machine(
            machine_id=form.machine_id.data.strip().upper(),
            name=form.name.data.strip(),
            machine_type=form.machine_type.data,
            department=form.department.data,
            location=form.location.data.strip(),
            installation_date=form.installation_date.data,
            status=form.status.data,
            description=(form.description.data or "").strip() or None,
        )

        db.session.add(machine)

        log_activity(
            "MACHINE_CREATED",
            f"Added machine {machine.machine_id} ({machine.name}) in {machine.department}.",
            entity_type="Machine",
            entity_id=machine.machine_id,
        )

        db.session.commit()

        flash(
            f"Machine {machine.machine_id} — {machine.name} added successfully.",
            "success"
        )

        return redirect(
            url_for("admin.machine_detail", machine_pk=machine.id)
        )

    return render_template(
        "admin/machine_form.html",
        form=form,
        mode="add",
        machine=None
    )


@admin_bp.route("/machines/<int:machine_pk>")
@admin_required
def machine_detail(machine_pk):
    machine = db.get_or_404(Machine, machine_pk)

    work_orders = (
        machine.work_orders.order_by(
            WorkOrder.created_at.desc()
        ).all()
    )

    notes = (
        MaintenanceNote.query.join(WorkOrder)
        .filter(WorkOrder.machine_id == machine.id)
        .order_by(MaintenanceNote.created_at.desc())
        .all()
    )

    total_cost = sum((n.cost or 0.0) for n in notes)
    total_hours = sum((wo.actual_hours or 0.0) for wo in work_orders)

    return render_template(
        "admin/machine_detail.html",
        machine=machine,
        work_orders=work_orders,
        notes=notes,
        total_cost=total_cost,
        total_hours=total_hours,
    )


@admin_bp.route("/machines/<int:machine_pk>/edit", methods=["GET", "POST"])
@admin_required
def machine_edit(machine_pk):
    machine = db.get_or_404(Machine, machine_pk)

    form = MachineForm(
        original_machine_id=machine.machine_id,
        obj=machine
    )

    if form.validate_on_submit():
        machine.machine_id = form.machine_id.data.strip().upper()
        machine.name = form.name.data.strip()
        machine.machine_type = form.machine_type.data
        machine.department = form.department.data
        machine.location = form.location.data.strip()
        machine.installation_date = form.installation_date.data
        machine.status = form.status.data
        machine.description = (form.description.data or "").strip() or None

        log_activity(
            "MACHINE_UPDATED",
            f"Updated machine {machine.machine_id} ({machine.name}), status: {machine.status}.",
            entity_type="Machine",
            entity_id=machine.machine_id,
        )

        db.session.commit()

        flash(
            f"Machine {machine.machine_id} updated successfully.",
            "success"
        )

        return redirect(
            url_for("admin.machine_detail", machine_pk=machine.id)
        )

    return render_template(
        "admin/machine_form.html",
        form=form,
        mode="edit",
        machine=machine
    )


@admin_bp.route("/machines/<int:machine_pk>/delete", methods=["POST"])
@admin_required
def machine_delete(machine_pk):
    machine = db.get_or_404(Machine, machine_pk)
    linked_count = machine.work_orders.count()

    if linked_count > 0:
        flash(
            f"Cannot delete {machine.machine_id} because it has "
            f"{linked_count} linked work order(s). "
            "Set its status to 'Inactive' instead to preserve maintenance history.",
            "warning",
        )

        return redirect(
            url_for("admin.machine_detail", machine_pk=machine.id)
        )

    code = machine.machine_id
    name = machine.name

    db.session.delete(machine)

    log_activity(
        "MACHINE_DELETED",
        f"Deleted machine {code} ({name}).",
        entity_type="Machine",
        entity_id=code,
    )

    db.session.commit()

    flash(f"Machine {code} — {name} was deleted.", "info")

    return redirect(url_for("admin.machines"))


# ── Technician Management ────────────────────────────────────────────────────

@admin_bp.route("/technicians")
@admin_required
def technicians():
    search = (request.args.get("q") or "").strip()
    department = (request.args.get("department") or "").strip()
    status = (request.args.get("status") or "").strip()

    query = User.query.filter_by(role="technician")

    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(
                User.tech_id.ilike(like),
                User.name.ilike(like),
                User.email.ilike(like),
                User.designation.ilike(like),
                User.phone.ilike(like),
            )
        )

    if department in DEPARTMENTS:
        query = query.filter_by(department=department)

    if status == "active":
        query = query.filter_by(is_active_account=True)
    elif status == "inactive":
        query = query.filter_by(is_active_account=False)

    tech_list = (
        query.order_by(
            User.is_active_account.desc(),
            User.tech_id.asc()
        ).all()
    )

    return render_template(
        "admin/technicians.html",
        technicians=tech_list,
        departments=DEPARTMENTS,
        filters={
            "q": search,
            "department": department,
            "status": status
        },
    )


@admin_bp.route("/technicians/add", methods=["GET", "POST"])
@admin_required
def technician_add():
    form = TechnicianForm(is_create=True)

    if request.method == "GET":
        form.tech_id.data = generate_tech_id()

    if form.validate_on_submit():
        tech = User(
            tech_id=form.tech_id.data.strip().upper(),
            name=form.name.data.strip(),
            email=form.email.data.strip().lower(),
            role="technician",
            phone=form.phone.data.strip(),
            department=form.department.data,
            designation=form.designation.data.strip(),
            joining_date=form.joining_date.data,
            is_active_account=(form.is_active_account.data == "1"),
        )

        tech.set_password(form.password.data)

        db.session.add(tech)

        log_activity(
            "TECHNICIAN_CREATED",
            f"Created technician account {tech.tech_id} — {tech.name} ({tech.department}).",
            entity_type="User",
            entity_id=tech.tech_id,
        )

        db.session.commit()

        flash(
            f"Technician account {tech.tech_id} — {tech.name} created successfully.",
            "success"
        )

        return redirect(
            url_for("admin.technician_detail", tech_pk=tech.id)
        )

    return render_template(
        "admin/technician_form.html",
        form=form,
        mode="add",
        tech=None
    )


@admin_bp.route("/technicians/<int:tech_pk>")
@admin_required
def technician_detail(tech_pk):
    tech = User.query.filter_by(
        id=tech_pk,
        role="technician"
    ).first_or_404()

    # MySQL-compatible ordering:
    # Non-NULL due dates first, NULL due dates last.
    active_orders = (
        tech.assigned_work_orders.filter(
            WorkOrder.status.in_(["Pending", "In Progress", "On Hold"])
        )
        .order_by(
            WorkOrder.due_date.is_(None).asc(),
            WorkOrder.due_date.asc(),
            WorkOrder.created_at.desc()
        )
        .all()
    )

    completed_orders = (
        tech.assigned_work_orders.filter_by(status="Completed")
        .order_by(WorkOrder.completed_at.desc())
        .all()
    )

    recent_notes = (
        MaintenanceNote.query.filter_by(author_id=tech.id)
        .order_by(MaintenanceNote.created_at.desc())
        .limit(10)
        .all()
    )

    total_hours = sum(
        (wo.actual_hours or 0.0)
        for wo in completed_orders
    )

    return render_template(
        "admin/technician_detail.html",
        tech=tech,
        active_orders=active_orders,
        completed_orders=completed_orders,
        recent_notes=recent_notes,
        total_hours=total_hours,
    )


@admin_bp.route("/technicians/<int:tech_pk>/edit", methods=["GET", "POST"])
@admin_required
def technician_edit(tech_pk):
    tech = User.query.filter_by(
        id=tech_pk,
        role="technician"
    ).first_or_404()

    form = TechnicianForm(
        is_create=False,
        original_user=tech,
        obj=tech
    )

    if request.method == "GET":
        form.is_active_account.data = (
            "1" if tech.is_active_account else "0"
        )

    if form.validate_on_submit():
        tech.tech_id = form.tech_id.data.strip().upper()
        tech.name = form.name.data.strip()
        tech.email = form.email.data.strip().lower()
        tech.phone = form.phone.data.strip()
        tech.department = form.department.data
        tech.designation = form.designation.data.strip()
        tech.joining_date = form.joining_date.data
        tech.is_active_account = (
            form.is_active_account.data == "1"
        )

        if form.password.data:
            tech.set_password(form.password.data)

        log_activity(
            "TECHNICIAN_UPDATED",
            f"Updated technician {tech.tech_id} ({tech.name}).",
            entity_type="User",
            entity_id=tech.tech_id,
        )

        db.session.commit()

        flash(
            f"Technician {tech.name} updated successfully.",
            "success"
        )

        return redirect(
            url_for("admin.technician_detail", tech_pk=tech.id)
        )

    return render_template(
        "admin/technician_form.html",
        form=form,
        mode="edit",
        tech=tech
    )


@admin_bp.route("/technicians/<int:tech_pk>/toggle-status", methods=["POST"])
@admin_required
def technician_toggle_status(tech_pk):
    tech = User.query.filter_by(
        id=tech_pk,
        role="technician"
    ).first_or_404()

    tech.is_active_account = not tech.is_active_account

    state = (
        "activated"
        if tech.is_active_account
        else "deactivated"
    )

    log_activity(
        "TECHNICIAN_ACTIVATED" if tech.is_active_account else "TECHNICIAN_DEACTIVATED",
        f"Account for {tech.name} ({tech.tech_id}) was {state}.",
        entity_type="User",
        entity_id=tech.tech_id,
    )

    db.session.commit()

    flash(
        f"Technician {tech.name} has been {state}.",
        "success" if tech.is_active_account else "warning"
    )

    next_url = request.form.get("next")

    if next_url == "detail":
        return redirect(
            url_for("admin.technician_detail", tech_pk=tech.id)
        )

    return redirect(url_for("admin.technicians"))


# ── Work Order Management ────────────────────────────────────────────────────

@admin_bp.route("/work-orders")
@admin_required
def work_orders():
    search = (request.args.get("q") or "").strip()
    status = (request.args.get("status") or "").strip()
    priority = (request.args.get("priority") or "").strip()
    mtype = (request.args.get("type") or "").strip()
    tech_filter = (request.args.get("technician") or "").strip()

    query = WorkOrder.query.join(Machine)

    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(
                WorkOrder.order_id.ilike(like),
                WorkOrder.title.ilike(like),
                Machine.machine_id.ilike(like),
                Machine.name.ilike(like),
            )
        )

    if status in WORK_ORDER_STATUSES:
        query = query.filter(WorkOrder.status == status)

    if priority in WORK_ORDER_PRIORITIES:
        query = query.filter(WorkOrder.priority == priority)

    if mtype in MAINTENANCE_TYPES:
        query = query.filter(WorkOrder.maintenance_type == mtype)

    if tech_filter == "unassigned":
        query = query.filter(WorkOrder.technician_id.is_(None))
    elif tech_filter.isdigit():
        query = query.filter(
            WorkOrder.technician_id == int(tech_filter)
        )

    orders = query.order_by(WorkOrder.created_at.desc()).all()

    techs = (
        User.query.filter_by(role="technician")
        .order_by(User.name.asc())
        .all()
    )

    return render_template(
        "admin/work_orders.html",
        work_orders=orders,
        statuses=WORK_ORDER_STATUSES,
        priorities=WORK_ORDER_PRIORITIES,
        maintenance_types=MAINTENANCE_TYPES,
        technicians=techs,
        filters={
            "q": search,
            "status": status,
            "priority": priority,
            "type": mtype,
            "technician": tech_filter,
        },
    )


@admin_bp.route("/work-orders/add", methods=["GET", "POST"])
@admin_required
def work_order_add():
    form = WorkOrderForm()
    _populate_work_order_choices(form)

    if not form.machine_id.choices:
        flash(
            "Please add at least one machine before creating a work order.",
            "warning"
        )
        return redirect(url_for("admin.machine_add"))

    if request.method == "GET":
        pre_machine = request.args.get("machine_id", type=int)
        pre_tech = request.args.get("technician_id", type=int)

        if pre_machine and any(
            c[0] == pre_machine for c in form.machine_id.choices
        ):
            form.machine_id.data = pre_machine

        if pre_tech and any(
            c[0] == pre_tech for c in form.technician_id.choices
        ):
            form.technician_id.data = pre_tech

        form.due_date.data = date.today() + timedelta(days=3)

    if form.validate_on_submit():
        machine = db.get_or_404(Machine, form.machine_id.data)
        tech_id = form.technician_id.data or None

        if tech_id:
            tech = User.query.filter_by(
                id=tech_id,
                role="technician",
                is_active_account=True
            ).first()

            if not tech:
                flash(
                    "Selected technician is invalid or inactive.",
                    "danger"
                )
                return render_template(
                    "admin/work_order_form.html",
                    form=form,
                    mode="add",
                    work_order=None
                )
        else:
            tech = None

        now = utcnow()

        wo = WorkOrder(
            order_id=generate_work_order_id(),
            title=form.title.data.strip(),
            description=form.description.data.strip(),
            machine_id=machine.id,
            technician_id=tech.id if tech else None,
            created_by_id=current_user.id,
            maintenance_type=form.maintenance_type.data,
            priority=form.priority.data,
            status=form.status.data,
            due_date=form.due_date.data,
            estimated_hours=form.estimated_hours.data,
            actual_hours=form.actual_hours.data,
            started_at=now if form.status.data in ("In Progress", "Completed") else None,
            completed_at=now if form.status.data == "Completed" else None,
        )

        db.session.add(wo)
        db.session.flush()

        sync_machine_status_for_work_order(
            wo,
            previous_status=None
        )

        assignee_text = (
            f"assigned to {tech.name}"
            if tech
            else "left unassigned"
        )

        log_activity(
            "WORK_ORDER_CREATED",
            f"Created {wo.order_id} for {machine.machine_id} ({wo.priority}), {assignee_text}.",
            entity_type="WorkOrder",
            entity_id=wo.order_id,
        )

        db.session.commit()

        flash(
            f"Work Order {wo.order_id} created successfully.",
            "success"
        )

        return redirect(
            url_for("admin.work_order_detail", wo_pk=wo.id)
        )

    return render_template(
        "admin/work_order_form.html",
        form=form,
        mode="add",
        work_order=None
    )


@admin_bp.route("/work-orders/<int:wo_pk>", methods=["GET", "POST"])
@admin_required
def work_order_detail(wo_pk):
    wo = db.get_or_404(WorkOrder, wo_pk)
    note_form = MaintenanceNoteForm()

    if note_form.validate_on_submit():
        note = MaintenanceNote(
            work_order_id=wo.id,
            author_id=current_user.id,
            note_type=note_form.note_type.data,
            content=note_form.content.data.strip(),
            parts_used=(note_form.parts_used.data or "").strip() or None,
            cost=note_form.cost.data or 0.0,
        )

        db.session.add(note)
        wo.updated_at = utcnow()

        log_activity(
            "NOTE_ADDED",
            f"Added {note.note_type} note to {wo.order_id}.",
            entity_type="WorkOrder",
            entity_id=wo.order_id,
        )

        db.session.commit()

        flash("Maintenance note added.", "success")

        return redirect(
            url_for("admin.work_order_detail", wo_pk=wo.id)
        )

    total_cost = sum(
        (n.cost or 0.0)
        for n in wo.notes
    )

    return render_template(
        "admin/work_order_detail.html",
        work_order=wo,
        note_form=note_form,
        total_cost=total_cost,
    )


@admin_bp.route("/work-orders/<int:wo_pk>/edit", methods=["GET", "POST"])
@admin_required
def work_order_edit(wo_pk):
    wo = db.get_or_404(WorkOrder, wo_pk)

    form = WorkOrderForm(obj=wo)
    _populate_work_order_choices(
        form,
        include_inactive_tech_id=wo.technician_id
    )

    if request.method == "GET":
        form.technician_id.data = wo.technician_id or 0

    if form.validate_on_submit():
        previous_status = wo.status
        previous_tech_id = wo.technician_id
        machine = db.get_or_404(Machine, form.machine_id.data)

        new_tech_id = form.technician_id.data or None

        if new_tech_id:
            tech = User.query.filter_by(
                id=new_tech_id,
                role="technician"
            ).first()

            if not tech:
                flash("Selected technician is invalid.", "danger")
                return render_template(
                    "admin/work_order_form.html",
                    form=form,
                    mode="edit",
                    work_order=wo
                )

            if (
                not tech.is_active_account
                and tech.id != previous_tech_id
            ):
                flash(
                    "Cannot newly assign a work order to a deactivated technician.",
                    "danger"
                )
                return render_template(
                    "admin/work_order_form.html",
                    form=form,
                    mode="edit",
                    work_order=wo
                )
        else:
            tech = None

        wo.title = form.title.data.strip()
        wo.description = form.description.data.strip()
        wo.machine_id = machine.id
        wo.technician_id = tech.id if tech else None
        wo.maintenance_type = form.maintenance_type.data
        wo.priority = form.priority.data
        wo.status = form.status.data
        wo.due_date = form.due_date.data
        wo.estimated_hours = form.estimated_hours.data
        wo.actual_hours = form.actual_hours.data

        now = utcnow()

        if wo.status == "In Progress" and not wo.started_at:
            wo.started_at = now

        if wo.status == "Completed":
            wo.completed_at = wo.completed_at or now

            if not wo.started_at:
                wo.started_at = now

        elif previous_status == "Completed" and wo.status != "Completed":
            wo.completed_at = None

        sync_machine_status_for_work_order(
            wo,
            previous_status=previous_status
        )

        action = "WORK_ORDER_UPDATED"
        desc = f"Updated {wo.order_id} ({previous_status} → {wo.status})."

        if tech and tech.id != previous_tech_id:
            action = "WORK_ORDER_ASSIGNED"
            desc = f"Assigned {wo.order_id} to {tech.name} ({tech.tech_id})."

        elif wo.status == "Completed" and previous_status != "Completed":
            action = "WORK_ORDER_COMPLETED"
            desc = f"Marked {wo.order_id} as Completed."

        log_activity(
            action,
            desc,
            entity_type="WorkOrder",
            entity_id=wo.order_id,
        )

        db.session.commit()

        flash(
            f"Work Order {wo.order_id} updated successfully.",
            "success"
        )

        return redirect(
            url_for("admin.work_order_detail", wo_pk=wo.id)
        )

    return render_template(
        "admin/work_order_form.html",
        form=form,
        mode="edit",
        work_order=wo
    )


@admin_bp.route("/work-orders/<int:wo_pk>/delete", methods=["POST"])
@admin_required
def work_order_delete(wo_pk):
    wo = db.get_or_404(WorkOrder, wo_pk)
    oid = wo.order_id

    db.session.delete(wo)

    log_activity(
        "WORK_ORDER_DELETED",
        f"Deleted work order {oid}.",
        entity_type="WorkOrder",
        entity_id=oid,
    )

    db.session.commit()

    flash(f"Work Order {oid} deleted.", "info")

    return redirect(url_for("admin.work_orders"))


# ── Maintenance Records ──────────────────────────────────────────────────────

@admin_bp.route("/maintenance-records")
@admin_required
def maintenance_records():
    search = (request.args.get("q") or "").strip()
    note_type = (request.args.get("note_type") or "").strip()
    department = (request.args.get("department") or "").strip()

    query = (
        MaintenanceNote.query
        .join(WorkOrder)
        .join(Machine)
        .join(User, MaintenanceNote.author_id == User.id)
    )

    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(
                MaintenanceNote.content.ilike(like),
                MaintenanceNote.parts_used.ilike(like),
                WorkOrder.order_id.ilike(like),
                Machine.machine_id.ilike(like),
                Machine.name.ilike(like),
                User.name.ilike(like),
            )
        )

    if note_type in NOTE_TYPES:
        query = query.filter(
            MaintenanceNote.note_type == note_type
        )

    if department in DEPARTMENTS:
        query = query.filter(
            Machine.department == department
        )

    records = (
        query.order_by(
            MaintenanceNote.created_at.desc()
        ).all()
    )

    total_cost = sum(
        (r.cost or 0.0)
        for r in records
    )

    return render_template(
        "admin/maintenance_records.html",
        records=records,
        note_types=NOTE_TYPES,
        departments=DEPARTMENTS,
        total_cost=total_cost,
        filters={
            "q": search,
            "note_type": note_type,
            "department": department
        },
    )


# ── Reports & Analytics ──────────────────────────────────────────────────────

@admin_bp.route("/reports")
@admin_required
def reports():
    start_str = (request.args.get("start_date") or "").strip()
    end_str = (request.args.get("end_date") or "").strip()
    dept_filter = (request.args.get("department") or "").strip()

    start_date = None
    end_date = None

    try:
        if start_str:
            start_date = datetime.strptime(
                start_str,
                "%Y-%m-%d"
            ).date()

        if end_str:
            end_date = datetime.strptime(
                end_str,
                "%Y-%m-%d"
            ).date()

    except ValueError:
        flash(
            "Invalid date format ignored. Use YYYY-MM-DD.",
            "warning"
        )

    wo_query = WorkOrder.query.join(Machine)

    if dept_filter in DEPARTMENTS:
        wo_query = wo_query.filter(
            Machine.department == dept_filter
        )

    if start_date:
        wo_query = wo_query.filter(
            WorkOrder.created_at >= datetime.combine(
                start_date,
                datetime.min.time()
            )
        )

    if end_date:
        wo_query = wo_query.filter(
            WorkOrder.created_at <= datetime.combine(
                end_date,
                datetime.max.time()
            )
        )

    filtered_wos = wo_query.all()
    wo_ids = [wo.id for wo in filtered_wos]

    total_wos = len(filtered_wos)

    completed_wos = sum(
        1 for w in filtered_wos
        if w.status == "Completed"
    )

    completion_rate = (
        round((completed_wos / total_wos) * 100, 1)
        if total_wos else 0.0
    )

    total_hours = round(
        sum((w.actual_hours or 0.0) for w in filtered_wos),
        1
    )

    breakdown_count = sum(
        1 for w in filtered_wos
        if w.maintenance_type == "Breakdown"
    )

    total_cost = 0.0

    if wo_ids:
        total_cost = (
            db.session.query(
                func.coalesce(
                    func.sum(MaintenanceNote.cost),
                    0.0
                )
            )
            .filter(
                MaintenanceNote.work_order_id.in_(wo_ids)
            )
            .scalar()
        )

    status_counts = {
        s: 0 for s in WORK_ORDER_STATUSES
    }

    priority_counts = {
        p: 0 for p in WORK_ORDER_PRIORITIES
    }

    type_counts = {
        t: 0 for t in MAINTENANCE_TYPES
    }

    dept_counts = defaultdict(int)

    for w in filtered_wos:
        status_counts[w.status] = (
            status_counts.get(w.status, 0) + 1
        )

        priority_counts[w.priority] = (
            priority_counts.get(w.priority, 0) + 1
        )

        type_counts[w.maintenance_type] = (
            type_counts.get(w.maintenance_type, 0) + 1
        )

        dept_counts[w.machine.department] += 1

    techs = (
        User.query.filter_by(role="technician")
        .order_by(User.name.asc())
        .all()
    )

    tech_stats = []

    for t in techs:
        t_wos = [
            w for w in filtered_wos
            if w.technician_id == t.id
        ]

        t_total = len(t_wos)

        t_done = sum(
            1 for w in t_wos
            if w.status == "Completed"
        )

        t_active = sum(
            1 for w in t_wos
            if w.status in ("Pending", "In Progress", "On Hold")
        )

        t_hours = round(
            sum((w.actual_hours or 0.0) for w in t_wos),
            1
        )

        t_rate = (
            round((t_done / t_total) * 100, 1)
            if t_total else 0.0
        )

        tech_stats.append({
            "tech": t,
            "total": t_total,
            "completed": t_done,
            "active": t_active,
            "hours": t_hours,
            "rate": t_rate,
        })

    months = _month_labels(6)
    created_m = defaultdict(int)
    completed_m = defaultdict(int)

    for w in filtered_wos:
        if w.created_at:
            created_m[
                (w.created_at.year, w.created_at.month)
            ] += 1

        if w.completed_at:
            completed_m[
                (w.completed_at.year, w.completed_at.month)
            ] += 1

    chart_data = {
        "status": {
            "labels": list(status_counts.keys()),
            "values": list(status_counts.values())
        },
        "priority": {
            "labels": list(priority_counts.keys()),
            "values": list(priority_counts.values())
        },
        "type": {
            "labels": list(type_counts.keys()),
            "values": list(type_counts.values())
        },
        "department": {
            "labels": list(dept_counts.keys()),
            "values": list(dept_counts.values())
        },
        "monthly": {
            "labels": [
                label for _, _, label in months
            ],
            "created": [
                created_m[(y, m)]
                for y, m, _ in months
            ],
            "completed": [
                completed_m[(y, m)]
                for y, m, _ in months
            ],
        },
    }

    summary = {
        "total_wos": total_wos,
        "completed_wos": completed_wos,
        "completion_rate": completion_rate,
        "total_hours": total_hours,
        "breakdown_count": breakdown_count,
        "total_cost": round(
            float(total_cost or 0.0),
            2
        ),
    }

    return render_template(
        "admin/reports.html",
        summary=summary,
        tech_stats=tech_stats,
        chart_data=chart_data,
        departments=DEPARTMENTS,
        filters={
            "start_date": start_str,
            "end_date": end_str,
            "department": dept_filter
        },
        generated_on=date.today(),
    )


@admin_bp.route("/reports/export/<string:dataset>")
@admin_required
def export_csv(dataset):
    today_tag = date.today().strftime("%Y%m%d")

    if dataset == "machines":
        rows = [
            [
                m.machine_id,
                m.name,
                m.machine_type,
                m.department,
                m.location,
                m.installation_date.isoformat(),
                m.status,
                m.description or "",
            ]
            for m in Machine.query.order_by(
                Machine.machine_id.asc()
            ).all()
        ]

        log_activity(
            "REPORT_EXPORTED",
            "Exported Machines CSV report.",
            entity_type="Report",
            entity_id="machines"
        )

        db.session.commit()

        return build_csv_response(
            f"maintainiq_machines_{today_tag}.csv",
            [
                "Machine ID", "Name", "Type", "Department",
                "Location", "Installation Date", "Status",
                "Description"
            ],
            rows,
        )

    if dataset == "technicians":
        rows = [
            [
                t.tech_id,
                t.name,
                t.email,
                t.phone or "",
                t.department or "",
                t.designation or "",
                t.joining_date.isoformat() if t.joining_date else "",
                "Active" if t.is_active_account else "Inactive",
                t.pending_count,
                t.completed_count,
            ]
            for t in User.query.filter_by(
                role="technician"
            ).order_by(User.tech_id.asc()).all()
        ]

        log_activity(
            "REPORT_EXPORTED",
            "Exported Technicians CSV report.",
            entity_type="Report",
            entity_id="technicians"
        )

        db.session.commit()

        return build_csv_response(
            f"maintainiq_technicians_{today_tag}.csv",
            [
                "Tech ID", "Name", "Email", "Phone",
                "Department", "Designation", "Joining Date",
                "Account Status", "Active Assignments", "Completed"
            ],
            rows,
        )

    if dataset == "work-orders":
        rows = [
            [
                w.order_id,
                w.title,
                w.machine.machine_id,
                w.machine.name,
                w.machine.department,
                w.technician.name if w.technician else "Unassigned",
                w.maintenance_type,
                w.priority,
                w.status,
                w.due_date.isoformat() if w.due_date else "",
                w.estimated_hours or "",
                w.actual_hours or "",
                w.created_at.strftime("%Y-%m-%d %H:%M"),
                w.completed_at.strftime("%Y-%m-%d %H:%M") if w.completed_at else "",
            ]
            for w in WorkOrder.query.order_by(
                WorkOrder.created_at.desc()
            ).all()
        ]

        log_activity(
            "REPORT_EXPORTED",
            "Exported Work Orders CSV report.",
            entity_type="Report",
            entity_id="work-orders"
        )

        db.session.commit()

        return build_csv_response(
            f"maintainiq_work_orders_{today_tag}.csv",
            [
                "Order ID", "Title", "Machine ID", "Machine Name",
                "Department", "Technician", "Type", "Priority",
                "Status", "Due Date", "Est. Hours", "Actual Hours",
                "Created At", "Completed At"
            ],
            rows,
        )

    if dataset == "maintenance-records":
        rows = [
            [
                n.created_at.strftime("%Y-%m-%d %H:%M"),
                n.work_order.order_id,
                n.work_order.machine.machine_id,
                n.work_order.machine.name,
                n.author.name,
                n.note_type,
                n.content,
                n.parts_used or "",
                f"{n.cost or 0:.2f}",
            ]
            for n in MaintenanceNote.query.order_by(
                MaintenanceNote.created_at.desc()
            ).all()
        ]

        log_activity(
            "REPORT_EXPORTED",
            "Exported Maintenance Records CSV report.",
            entity_type="Report",
            entity_id="maintenance-records"
        )

        db.session.commit()

        return build_csv_response(
            f"maintainiq_maintenance_records_{today_tag}.csv",
            [
                "Timestamp", "Work Order", "Machine ID",
                "Machine Name", "Author", "Note Type",
                "Content", "Parts Used", "Cost (INR)"
            ],
            rows,
        )

    flash("Unknown export dataset requested.", "danger")
    return redirect(url_for("admin.reports"))


# ── Activity Audit Log ───────────────────────────────────────────────────────

@admin_bp.route("/activity-log")
@admin_required
def activity_log():
    action_filter = (request.args.get("action") or "").strip()
    search = (request.args.get("q") or "").strip()

    query = ActivityLog.query.outerjoin(User)

    if action_filter:
        query = query.filter(
            ActivityLog.action == action_filter
        )

    if search:
        like = f"%{search}%"
        query = query.filter(
            or_(
                ActivityLog.description.ilike(like),
                ActivityLog.entity_id.ilike(like),
                User.name.ilike(like),
            )
        )

    logs = (
        query.order_by(
            ActivityLog.created_at.desc()
        ).limit(200).all()
    )

    action_types = [
        row[0]
        for row in db.session.query(
            ActivityLog.action
        ).distinct().order_by(
            ActivityLog.action.asc()
        ).all()
    ]

    return render_template(
        "admin/activity_log.html",
        logs=logs,
        action_types=action_types,
        filters={
            "action": action_filter,
            "q": search
        },
    )
