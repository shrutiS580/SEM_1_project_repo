# MaintainIQ — Industrial Maintenance Management System

**MaintainIQ** is a full-stack **Industrial Maintenance Management System (IMMS)** built with **Python, Flask, Flask-SQLAlchemy, SQLite, Flask-Login, Flask-WTF, HTML5, CSS3, JavaScript, Chart.js, and Font Awesome**.

Designed as a clean, production-grade **MCA Final-Year Project** with a light-green and white industrial interface, strict role-based security, real-time analytics, and complete audit logging.

---

## Key Features

### 1. Authentication & Security
- Two distinct roles: **Administrator** and **Technician**.
- Salted password hashing via Werkzeug (`generate_password_hash` / `check_password_hash`) — zero plain-text storage.
- Global CSRF protection (`Flask-WTF` `CSRFProtect`) on every state-changing POST request.
- Secure `POST /logout` (GET logout rejected with `405`).
- `HttpOnly` and `SameSite=Lax` session cookies, plus `strong` Flask-Login session protection.
- Strict server-side route protection (`@admin_required`, `@technician_required`).
- Strict **IDOR prevention**: technicians can only access and update work orders assigned to them and machines related to their work orders.
- Automatic eviction/login blocking for deactivated accounts.
- Open-redirect protection on the login `next` parameter.
- CSV formula-injection neutralization on all exported spreadsheets.
- Full security audit trail (`ActivityLog`) recording logins, failed attempts, unauthorized attempts, CRUD changes, status updates, and exports.

### 2. Admin Dashboard
- **10 live database-backed KPI cards**: Total Machines, Running Machines, Under Maintenance, Breakdown Machines, Total Technicians, Active Technicians, Pending Work Orders, In Progress Work Orders, Completed Work Orders, High Priority Work Orders.
- **Interactive Chart.js analytics**: Monthly Created vs Completed Trend, Machine Status Doughnut, Priority-Wise Bar Chart, Work Order Status Progress Bars.
- Recent work assignments, recent maintenance activities timeline, and technician activity overview.

### 3. Machine Management
- Full CRUD with unique case-insensitive `Machine ID` enforcement.
- Status tracking: `Running`, `Under Maintenance`, `Breakdown`, `Inactive`.
- Search by ID/name/type/location and filter by department and status.
- Individual machine detail view with cumulative labor hours, parts cost, work order history, and maintenance notes log.
- Referential safety check preventing deletion of machines that have linked work orders.

### 4. Technician Management
- Administrator-provisioned technician accounts (`TECH-XXX`) with initial password setup.
- Search and filter by department and account status.
- Activate/deactivate account toggle with confirmation modal.
- Technician detail view showing active assignments, completed history, and logged hours.

### 5. Work Order & Maintenance Workflow
- Create, edit, assign/reassign, filter, search, print, and delete work orders (`WO-YYYY-NNN`).
- Priority levels (`Low`, `Medium`, `High`, `Critical`), types (`Preventive`, `Corrective`, `Breakdown`, `Inspection`, `Calibration`), statuses (`Pending`, `In Progress`, `On Hold`, `Completed`, `Cancelled`).
- Automatic machine status synchronization when work starts or the last active work order completes.
- Timestamped maintenance notes with categories (`Diagnosis`, `Repair`, `Parts Replaced`, `Inspection`, `Status Update`, `General`), parts used, and cost (₹).
- Technician workspace strictly scoped to their own assignments.

### 6. Reports, Analytics & Exports
- Filter reports by date range and department.
- Charts: Monthly trend, department workload, maintenance type mix, priority distribution.
- Technician performance summary with completion rates and labor hours.
- Clean **Print Report** layout (`@media print`).
- One-click **CSV exports**: Machines, Technicians, Work Orders, Maintenance Records.

---

## Default Initial Credentials

The database is initialized automatically and idempotently on first launch. You can override the default administrator credentials using environment variables (`MAINTAINIQ_ADMIN_EMAIL`, `MAINTAINIQ_ADMIN_PASSWORD`, `MAINTAINIQ_ADMIN_NAME`).

| Role | Email | Initial Password | Notes |
| --- | --- | --- | --- |
| **Administrator** | `admin@maintainiq.local` | `Admin@123` | Change password immediately after first login |
| Technician (Active) | `rajesh.kulkarni@maintainiq.local` | `Tech@101` | CNC & Machining |
| Technician (Active) | `priya.nair@maintainiq.local` | `Tech@102` | Electrical |
| Technician (Active) | `arjun.deshmukh@maintainiq.local` | `Tech@103` | Hydraulics |
| Technician (Active) | `meera.iyer@maintainiq.local` | `Tech@104` | Packaging |
| Technician (Active) | `vikram.singh@maintainiq.local` | `Tech@105` | HVAC & Utilities |
| Technician (Inactive) | `sanjay.verma@maintainiq.local` | `Tech@106` | Demonstrates deactivated account blocking |

---

## Quick Start (Local Development)

```bash
cd maintainiq

# 1. Activate virtual environment
source venv/bin/activate        # Linux / macOS
# venv\Scripts\activate         # Windows

# 2. (Optional) Install dependencies into a fresh venv
pip install -r requirements.txt

# 3. Run the application
python app.py
```

Open `http://127.0.0.1:5000` in your browser.

---

## Running Automated Tests

```bash
source venv/bin/activate
pytest -v tests/test_app.py
```

The test suite verifies password hashing, CSRF protection, login/logout security, deactivated user blocking, RBAC cross-role isolation, IDOR prevention, machine CRUD & safe deletion, technician lifecycle, work order workflows, dashboard KPIs, reports, CSV formula neutralization, and password changes.

---

## Project Structure

```
maintainiq/
├── app.py                   # Flask app factory, security headers, Flask-Login, CSRF
├── config.py                # Secure config & SQLite database settings
├── models.py                # User, Machine, WorkOrder, MaintenanceNote, ActivityLog
├── forms.py                 # WTForms with strict server-side validation
├── seed.py                  # Idempotent admin & realistic plant seed data
├── utils.py                 # Role decorators, audit logger, ID generator, safe CSV
├── routes/
│   ├── auth.py              # Login, POST logout, profile & password change
│   ├── admin.py             # Admin dashboard, CRUD, records, reports, audit log
│   └── technician.py        # Scoped technician workspace with IDOR checks
├── static/
│   ├── css/style.css        # Light-green & white responsive design system
│   ├── js/main.js           # Sidebar drawer, confirm modal, Chart.js helpers
│   └── img/logo.svg         # MaintainIQ vector emblem
├── templates/               # Jinja2 templates (auth, admin, technician, errors)
├── tests/test_app.py        # Automated pytest suite
├── requirements.txt
└── README.md
```
