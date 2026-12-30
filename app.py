import os
from datetime import datetime

from flask import Flask, render_template, redirect, url_for, flash
from flask_login import LoginManager, current_user, logout_user
from flask_wtf.csrf import CSRFProtect, CSRFError

from config import Config
from models import db, User
from seed import seed_database
from utils import get_badge_classes

login_manager = LoginManager()
csrf = CSRFProtect()


def create_app(config_class=Config, seed: bool = True) -> Flask:
    app = Flask(__name__)
    app.config.from_object(config_class)

    db.init_app(app)
    csrf.init_app(app)
    login_manager.init_app(app)

    login_manager.login_view = "auth.login"
    login_manager.login_message = "Please sign in to continue."
    login_manager.login_message_category = "warning"
    login_manager.session_protection = "strong"

    @login_manager.user_loader
    def load_user(user_id: str):
        if not user_id or not user_id.isdigit():
            return None
        user = db.session.get(User, int(user_id))
        if user and not user.is_active_account:
            return None
        return user

    # Register blueprints
    from routes.auth import auth_bp
    from routes.admin import admin_bp
    from routes.technician import technician_bp

    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(technician_bp)

    # Global template context
    @app.context_processor
    def inject_globals():
        return {
            "badges": get_badge_classes(),
            "current_year": datetime.now().year,
            "app_name": "MaintainIQ",
            "app_subtitle": "Industrial Maintenance Management System",
        }

    # Security response headers
    @app.after_request
    def add_security_headers(response):
        response.headers.setdefault("X-Content-Type-Options", "nosniff")
        response.headers.setdefault("X-Frame-Options", "SAMEORIGIN")
        response.headers.setdefault("Referrer-Policy", "strict-origin-when-cross-origin")
        return response

    # Ensure deactivated users logged in previously are immediately evicted
    @app.before_request
    def check_active_account():
        if current_user.is_authenticated and not current_user.is_active_account:
            logout_user()
            flash("Your account has been deactivated by an administrator.", "danger")
            return redirect(url_for("auth.login"))

    # Error handlers
    @app.errorhandler(403)
    def forbidden(_err):
        return render_template("errors/403.html"), 403

    @app.errorhandler(404)
    def not_found(_err):
        return render_template("errors/404.html"), 404

    @app.errorhandler(500)
    def internal_error(_err):
        db.session.rollback()
        return render_template("errors/500.html"), 500

    @app.errorhandler(CSRFError)
    def handle_csrf_error(err):
        flash("Security validation failed (invalid or expired CSRF token). Please try again.", "danger")
        return redirect(url_for("auth.index")), 400

    if seed:
        seed_database(app)
    else:
        with app.app_context():
            db.create_all()

    return app


app = create_app()

if __name__ == "__main__":
    host = os.environ.get("FLASK_HOST", "127.0.0.1")
    port = int(os.environ.get("FLASK_PORT", "5000"))
    debug = os.environ.get("FLASK_DEBUG", "0") == "1"
    app.run(host=host, port=port, debug=debug)
