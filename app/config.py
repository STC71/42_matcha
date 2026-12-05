"""
Configuración de la aplicación según el entorno.
Todas las variables sensibles se leen desde el archivo .env
"""

"""
Qué hace:
Centraliza toda la configuración. 
Lee las variables del .env y define clases distintas según el entorno (development / production / testing).
"""

import json
import os
from datetime import timedelta
from dotenv import load_dotenv

load_dotenv()


def _load_rtc_ice_servers():
    raw = os.getenv(
        "RTC_ICE_SERVERS",
        '[{"urls":"stun:stun.l.google.com:19302"}]',
    )
    try:
        servers = json.loads(raw)
    except json.JSONDecodeError as error:
        raise ValueError("RTC_ICE_SERVERS must be a JSON array.") from error
    if not isinstance(servers, list) or not servers:
        raise ValueError("RTC_ICE_SERVERS must be a non-empty JSON array.")
    if any(
        not isinstance(server, dict)
        or (
            isinstance(server.get("urls"), str)
            and not server["urls"].strip()
        )
        or (
            isinstance(server.get("urls"), list)
            and (
                not server["urls"]
                or any(
                    not isinstance(url, str) or not url.strip()
                    for url in server["urls"]
                )
            )
        )
        or not isinstance(server.get("urls"), (str, list))
        for server in servers
    ):
        raise ValueError("Each RTC ICE server must define a URL.")
    return servers


class Config:
    # ----------------------------------------------------------
    # Aplicación
    # ----------------------------------------------------------
    SECRET_KEY = os.getenv("SECRET_KEY", "dev-secret-change-me-in-production")
    APP_NAME = os.getenv("APP_NAME", "Matcha")
    APP_URL = os.getenv("APP_URL", "http://localhost:5000")
    APP_TIMEZONE = os.getenv("APP_TIMEZONE", "Europe/Madrid")
    RTC_ICE_SERVERS = _load_rtc_ice_servers()
    FORTYTWO_CLIENT_ID = os.getenv("FORTYTWO_CLIENT_ID", "")
    FORTYTWO_CLIENT_SECRET = os.getenv("FORTYTWO_CLIENT_SECRET", "")
    FORTYTWO_REDIRECT_URI = os.getenv(
        "FORTYTWO_REDIRECT_URI",
        f"{APP_URL.rstrip('/')}/auth/42/callback",
    )

    # ----------------------------------------------------------
    # Base de datos
    # ----------------------------------------------------------
    DATABASE_URL = os.getenv(
        "DATABASE_URL",
        "postgresql://matcha:matcha_secret_change_me@db:5432/matcha",
    )

    # ----------------------------------------------------------
    # Sesiones
    # ----------------------------------------------------------
    PERMANENT_SESSION_LIFETIME = timedelta(
        seconds=int(os.getenv("PERMANENT_SESSION_LIFETIME", 604800))  # 7 días
    )
    SESSION_COOKIE_SECURE = os.getenv("SESSION_COOKIE_SECURE", "false").lower() == "true"
    SESSION_COOKIE_HTTPONLY = True
    SESSION_COOKIE_SAMESITE = "Lax"

    # ----------------------------------------------------------
    # Seguridad y uploads
    # ----------------------------------------------------------
    PASSWORD_MIN_LENGTH = int(os.getenv("PASSWORD_MIN_LENGTH", 8))
    MAX_CONTENT_LENGTH = int(os.getenv("MAX_CONTENT_LENGTH", 16 * 1024 * 1024))  # 16 MB
    UPLOAD_FOLDER = os.getenv("UPLOAD_FOLDER", "uploads")
    ALLOWED_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

    # ----------------------------------------------------------
    # Email (MailHog en desarrollo)
    # ----------------------------------------------------------
    MAIL_SERVER = os.getenv("MAIL_SERVER", "mailhog")
    MAIL_PORT = int(os.getenv("MAIL_PORT", 1025))
    MAIL_USE_TLS = os.getenv("MAIL_USE_TLS", "false").lower() == "true"
    MAIL_USE_SSL = os.getenv("MAIL_USE_SSL", "false").lower() == "true"
    MAIL_USERNAME = os.getenv("MAIL_USERNAME")
    MAIL_PASSWORD = os.getenv("MAIL_PASSWORD")
    MAIL_DEFAULT_SENDER = os.getenv("MAIL_DEFAULT_SENDER", "noreply@matcha.local")

    # ----------------------------------------------------------
    # Real-time (SocketIO)
    # ----------------------------------------------------------
    SOCKETIO_MESSAGE_QUEUE = os.getenv("SOCKETIO_MESSAGE_QUEUE", "redis://redis:6379/0")


class DevelopmentConfig(Config):
    DEBUG = True
    TESTING = False


class ProductionConfig(Config):
    DEBUG = False
    TESTING = False
    SESSION_COOKIE_SECURE = True


class TestingConfig(Config):
    DEBUG = True
    TESTING = True
    SOCKETIO_MESSAGE_QUEUE = None


config_by_name = {
    "development": DevelopmentConfig,
    "production": ProductionConfig,
    "testing": TestingConfig,
}
