from datetime import datetime, date, timezone
from flask_sqlalchemy import SQLAlchemy
from flask_login import UserMixin
from werkzeug.security import generate_password_hash, check_password_hash

db = SQLAlchemy()


def utcnow() -> datetime:
    """Return timezone-naive UTC datetime for consistent SQLite storage."""
    return datetime.now(timezone.utc).replace(tzinfo=None)


# Controlled vocabulary constants
ROLES = ("admin", "technician")

DEPARTMENTS = (
    "Production",
    "Assembly",
    "CNC & Machining",
    "Hydraulics",
    "Electrical",
    "Packaging",
    "HVAC & Utilities",
    "Quality Control",
)

MACHINE_TYPES = (
    "CNC Lathe",
    "Hydraulic Press",
    "Conveyor System",
    "Injection Molding",
    "Air Compressor",
    "Industrial Chiller",
    "Welding Robot",
    "Packaging Line",
    "Power Generator",
    "Overhead Crane",
    "Assembly Station",
    "Boiler System",
)

MACHINE_STATUSES = (
    "Running",
    "Under Maintenance",
    "Breakdown",
    "Inactive",
)

WORK_ORDER_STATUSES = (
    "Pending",
    "In Progress",
    "On Hold",
    "Completed",
    "Cancelled",
)

WORK_ORDER_PRIORITIES = ("Low", "Medium", "High", "Critical")

MAINTENANCE_TYPES = (
    "Preventive",
    "Corrective",
    "Breakdown",
    "Inspection",
    "Calibration",
)

NOTE_TYPES = (
    "Diagnosis",
    "Repair",
    "Parts Replaced",
    "Inspection",
    "Status Update",
    "General",
)


class User(UserMixin, db.Model):
    __tablename__ = "users"

    id = db.Column(db.Integer, primary_key=True)
    tech_id = db.Column(db.String(32), unique=True, nullable=True, index=True)
    name = db.Column(db.String(120), nullable=False)
    email = db.Column(db.String(160), unique=True, nullable=False, index=True)
    password_hash = db.Column(db.String(256), nullable=False)
    role = db.Column(db.String(20), nullable=False, default="technician", index=True)
    phone = db.Column(db.String(30), nullable=True)
    department = db.Column(db.String(80), nullable=True, default="Production")
    designation = db.Column(db.String(100), nullable=True, default="Maintenance Technician")
    joining_date = db.Column(db.Date, nullable=True, default=date.today)
    is_active_account = db.Column(db.Boolean, nullable=False, default=True)
    last_login_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    assigned_work_orders = db.relationship(
        "WorkOrder",
        foreign_keys="WorkOrder.technician_id",
        back_populates="technician",
        lazy="dynamic",
    )
    created_work_orders = db.relationship(
        "WorkOrder",
        foreign_keys="WorkOrder.created_by_id",
        back_populates="created_by",
        lazy="dynamic",
    )
    notes = db.relationship("MaintenanceNote", back_populates="author", lazy="dynamic")
    activities = db.relationship("ActivityLog", back_populates="user", lazy="dynamic")

    @property
    def is_active(self) -> bool:
        """Flask-Login hook: deactivated accounts cannot authenticate or stay active."""
        return bool(self.is_active_account)

    @property
    def is_admin(self) -> bool:
        return self.role == "admin"

    @property
    def is_technician(self) -> bool:
        return self.role == "technician"

    def set_password(self, raw_password: str) -> None:
        self.password_hash = generate_password_hash(raw_password)

    def check_password(self, raw_password: str) -> bool:
        return check_password_hash(self.password_hash, raw_password)

    @property
    def pending_count(self) -> int:
        return self.assigned_work_orders.filter(
            WorkOrder.status.in_(["Pending", "In Progress", "On Hold"])
        ).count()

    @property
    def completed_count(self) -> int:
        return self.assigned_work_orders.filter_by(status="Completed").count()

    def __repr__(self) -> str:
        return f"<User {self.email} ({self.role})>"


class Machine(db.Model):
    __tablename__ = "machines"

    id = db.Column(db.Integer, primary_key=True)
    machine_id = db.Column(db.String(40), unique=True, nullable=False, index=True)
    name = db.Column(db.String(140), nullable=False)
    machine_type = db.Column(db.String(80), nullable=False)
    department = db.Column(db.String(80), nullable=False, index=True)
    location = db.Column(db.String(140), nullable=False)
    installation_date = db.Column(db.Date, nullable=False)
    status = db.Column(db.String(30), nullable=False, default="Running", index=True)
    description = db.Column(db.Text, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    work_orders = db.relationship(
        "WorkOrder",
        back_populates="machine",
        order_by="desc(WorkOrder.created_at)",
        lazy="dynamic",
    )

    @property
    def active_work_orders_count(self) -> int:
        return self.work_orders.filter(
            WorkOrder.status.in_(["Pending", "In Progress", "On Hold"])
        ).count()

    @property
    def total_work_orders_count(self) -> int:
        return self.work_orders.count()

    def __repr__(self) -> str:
        return f"<Machine {self.machine_id}: {self.name}>"


class WorkOrder(db.Model):
    __tablename__ = "work_orders"

    id = db.Column(db.Integer, primary_key=True)
    order_id = db.Column(db.String(40), unique=True, nullable=False, index=True)
    title = db.Column(db.String(180), nullable=False)
    description = db.Column(db.Text, nullable=False)
    machine_id = db.Column(db.Integer, db.ForeignKey("machines.id"), nullable=False, index=True)
    technician_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    created_by_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    maintenance_type = db.Column(db.String(40), nullable=False, default="Preventive")
    priority = db.Column(db.String(20), nullable=False, default="Medium", index=True)
    status = db.Column(db.String(30), nullable=False, default="Pending", index=True)
    due_date = db.Column(db.Date, nullable=True)
    estimated_hours = db.Column(db.Float, nullable=True)
    actual_hours = db.Column(db.Float, nullable=True)
    started_at = db.Column(db.DateTime, nullable=True)
    completed_at = db.Column(db.DateTime, nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)
    updated_at = db.Column(db.DateTime, nullable=False, default=utcnow, onupdate=utcnow)

    machine = db.relationship("Machine", back_populates="work_orders")
    technician = db.relationship(
        "User", foreign_keys=[technician_id], back_populates="assigned_work_orders"
    )
    created_by = db.relationship(
        "User", foreign_keys=[created_by_id], back_populates="created_work_orders"
    )
    notes = db.relationship(
        "MaintenanceNote",
        back_populates="work_order",
        cascade="all, delete-orphan",
        order_by="desc(MaintenanceNote.created_at)",
    )

    @property
    def is_overdue(self) -> bool:
        if self.due_date and self.status in ("Pending", "In Progress", "On Hold"):
            return self.due_date < date.today()
        return False

    def __repr__(self) -> str:
        return f"<WorkOrder {self.order_id}: {self.status}>"


class MaintenanceNote(db.Model):
    __tablename__ = "maintenance_notes"

    id = db.Column(db.Integer, primary_key=True)
    work_order_id = db.Column(
        db.Integer, db.ForeignKey("work_orders.id", ondelete="CASCADE"), nullable=False, index=True
    )
    author_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=False)
    note_type = db.Column(db.String(40), nullable=False, default="General")
    content = db.Column(db.Text, nullable=False)
    parts_used = db.Column(db.String(255), nullable=True)
    cost = db.Column(db.Float, nullable=True, default=0.0)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow)

    work_order = db.relationship("WorkOrder", back_populates="notes")
    author = db.relationship("User", back_populates="notes")

    def __repr__(self) -> str:
        return f"<MaintenanceNote WO={self.work_order_id} by={self.author_id}>"


class ActivityLog(db.Model):
    __tablename__ = "activity_logs"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id"), nullable=True, index=True)
    action = db.Column(db.String(80), nullable=False, index=True)
    entity_type = db.Column(db.String(40), nullable=True)
    entity_id = db.Column(db.String(40), nullable=True)
    description = db.Column(db.String(300), nullable=False)
    ip_address = db.Column(db.String(45), nullable=True)
    created_at = db.Column(db.DateTime, nullable=False, default=utcnow, index=True)

    user = db.relationship("User", back_populates="activities")

    def __repr__(self) -> str:
        return f"<ActivityLog {self.action}: {self.description[:40]}>"
