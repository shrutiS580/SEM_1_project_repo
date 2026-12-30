from flask import Blueprint, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required, login_user, logout_user

from forms import LoginForm, ChangePasswordForm
from models import db, User, utcnow
from utils import is_safe_redirect_url, log_activity

auth_bp = Blueprint("auth", __name__)


@auth_bp.route("/")
def index():
    if current_user.is_authenticated:
        if current_user.is_admin:
            return redirect(url_for("admin.dashboard"))
        return redirect(url_for("technician.dashboard"))
    return redirect(url_for("auth.login"))


@auth_bp.route("/login", methods=["GET", "POST"])
def login():
    if current_user.is_authenticated:
        return redirect(url_for("admin.dashboard" if current_user.is_admin else "technician.dashboard"))

    form = LoginForm()
    if form.validate_on_submit():
        email = form.email.data.strip().lower()
        user = User.query.filter_by(email=email).first()

        if not user or not user.check_password(form.password.data):
            log_activity(
                "LOGIN_FAILED",
                f"Failed login attempt for email '{email}'.",
                entity_type="User",
                entity_id=email,
                user=None,
            )
            db.session.commit()
            flash("Invalid email address or password. Please try again.", "danger")
            return render_template("auth/login.html", form=form), 401

        if not user.is_active_account:
            log_activity(
                "LOGIN_BLOCKED",
                f"Deactivated account '{user.email}' attempted to sign in.",
                entity_type="User",
                entity_id=user.tech_id or str(user.id),
                user=user,
            )
            db.session.commit()
            flash("Your account has been deactivated. Please contact the administrator.", "danger")
            return render_template("auth/login.html", form=form), 403

        login_user(user, remember=bool(form.remember.data))
        user.last_login_at = utcnow()
        log_activity(
            "LOGIN_SUCCESS",
            f"{user.name} ({user.role.title()}) signed in.",
            entity_type="User",
            entity_id=user.tech_id or str(user.id),
            user=user,
        )
        db.session.commit()

        next_page = request.args.get("next")
        if is_safe_redirect_url(next_page):
            return redirect(next_page)

        flash(f"Welcome back, {user.name}.", "success")
        return redirect(url_for("admin.dashboard" if user.is_admin else "technician.dashboard"))

    return render_template("auth/login.html", form=form)


@auth_bp.route("/logout", methods=["POST"])
@login_required
def logout():
    log_activity(
        "LOGOUT",
        f"{current_user.name} signed out.",
        entity_type="User",
        entity_id=current_user.tech_id or str(current_user.id),
    )
    db.session.commit()
    logout_user()
    flash("You have been securely signed out.", "info")
    return redirect(url_for("auth.login"))


@auth_bp.route("/profile", methods=["GET", "POST"])
@login_required
def profile():
    form = ChangePasswordForm()
    if form.validate_on_submit():
        if not current_user.check_password(form.current_password.data):
            flash("Your current password is incorrect.", "danger")
        elif form.current_password.data == form.new_password.data:
            flash("New password must be different from your current password.", "warning")
        else:
            current_user.set_password(form.new_password.data)
            log_activity(
                "PASSWORD_CHANGED",
                f"{current_user.name} updated their account password.",
                entity_type="User",
                entity_id=current_user.tech_id or str(current_user.id),
            )
            db.session.commit()
            flash("Password updated successfully.", "success")
            return redirect(url_for("auth.profile"))

    return render_template("auth/profile.html", form=form)
