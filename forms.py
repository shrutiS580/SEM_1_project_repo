from datetime import date
from flask_wtf import FlaskForm
from wtforms import (
    StringField,
    PasswordField,
    SelectField,
    TextAreaField,
    DateField,
    FloatField,
    BooleanField,
)
from wtforms.validators import (
    DataRequired,
    Regexp,
    Length,
    Optional,
    NumberRange,
    EqualTo,
    ValidationError,
)
from sqlalchemy import func

from models import (
    User,
    Machine,
    DEPARTMENTS,
    MACHINE_TYPES,
    MACHINE_STATUSES,
    WORK_ORDER_STATUSES,
    WORK_ORDER_PRIORITIES,
    MAINTENANCE_TYPES,
    NOTE_TYPES,
)

EMAIL_REGEX = r"^[^@\s]+@[^@\s]+\.[^@\s]+$"


def _choices(values):
    return [(v, v) for v in values]


class LoginForm(FlaskForm):
    email = StringField(
        "Email Address",
        validators=[
            DataRequired("Email address is required."),
            Regexp(EMAIL_REGEX, message="Enter a valid email address."),
            Length(max=160),
        ],
    )
    password = PasswordField(
        "Password",
        validators=[DataRequired("Password is required."), Length(min=1, max=128)],
    )
    remember = BooleanField("Keep me signed in")


class ChangePasswordForm(FlaskForm):
    current_password = PasswordField(
        "Current Password",
        validators=[DataRequired("Current password is required.")],
    )
    new_password = PasswordField(
        "New Password",
        validators=[
            DataRequired("New password is required."),
            Length(min=8, max=128, message="Password must be at least 8 characters long."),
        ],
    )
    confirm_password = PasswordField(
        "Confirm New Password",
        validators=[
            DataRequired("Please confirm your new password."),
            EqualTo("new_password", message="New passwords must match."),
        ],
    )

    def validate_new_password(self, field):
        pw = field.data or ""
        if not any(c.isdigit() for c in pw) or not any(c.isalpha() for c in pw):
            raise ValidationError("Password must include both letters and numbers.")


class MachineForm(FlaskForm):
    machine_id = StringField(
        "Machine ID",
        validators=[
            DataRequired("Machine ID is required."),
            Length(min=2, max=40, message="Machine ID must be 2–40 characters."),
        ],
    )
    name = StringField(
        "Machine Name",
        validators=[DataRequired("Machine name is required."), Length(min=2, max=140)],
    )
    machine_type = SelectField(
        "Machine Type",
        choices=_choices(MACHINE_TYPES),
        validators=[DataRequired("Select a machine type.")],
    )
    department = SelectField(
        "Department",
        choices=_choices(DEPARTMENTS),
        validators=[DataRequired("Select a department.")],
    )
    location = StringField(
        "Location / Bay",
        validators=[DataRequired("Location is required."), Length(min=2, max=140)],
    )
    installation_date = DateField(
        "Installation Date",
        format="%Y-%m-%d",
        validators=[DataRequired("Installation date is required.")],
        default=date.today,
    )
    status = SelectField(
        "Machine Status",
        choices=_choices(MACHINE_STATUSES),
        validators=[DataRequired("Select a status.")],
        default="Running",
    )
    description = TextAreaField(
        "Technical Description",
        validators=[Optional(), Length(max=2000)],
    )

    def __init__(self, original_machine_id=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.original_machine_id = original_machine_id

    def validate_machine_id(self, field):
        code = (field.data or "").strip().upper()
        field.data = code
        if self.original_machine_id and code == self.original_machine_id.upper():
            return
        exists = Machine.query.filter(func.upper(Machine.machine_id) == code).first()
        if exists:
            raise ValidationError(f"Machine ID '{code}' already exists. Please use a unique ID.")

    def validate_installation_date(self, field):
        if field.data and field.data > date.today():
            raise ValidationError("Installation date cannot be in the future.")


class TechnicianForm(FlaskForm):
    tech_id = StringField(
        "Technician ID",
        validators=[DataRequired("Technician ID is required."), Length(min=2, max=32)],
    )
    name = StringField(
        "Full Name",
        validators=[DataRequired("Full name is required."), Length(min=2, max=120)],
    )
    email = StringField(
        "Email Address",
        validators=[
            DataRequired("Email address is required."),
            Regexp(EMAIL_REGEX, message="Enter a valid email address."),
            Length(max=160),
        ],
    )
    phone = StringField(
        "Phone Number",
        validators=[DataRequired("Phone number is required."), Length(min=7, max=30)],
    )
    department = SelectField(
        "Department",
        choices=_choices(DEPARTMENTS),
        validators=[DataRequired("Select a department.")],
    )
    designation = StringField(
        "Designation",
        validators=[DataRequired("Designation is required."), Length(min=2, max=100)],
        default="Maintenance Technician",
    )
    joining_date = DateField(
        "Joining Date",
        format="%Y-%m-%d",
        validators=[DataRequired("Joining date is required.")],
        default=date.today,
    )
    is_active_account = SelectField(
        "Account Status",
        choices=[("1", "Active"), ("0", "Inactive")],
        default="1",
        validators=[DataRequired()],
    )
    password = PasswordField(
        "Password",
        validators=[Optional(), Length(min=8, max=128, message="Password must be at least 8 characters long.")],
    )
    confirm_password = PasswordField(
        "Confirm Password",
        validators=[Optional(), EqualTo("password", message="Passwords must match.")],
    )

    def __init__(self, is_create=True, original_user=None, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.is_create = is_create
        self.original_user = original_user

    def validate_tech_id(self, field):
        code = (field.data or "").strip().upper()
        field.data = code
        if self.original_user and self.original_user.tech_id and code == self.original_user.tech_id.upper():
            return
        exists = User.query.filter(func.upper(User.tech_id) == code).first()
        if exists:
            raise ValidationError(f"Technician ID '{code}' is already registered.")

    def validate_email(self, field):
        email = (field.data or "").strip().lower()
        field.data = email
        if self.original_user and email == self.original_user.email.lower():
            return
        exists = User.query.filter(func.lower(User.email) == email).first()
        if exists:
            raise ValidationError(f"Email '{email}' is already in use by another account.")

    def validate_password(self, field):
        pw = field.data or ""
        if self.is_create and not pw:
            raise ValidationError("Initial password is required when creating a technician account.")
        if pw and (not any(c.isdigit() for c in pw) or not any(c.isalpha() for c in pw)):
            raise ValidationError("Password must include both letters and numbers.")

    def validate_confirm_password(self, field):
        if self.password.data and not field.data:
            raise ValidationError("Please confirm the password.")


class WorkOrderForm(FlaskForm):
    title = StringField(
        "Work Order Title",
        validators=[DataRequired("Title is required."), Length(min=4, max=180)],
    )
    machine_id = SelectField(
        "Machine",
        coerce=int,
        validators=[DataRequired("Select a machine.")],
    )
    technician_id = SelectField(
        "Assign Technician",
        coerce=int,
        validators=[Optional()],
    )
    maintenance_type = SelectField(
        "Maintenance Type",
        choices=_choices(MAINTENANCE_TYPES),
        validators=[DataRequired("Select maintenance type.")],
        default="Preventive",
    )
    priority = SelectField(
        "Priority Level",
        choices=_choices(WORK_ORDER_PRIORITIES),
        validators=[DataRequired("Select priority level.")],
        default="Medium",
    )
    status = SelectField(
        "Status",
        choices=_choices(WORK_ORDER_STATUSES),
        validators=[DataRequired("Select status.")],
        default="Pending",
    )
    due_date = DateField(
        "Target Due Date",
        format="%Y-%m-%d",
        validators=[Optional()],
    )
    estimated_hours = FloatField(
        "Estimated Hours",
        validators=[Optional(), NumberRange(min=0.25, max=1000, message="Enter hours between 0.25 and 1000.")],
    )
    actual_hours = FloatField(
        "Actual Hours",
        validators=[Optional(), NumberRange(min=0, max=1000, message="Enter hours between 0 and 1000.")],
    )
    description = TextAreaField(
        "Work Scope & Instructions",
        validators=[DataRequired("Work description is required."), Length(min=10, max=3000)],
    )


class TechnicianStatusUpdateForm(FlaskForm):
    status = SelectField(
        "Update Status",
        choices=_choices(["Pending", "In Progress", "On Hold", "Completed"]),
        validators=[DataRequired("Select a valid status.")],
    )
    actual_hours = FloatField(
        "Actual Hours Spent",
        validators=[Optional(), NumberRange(min=0, max=1000, message="Enter valid hours (0–1000).")],
    )
    note_summary = TextAreaField(
        "Status Update Note (optional)",
        validators=[Optional(), Length(max=2000)],
    )


class MaintenanceNoteForm(FlaskForm):
    note_type = SelectField(
        "Note Category",
        choices=_choices(NOTE_TYPES),
        validators=[DataRequired("Select note category.")],
        default="Inspection",
    )
    content = TextAreaField(
        "Maintenance Note / Findings",
        validators=[DataRequired("Note content cannot be empty."), Length(min=5, max=3000)],
    )
    parts_used = StringField(
        "Parts Replaced / Materials Used",
        validators=[Optional(), Length(max=255)],
    )
    cost = FloatField(
        "Parts / Service Cost (₹)",
        validators=[Optional(), NumberRange(min=0, max=10000000, message="Enter a valid non-negative cost.")],
    )
