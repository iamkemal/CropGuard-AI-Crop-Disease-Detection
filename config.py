"""Read application configuration from environment variables."""

import os
from datetime import timedelta
from pathlib import Path


PROJECT_ROOT = Path(__file__).resolve().parent
INSTANCE_DIR = PROJECT_ROOT / "instance"


# Flask reads class attributes directly; this settings container needs no methods.
class Config:  # pylint: disable=too-few-public-methods
    """Provide environment-based settings consumed by the Flask application factory."""
    APP_ENV = os.environ.get("APP_ENV", "development").lower()
    SECRET_KEY = os.environ.get("SECRET_KEY")
    DATABASE = os.environ.get(
        "DATABASE_PATH",
        str(INSTANCE_DIR / "maize_tomato.sqlite3"),
    )
    UPLOAD_FOLDER = os.environ.get(
        "UPLOAD_FOLDER",
        str(INSTANCE_DIR / "uploads"),
    )
    # Set to 0 to return to separate photo and symptom results, without deleting data.
    HYBRID_DECISION_ENABLED = os.environ.get("HYBRID_DECISION_ENABLED", "1") != "0"
    # Used only when the file exists, matches the model and passed every gate.
    CALIBRATION_PATH = os.environ.get(
        "CALIBRATION_PATH",
        str(PROJECT_ROOT / "models" / "calibration.json"),
    )
    MAX_CONTENT_LENGTH = 5 * 1024 * 1024
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"
    SESSION_COOKIE_SECURE = APP_ENV == "production"
    PERMANENT_SESSION_LIFETIME = timedelta(hours=12)
    SESSION_REFRESH_EACH_REQUEST = False
    WTF_CSRF_ENABLED = True
    WTF_CSRF_TIME_LIMIT = 3600
