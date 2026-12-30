
from datetime import date

from flask import Blueprint, abort, flash, redirect, render_template, request, url_for
from flask_login import current_user
from sqlalchemy import or_

from forms import TechnicianStatusUpdateForm, MaintenanceNoteForm
from models import (
    db,
    Machine,
    WorkOrder,
    MaintenanceNote,
    WORK_ORDER_PRIORITIES,
    utcnow,
)
from utils import (
    technician_required,
    log_activity,
    sync_machine_status_for_work_order,
)

technician_bp = Blueprint("technician", __name__, url_prefix="/technician")


def _get_own_work_order_or_403(wo_pk: int) -> WorkOrder:
    """Strictly enforce ownership so technicians cannot access or alter others' work orders."""
    wo = db.get_or_404(WorkOrder, wo_pk)
    if wo.technician_id != current_user.id:
        log_activity(
            "UNAUTHORIZED_ACCESS",
            f"Technician {current_user.tech_id} attempted to access unassigned work order {wo.order_id}.",
            entity_type="WorkOrder",
            entity_id=wo.order_id,
        )
        db.session.commit()
        abort(403)
    return wo


@technician_bp.route("/dashboard")
@technician_required
def dashboard():
    my_orders = WorkOrder.query.filter_by(technician_id=current_user.id)

    stats = {
        "total_assigned": my_orders.count(),
        "pending": my_orders.filter_by(status="Pending").count(),
        "in_progress": my_orders.filter_by(status="In Progress").count(),
        "on_hold": my_orders.filter_by(status="On Hold").count(),
        "completed": my_orders.filter_by(status="Completed").count(),
        "high_priority": my_orders.filter(
            WorkOrder.priority.in_(["High", "Critical"]),
            WorkOrder.status.in_(["Pending", "In Progress", "On Hold"]),
        ).count(),
        "overdue": my_orders.filter(
            WorkOrder.due_date < date.today(),
            WorkOrder.status.in_(["Pending", "In Progress", "On Hold"]),
        ).count(),
    }

    active_orders = (
        my_orders.filter(WorkOrder.status.in_(["Pending", "In Progress", "On Hold"]))
        .order_by(
            WorkOrder.due_date.is_(None).asc(),
            WorkOrder.due_date.asc(),
            WorkOrder.created_at.desc(),
        )
        .all()
    )

    recent_completed = (
        my_orders.filter_by(status="Completed")
        .order_by(WorkOrder.completed_at.desc())
        .limit(5)
        .all()
    )

    recent_notes = (
        MaintenanceNote.query.filter_by(author_id=current_user.id)
        .order_by(MaintenanceNote.created_at.desc())
        .limit(5)
        .all()
    )

    priority_counts = {
        p: my_orders.filter(
            WorkOrder.priority == p,
            WorkOrder.status.in_(["Pending", "In Progress", "On Hold"]),
        ).count()
        for p in WORK_ORDER_PRIORITIES
    }

    return render_template(
        "technician/dashboard.html",
        stats=stats,
        active_orders=active_orders,
        recent_completed=recent_completed,
        recent_notes=recent_notes,
        priority_counts=priority_counts,
    )


@technician_bp.route("/work-orders")
@technician_required
def work_orders():
    status = (request.args.get("status") or "").strip()
    priority = (request.args.get("priority") or "").strip()
    search = (request.args.get("q") or "").strip()

    query = WorkOrder.query.join(Machine).filter(
        WorkOrder.technician_id == current_user.id
    )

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

    if status in ("Pending", "In Progress", "On Hold", "Completed", "Cancelled"):
        query = query.filter(WorkOrder.status == status)

    if priority in WORK_ORDER_PRIORITIES:
        query = query.filter(WorkOrder.priority == priority)

    orders = (
        query.order_by(
            WorkOrder.due_date.is_(None).asc(),
            WorkOrder.due_date.asc(),
            WorkOrder.created_at.desc(),
        )
        .all()
    )

    return render_template(
        "technician/work_orders.html",
        work_orders=orders,
        priorities=WORK_ORDER_PRIORITIES,
        filters={"status": status, "priority": priority, "q": search},
    )


@technician_bp.route("/work-orders/<int:wo_pk>")
@technician_required
def work_order_detail(wo_pk):
    wo = _get_own_work_order_or_403(wo_pk)
    status_form = TechnicianStatusUpdateForm(obj=wo)
    note_form = MaintenanceNoteForm()

    return render_template(
        "technician/work_order_detail.html",
        work_order=wo,
        status_form=status_form,
        note_form=note_form,
    )


@technician_bp.route("/work-orders/<int:wo_pk>/status", methods=["POST"])
@technician_required
def update_status(wo_pk):
    wo = _get_own_work_order_or_403(wo_pk)

    if wo.status == "Cancelled":
        flash("Cancelled work orders cannot be modified.", "warning")
        return redirect(url_for("technician.work_order_detail", wo_pk=wo.id))

    form = TechnicianStatusUpdateForm()

    if form.validate_on_submit():
        previous_status = wo.status
        wo.status = form.status.data

        if form.actual_hours.data is not None:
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
            previous_status=previous_status,
        )

        summary = (form.note_summary.data or "").strip()

        if summary:
            db.session.add(
                MaintenanceNote(
                    work_order_id=wo.id,
                    author_id=current_user.id,
                    note_type="Status Update",
                    content=summary,
                    cost=0.0,
                )
            )

        elif previous_status != wo.status:
            db.session.add(
                MaintenanceNote(
                    work_order_id=wo.id,
                    author_id=current_user.id,
                    note_type="Status Update",
                    content=f"Work order status changed from {previous_status} to {wo.status}.",
                    cost=0.0,
                )
            )

        action = (
            "WORK_ORDER_COMPLETED"
            if wo.status == "Completed"
            else "WORK_ORDER_UPDATED"
        )

        log_activity(
            action,
            f"Updated {wo.order_id} status: {previous_status} → {wo.status}.",
            entity_type="WorkOrder",
            entity_id=wo.order_id,
        )

        db.session.commit()
        flash(
            f"Work order {wo.order_id} updated to '{wo.status}'.",
            "success",
        )

    else:
        for errs in form.errors.values():
            for err in errs:
                flash(err, "danger")

    return redirect(url_for("technician.work_order_detail", wo_pk=wo.id))


@technician_bp.route("/work-orders/<int:wo_pk>/notes", methods=["POST"])
@technician_required
def add_note(wo_pk):
    wo = _get_own_work_order_or_403(wo_pk)
    form = MaintenanceNoteForm()

    if form.validate_on_submit():
        note = MaintenanceNote(
            work_order_id=wo.id,
            author_id=current_user.id,
            note_type=form.note_type.data,
            content=form.content.data.strip(),
            parts_used=(form.parts_used.data or "").strip() or None,
            cost=form.cost.data or 0.0,
        )

        db.session.add(note)
        wo.updated_at = utcnow()

        log_activity(
            "NOTE_ADDED",
            f"Logged {note.note_type} note on {wo.order_id}.",
            entity_type="WorkOrder",
            entity_id=wo.order_id,
        )

        db.session.commit()
        flash("Maintenance note saved successfully.", "success")

    else:
        for errs in form.errors.values():
            for err in errs:
                flash(err, "danger")

    return redirect(url_for("technician.work_order_detail", wo_pk=wo.id))


@technician_bp.route("/machines/<int:machine_pk>")
@technician_required
def machine_detail(machine_pk):
    machine = db.get_or_404(Machine, machine_pk)

    # Only allow viewing machines that have at least one work order assigned to this technician
    assigned_on_machine = (
        WorkOrder.query.filter_by(
            machine_id=machine.id,
            technician_id=current_user.id,
        )
        .order_by(WorkOrder.created_at.desc())
        .all()
    )

    if not assigned_on_machine:
        abort(403)

    return render_template(
        "technician/machine_detail.html",
        machine=machine,
        my_work_orders=assigned_on_machine,
    )


@technician_bp.route("/history")
@technician_required
def history():
    completed_orders = (
        WorkOrder.query.filter_by(
            technician_id=current_user.id,
            status="Completed",
        )
        .order_by(WorkOrder.completed_at.desc())
        .all()
    )

    my_notes = (
        MaintenanceNote.query.filter_by(author_id=current_user.id)
        .order_by(MaintenanceNote.created_at.desc())
        .all()
    )

    total_hours = round(
        sum((wo.actual_hours or 0.0) for wo in completed_orders),
        1,
    )

    return render_template(
        "technician/history.html",
        completed_orders=completed_orders,
        my_notes=my_notes,
        total_hours=total_hours,
    )
