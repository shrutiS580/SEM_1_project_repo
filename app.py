
from flask import Flask, render_template, request, redirect, url_for, session, flash
from database import get_db_connection
from werkzeug.security import check_password_hash
from functools import wraps
import os

app = Flask(__name__)

app.secret_key = os.getenv(
    "FLASK_SECRET_KEY",
    "maintainiq-development-secret-change-later"
)


# -------------------------------
# DATABASE HELPER
# -------------------------------

def get_connection():
    connection = get_db_connection()

    if connection is None:
        raise RuntimeError("Unable to connect to MaintainIQ database.")

    return connection


# -------------------------------
# LOGIN REQUIRED
# -------------------------------

def login_required(role=None):

    def decorator(function):

        @wraps(function)
        def wrapper(*args, **kwargs):

            if "user_id" not in session:
                return redirect(url_for("login"))

            if role and session.get("role") != role:
                return redirect(url_for("login"))

            return function(*args, **kwargs)

        return wrapper

    return decorator


# -------------------------------
# HOME / ROLE SELECTION
# -------------------------------

@app.route("/")
def login():
    return render_template("login.html")


# -------------------------------
# ADMIN LOGIN PAGE
# -------------------------------

@app.route("/admin-login", methods=["GET", "POST"])
def admin_login():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute(
                """
                SELECT user_id, full_name, email, password_hash, role
                FROM users
                WHERE email = %s AND role = 'admin' AND is_active = TRUE
                """,
                (email,)
            )

            user = cursor.fetchone()

        finally:
            cursor.close()
            connection.close()

        if user and check_password_hash(user["password_hash"], password):

            session.clear()
            session["user_id"] = user["user_id"]
            session["name"] = user["full_name"]
            session["email"] = user["email"]
            session["role"] = user["role"]

            return redirect(url_for("admin_dashboard"))

        flash("Invalid administrator email or password.", "error")

    return render_template("admin_login.html")


# -------------------------------
# TECHNICIAN LOGIN PAGE
# -------------------------------

@app.route("/technician-login", methods=["GET", "POST"])
def technician_login():

    if request.method == "POST":

        email = request.form.get("email", "").strip()
        password = request.form.get("password", "")

        connection = get_connection()
        cursor = connection.cursor(dictionary=True)

        try:
            cursor.execute(
                """
                SELECT user_id, full_name, email, password_hash, role
                FROM users
                WHERE email = %s
                AND role = 'technician'
                AND is_active = TRUE
                """,
                (email,)
            )

            user = cursor.fetchone()

        finally:
            cursor.close()
            connection.close()

        if user and check_password_hash(user["password_hash"], password):

            session.clear()
            session["user_id"] = user["user_id"]
            session["name"] = user["full_name"]
            session["email"] = user["email"]
            session["role"] = user["role"]

            return redirect(url_for("technician_dashboard"))

        flash("Invalid technician email or password.", "error")

    return render_template("technician_login.html")


# -------------------------------
# ADMIN DASHBOARD
# -------------------------------

@app.route("/admin-dashboard")
@login_required("admin")
def admin_dashboard():

    return render_template(
        "dashboard.html",
        username=session.get("name")
    )


# -------------------------------
# TECHNICIAN DASHBOARD
# -------------------------------

@app.route("/technician-dashboard")
@login_required("technician")
def technician_dashboard():

    return render_template(
        "technician.html",
        username=session.get("name")
    )


# -------------------------------
# LOGOUT
# -------------------------------

@app.route("/logout")
def logout():

    session.clear()

    return redirect(url_for("login"))


# -------------------------------
# RUN FLASK
# -------------------------------

if __name__ == "__main__":
    app.run(debug=True)
