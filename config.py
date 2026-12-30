import os
import secrets
from datetime import timedelta

BASE_DIR = os.path.abspath(os.path.dirname(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
os.makedirs(INSTANCE_DIR, exist_ok=True)


def _load_or_create_secret_key() -> str:
    """Use MAINTAINIQ_SECRET_KEY if set; otherwise persist a random key locally."""
    env_key = os.environ.get("MAINTAINIQ_SECRET_KEY")
    if env_key:
        return env_key
    key_path = os.path.join(INSTANCE_DIR, ".secret_key")
    if os.path.exists(key_path):
        with open(key_path, "r", encoding="utf-8") as f:
            stored = f.read().strip()
            if stored:
                return stored
    new_key = secrets.token_hex(32)
    with open(key_path, "w", encoding="utf-8") as f:
        f.write(new_key)
    try:
        os.chmod(key_path, 0o600)
    except OSError:
        pass
    return new_key


class Config:
    SECRET_KEY = _load_or_create_secret_key()
    _DEFAULT_DB_PATH = os.path.join(INSTANCE_DIR, "maintainiq.db").replace("\\", "/")
    SQLALCHEMY_DATABASE_URI = os.environ.get(
        "DATABASE_URL", f"sqlite:///{_DEFAULT_DB_PATH}"
    )
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # CSRF & Session Security
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = os.environ.get("MAINTAINIQ_SECURE_COOKIES", "0") == "1"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=8)
    REMEMBER_COOKIE_HTTPONLY = True
    REMEMBER_COOKIE_SAMESITE = "Lax"

    # Initial seeded administrator credentials (override via environment variables)
    DEFAULT_ADMIN_EMAIL = os.environ.get("MAINTAINIQ_ADMIN_EMAIL", "admin@maintainiq.local")
    DEFAULT_ADMIN_PASSWORD = os.environ.get("MAINTAINIQ_ADMIN_PASSWORD", "Admin@123")
    DEFAULT_ADMIN_NAME = os.environ.get("MAINTAINIQ_ADMIN_NAME", "System Administrator")


class TestingConfig(Config):
    TESTING = True
    SQLALCHEMY_DATABASE_URI = "sqlite:///:memory:"
    WTF_CSRF_ENABLED = True
    SECRET_KEY = "test-secret-key-for-maintainiq-suite"
    SESSION_COOKIE_SECURE = False
