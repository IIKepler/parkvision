"""Configuración local. PostgreSQL es obligatorio; no hay fallback a SQLite."""

import os
from pathlib import Path
from zoneinfo import ZoneInfo

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")


def env_bool(name, default=False):
    value = os.getenv(name, str(default)).lower()
    if value not in {"true", "false", "1", "0"}:
        raise ImproperlyConfigured(f"{name} debe ser true o false.")
    return value in {"true", "1"}


SECRET_KEY = os.getenv("DJANGO_SECRET_KEY", "")
if len(SECRET_KEY) < 50 or SECRET_KEY.startswith("CAMBIAR"):
    raise ImproperlyConfigured("Genera DJANGO_SECRET_KEY con python scripts/configure.py.")
DEBUG = env_bool("DJANGO_DEBUG")
LOCAL_HTTP = env_bool("PARKVISION_LOCAL_HTTP")
ALLOWED_HOSTS = [
    s.strip() for s in os.getenv("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]").split(",") if s.strip()
]
CSRF_TRUSTED_ORIGINS = [
    s.strip() for s in os.getenv("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",") if s.strip()
]

INSTALLED_APPS = [
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "accounts.apps.AccountsConfig",
    "operations.apps.OperationsConfig",
]
MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "operations.middleware.InstallationTimezoneMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "operations.middleware.PrivateResponseMiddleware",
]
ROOT_URLCONF = "config.urls"
TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                "operations.context.application_context",
            ]
        },
    }
]
WSGI_APPLICATION = "config.wsgi.application"
ASGI_APPLICATION = "config.asgi.application"
DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.postgresql",
        "NAME": os.getenv("POSTGRES_DB", "parkvision"),
        "USER": os.getenv("POSTGRES_USER", "parkvision"),
        "PASSWORD": os.getenv("POSTGRES_PASSWORD", ""),
        "HOST": os.getenv("POSTGRES_HOST", "127.0.0.1"),
        "PORT": os.getenv("POSTGRES_PORT", "5432"),
        "CONN_MAX_AGE": 0,
        "OPTIONS": {"connect_timeout": 5},
    }
}
AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 12}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]
LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "dashboard"
LOGOUT_REDIRECT_URL = "login"
LANGUAGE_CODE = "es-cl"
TIME_ZONE = os.getenv("PARKVISION_TIME_ZONE", "America/Santiago")
ZoneInfo(TIME_ZONE)
USE_I18N = True
USE_TZ = True
STATIC_URL = "/static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
STATICFILES_DIRS = [BASE_DIR / "static"]
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {"BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"},
}
# No existe ruta pública /media/. Las evidencias tendrán un endpoint autorizado.
MEDIA_ROOT = Path(os.getenv("PARKVISION_MEDIA_ROOT", BASE_DIR / "runtime" / "evidence"))
LIVE_CACHE_ROOT = Path(os.getenv("PARKVISION_LIVE_CACHE_ROOT", BASE_DIR / "runtime" / "live-cache"))
VIDEO_MAX_UPLOAD_BYTES = 1024 * 1024 * 1024
VISION_MODEL_PATH = Path(os.getenv("PARKVISION_MODEL_PATH", BASE_DIR / "runtime" / "models" / "yolo26s.pt"))
VISION_DEVICE = os.getenv("PARKVISION_VISION_DEVICE", "auto")
LIVE_INFERENCE = os.getenv("PARKVISION_LIVE_INFERENCE", "local")
MAQUETA_MAP = env_bool("PARKVISION_MAQUETA_MAP")
ONNX_URL = os.getenv("PARKVISION_ONNX_URL", "")
ONNX_TOKEN = os.getenv("PARKVISION_ONNX_TOKEN", "")
BROWSER_MODEL = Path(os.getenv("PARKVISION_BROWSER_MODEL", BASE_DIR / "runtime/models/yolo26s.onnx"))
BROWSER_ORT = BASE_DIR / "operations/browser-ort/node_modules/onnxruntime-web/dist"
if LIVE_INFERENCE not in ("local", "remote", "browser"):
    raise ImproperlyConfigured("PARKVISION_LIVE_INFERENCE debe ser local, remote o browser.")
if LIVE_INFERENCE == "remote":
    from operations.remote_inference import validate_remote

    try:
        validate_remote(ONNX_URL, ONNX_TOKEN)
    except ValueError as exc:
        raise ImproperlyConfigured(str(exc)) from exc
VISION_IMAGE_SIZE = int(os.getenv("PARKVISION_IMAGE_SIZE", "1280"))
if VISION_IMAGE_SIZE not in {640, 960, 1280}:
    raise ImproperlyConfigured("PARKVISION_IMAGE_SIZE debe ser 640, 960 o 1280.")
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"
SESSION_COOKIE_HTTPONLY = True
SESSION_COOKIE_SAMESITE = "Lax"
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_AGE = 8 * 60 * 60
SESSION_EXPIRE_AT_BROWSER_CLOSE = True
SESSION_COOKIE_SECURE = not LOCAL_HTTP
CSRF_COOKIE_SECURE = not LOCAL_HTTP
SECURE_SSL_REDIRECT = not LOCAL_HTTP
SECURE_HSTS_SECONDS = 0 if LOCAL_HTTP else 31536000
SECURE_HSTS_INCLUDE_SUBDOMAINS = not LOCAL_HTTP
SECURE_HSTS_PRELOAD = not LOCAL_HTTP
SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "same-origin"
X_FRAME_OPTIONS = "DENY"
# Uvicorn termina TLS directamente; no se confía en cabeceras de proxy del cliente.
LOGIN_ATTEMPT_LIMIT = 5
LOGIN_LOCKOUT_SECONDS = 300
