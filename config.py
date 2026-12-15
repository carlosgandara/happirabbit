import os
from pathlib import Path
from dotenv import load_dotenv
from sqlalchemy.engine import make_url

load_dotenv(Path(__file__).with_name(".env"),interpolate=False)
LOCAL_DATABASE = Path(__file__).resolve().with_name("happi-local.db")


def database_uri(database_url):
    if not database_url:
        return f"sqlite:///{LOCAL_DATABASE.as_posix()}"
    url = make_url(database_url)
    if url.drivername in {"postgres", "postgresql", "postgresql+psycopg"}:
        return url.set(drivername="postgresql+psycopg2")
    return url


class Config:
    CONSENT_YEARS = int(os.getenv("CONSENT_YEARS", "4"))
    CONSENT_DEVICE_YEARS = int(os.getenv("CONSENT_DEVICE_YEARS", "4"))
    if not 1 <= CONSENT_DEVICE_YEARS <= CONSENT_YEARS <= 99:
        raise ValueError("Check consent retention periods")
    BEHIND_RAILWAY = bool(os.getenv("RAILWAY_ENVIRONMENT_ID"))
    TRUST_EDGE_IP = os.getenv("TRUST_EDGE_IP") == "1"
    NEON_AUTH_PREVIEW = os.getenv("NEON_AUTH_PREVIEW") == "1"
    NEON_AUTH_LINKING = os.getenv("NEON_AUTH_LINKING") == "1"
    NEON_AUTH_BASE_URL = os.getenv("NEON_AUTH_BASE_URL", "")
    MAIL_ENABLED = os.getenv("ENABLE_EMAIL") == "1"
    REMINDER_WORKER = os.getenv("REMINDER_WORKER") == "1"
    SECRET_KEY = os.getenv("SECRET_KEY")
    JWT_SECRET_KEY = os.getenv("JWT_SECRET_KEY")
    BASE_URL = os.getenv("BASE_URL", "").rstrip("/")
    BREVO_API_KEY = os.getenv("BREVO_API_KEY")
    EMAIL_FROM = os.getenv("EMAIL_FROM")
    POLICY_OPERATOR = os.getenv("POLICY_OPERATOR", "CG Group")
    POLICY_CONTACT = os.getenv("POLICY_CONTACT", "happirabit@happirabbit.com")
    COOKIE_SECURE = os.getenv("COOKIE_SECURE", "1") == "1"
    INITIALIZE_DATABASE = os.getenv("INITIALIZE_DATABASE") == "1"
    DATABASE_URL = os.getenv("DATABASE_URL")
    REQUIRE_EXISTING_DATABASE = os.getenv("REQUIRE_EXISTING_DATABASE") == "1"
    SQLALCHEMY_DATABASE_URI = database_uri(DATABASE_URL)
    SQLALCHEMY_TRACK_MODIFICATIONS = False
    SQLALCHEMY_ENGINE_OPTIONS = {"pool_pre_ping": True, "hide_parameters": True}
