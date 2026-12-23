# MaintainIQ – Industrial Maintenance Management System

## 1. Project Overview

MaintainIQ is a web-based Industrial Maintenance Management System developed to help industries manage their machines, maintenance requests, technicians, repair costs, and maintenance history.

Traditional maintenance management using manual registers and spreadsheets can be time-consuming and difficult to maintain. MaintainIQ provides a centralized system to organize and manage maintenance activities efficiently.

## 2. Objectives

- Manage machine information in one place.
- Record and track maintenance requests.
- Assign technicians to maintenance tasks.
- Monitor work order status.
- Maintain repair cost records.
- View machine maintenance history.
- Provide separate login access for administrators and technicians.

## 3. Technologies Used

| Technology | Purpose |
|---|---|
| Python | Backend programming |
| Flask | Web framework |
| MySQL | Database |
| HTML | Web page structure |
| CSS | Page styling |
| JavaScript | Frontend functionality |
| VS Code | Development environment |
| Git & GitHub | Version control |

## 4. Main Modules

1. **Admin Login** – Secure administrator login.
2. **Technician Login** – Separate technician login.
3. **Admin Dashboard** – Overview of maintenance activities.
4. **Machine Management** – Add and manage machine details.
5. **Machine History** – View machine maintenance records.
6. **Work Orders** – Create and track maintenance work orders.
7. **Technician Management** – Manage technician information.
8. **Costs & Repair Reports** – Record and monitor repair expenses.

## 5. Project Structure

```text
MaintainIQ/
│
├── app.py
├── create_admin.py
├── requirements.txt
│
├── templates/
│   ├── admin_login.html
│   ├── admin_dashboard.html
│   ├── machines.html
│   ├── add_machine.html
│   ├── machine_history.html
│   ├── work_orders.html
│   ├── technician.html
│   └── costs_reports.html
│
├── static/
│   ├── css/
│   ├── js/
│   └── images/
│
└── README.md
```

## 6. Installation and Setup

### Step 1: Clone the Repository

```bash
git clone YOUR_GITHUB_REPOSITORY_URL
```

### Step 2: Open the Project

```bash
cd MaintainIQ
```

### Step 3: Create a Virtual Environment

```bash
python -m venv venv
```

### Step 4: Activate the Environment

Windows:

```bash
venv\Scripts\activate
```

### Step 5: Install Required Packages

```bash
python -m pip install -r requirements.txt
```

### Step 6: Configure MySQL

- Start your MySQL Server.
- Open MySQL Workbench.
- Create the project database.

```sql
CREATE DATABASE maintainiq;
```

- Configure your MySQL username and password in the application settings.
- Create the required database tables.

### Step 7: Run the Application

```bash
python app.py
```

Open your browser and visit:

```text
http://127.0.0.1:5000/
```

## 7. Database

MaintainIQ uses MySQL to store application data, including:

- Administrator details
- Technician details
- Machine information
- Maintenance requests
- Work orders
- Repair costs
- Maintenance history

## 8. Future Enhancements

- Advanced maintenance reports.
- Improved search and filtering.
- Export maintenance reports.
- Email notifications for maintenance requests.
- Improved technician task tracking.

## 9. Project Purpose

This project is developed as an academic project to demonstrate web application development, database management, and industrial maintenance management.

## 10. Author

**Project Name:** MaintainIQ  
**Project Type:** Industrial Maintenance Management System  
**Backend:** Python Flask  
**Database:** MySQL  
**Frontend:** HTML, CSS and JavaScript
