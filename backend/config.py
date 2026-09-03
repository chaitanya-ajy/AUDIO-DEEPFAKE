import os
import secrets
from datetime import timedelta
from dotenv import load_dotenv
from urllib.parse import quote_plus

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
INSTANCE_DIR = os.path.join(BASE_DIR, "instance")
DEFAULT_SQLITE_PATH = os.path.join(INSTANCE_DIR, "audio_detect_db.sqlite3")
load_dotenv(os.path.join(BASE_DIR, ".env"))


class Config:
    # --- MySQL ---
    DB_USER = os.environ.get("DB_USER", "root")
    DB_PASSWORD = os.environ.get("DB_PASSWORD", "")
    DB_HOST = os.environ.get("DB_HOST", "localhost")
    DB_PORT = os.environ.get("DB_PORT", "3306")
    DB_NAME = os.environ.get("DB_NAME", "audio_detect_db")

    DATABASE_URL = os.environ.get("DATABASE_URL")
    # Use SQLite locally if no DATABASE_URL is set, otherwise use MySQL
    SQLALCHEMY_DATABASE_URI = DATABASE_URL or (
        f"sqlite:///{DEFAULT_SQLITE_PATH}"
        if os.environ.get("USE_SQLITE", "true").lower() in ("true", "1", "yes")
        else (
            "mysql+pymysql://"
            f"{quote_plus(DB_USER)}:{quote_plus(DB_PASSWORD)}@"
            f"{DB_HOST}:{DB_PORT}/{DB_NAME}"
        )
    )
    DEFAULT_SQLITE_PATH = DEFAULT_SQLITE_PATH
    SQLALCHEMY_ENGINE_OPTIONS = {"connect_args": {"check_same_thread": False}} if SQLALCHEMY_DATABASE_URI.startswith("sqlite") else {}
    SQLALCHEMY_TRACK_MODIFICATIONS = False

    # --- Auth ---
    JWT_SECRET_KEY = os.environ.get("JWT_SECRET_KEY") or secrets.token_urlsafe(48)
    JWT_ACCESS_TOKEN_EXPIRES = timedelta(days=7)

    # --- Uploads ---
    UPLOAD_FOLDER = os.path.join(BASE_DIR, "uploads")
    ALLOWED_EXTENSIONS = {"wav", "mp3", "m4a", "flac", "ogg", "webm", "mp4", "mov", "avi", "mkv"}
    MAX_CONTENT_LENGTH = 25 * 1024 * 1024  # 25 MB
    MAX_AUDIO_DURATION_SECONDS = int(os.environ.get("MAX_AUDIO_DURATION_SECONDS", "900"))

    # --- ML ---
    MODEL_PATH = os.path.join(BASE_DIR, "ml", "model.pkl")

    # --- CORS ---
    CORS_ORIGINS = [
        origin.strip()
        for origin in os.environ.get("CORS_ORIGINS", "http://localhost:5176").split(",")
        if origin.strip()
    ]

    # --- Email (for verification, password reset, notifications) ---
    SMTP_HOST = os.environ.get("SMTP_HOST", "smtp.gmail.com")
    SMTP_PORT = int(os.environ.get("SMTP_PORT", "587"))
    SMTP_USER = os.environ.get("SMTP_USER", "")
    SMTP_PASSWORD = os.environ.get("SMTP_PASSWORD", "")
    SMTP_FROM = os.environ.get("SMTP_FROM", SMTP_USER)
    SMTP_USE_TLS = os.environ.get("SMTP_USE_TLS", "true").lower() in ("true", "1", "yes")
    EMAIL_VERIFICATION_EXPIRE_HOURS = int(os.environ.get("EMAIL_VERIFICATION_EXPIRE_HOURS", "24"))
    PASSWORD_RESET_EXPIRE_HOURS = int(os.environ.get("PASSWORD_RESET_EXPIRE_HOURS", "2"))

    # --- Rate Limiting ---
    RATE_LIMIT_ENABLED = os.environ.get("RATE_LIMIT_ENABLED", "true").lower() in ("true", "1", "yes")
    RATE_LIMIT_REQUESTS = int(os.environ.get("RATE_LIMIT_REQUESTS", "100"))
    RATE_LIMIT_WINDOW_SECONDS = int(os.environ.get("RATE_LIMIT_WINDOW_SECONDS", "60"))
    RATE_LIMIT_AUTH_REQUESTS = int(os.environ.get("RATE_LIMIT_AUTH_REQUESTS", "10"))
    RATE_LIMIT_AUTH_WINDOW_SECONDS = int(os.environ.get("RATE_LIMIT_AUTH_WINDOW_SECONDS", "60"))
    RATE_LIMIT_DETECT_REQUESTS = int(os.environ.get("RATE_LIMIT_DETECT_REQUESTS", "20"))
    RATE_LIMIT_DETECT_WINDOW_SECONDS = int(os.environ.get("RATE_LIMIT_DETECT_WINDOW_SECONDS", "60"))

    # --- Caching ---
    CACHE_ENABLED = os.environ.get("CACHE_ENABLED", "true").lower() in ("true", "1", "yes")
    CACHE_MAX_SIZE = int(os.environ.get("CACHE_MAX_SIZE", "256"))
    CACHE_TTL_SECONDS = int(os.environ.get("CACHE_TTL_SECONDS", "3600"))
    REDIS_URL = os.environ.get("REDIS_URL", "")

    # --- Background Queue ---
    QUEUE_ENABLED = os.environ.get("QUEUE_ENABLED", "true").lower() in ("true", "1", "yes")
    QUEUE_MAX_JOBS = int(os.environ.get("QUEUE_MAX_JOBS", "100"))
    QUEUE_RETRY_MAX = int(os.environ.get("QUEUE_RETRY_MAX", "3"))
    QUEUE_RETRY_DELAY_SECONDS = int(os.environ.get("QUEUE_RETRY_DELAY_SECONDS", "5"))

    # --- Bulk Upload ---
    BULK_UPLOAD_MAX_FILES = int(os.environ.get("BULK_UPLOAD_MAX_FILES", "50"))
    BULK_UPLOAD_MAX_SIZE_MB = int(os.environ.get("BULK_UPLOAD_MAX_SIZE_MB", "250"))

    # --- PDF Reports ---
    PDF_REPORT_ENABLED = os.environ.get("PDF_REPORT_ENABLED", "true").lower() in ("true", "1", "yes")
    PDF_REPORT_DIR = os.path.join(BASE_DIR, "reports")

    # --- Teams ---
    TEAM_MAX_FREE_MEMBERS = int(os.environ.get("TEAM_MAX_FREE_MEMBERS", "5"))
    TEAM_FREE_QUOTA = int(os.environ.get("TEAM_FREE_QUOTA", "100"))
    TEAM_INVITE_EXPIRE_DAYS = int(os.environ.get("TEAM_INVITE_EXPIRE_DAYS", "7"))

    # --- API Keys ---
    API_KEY_LENGTH = int(os.environ.get("API_KEY_LENGTH", "32"))
    API_KEY_EXPIRE_DAYS = int(os.environ.get("API_KEY_EXPIRE_DAYS", "90"))

    # --- Webhooks ---
    WEBHOOK_MAX_FAILURES = int(os.environ.get("WEBHOOK_MAX_FAILURES", "5"))
    WEBHOOK_RETRY_DELAY_SECONDS = int(os.environ.get("WEBHOOK_RETRY_DELAY_SECONDS", "60"))

    # --- Shares ---
    SHARE_ID_LENGTH = int(os.environ.get("SHARE_ID_LENGTH", "16"))
    SHARE_EXPIRE_DAYS = int(os.environ.get("SHARE_EXPIRE_DAYS", "30"))

    # --- Analytics ---
    ANALYTICS_RETENTION_DAYS = int(os.environ.get("ANALYTICS_RETENTION_DAYS", "365"))