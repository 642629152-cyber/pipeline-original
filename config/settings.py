import os
import sys
from pathlib import Path

import environ

BASE_DIR = Path(__file__).resolve().parent.parent

# Where user data (database, uploaded files) is stored. When running as a
# packaged desktop app (PyInstaller .exe), the program files live in a
# temporary, read-only folder, so user data must be written to a persistent,
# writable location instead. A normal dev run keeps using the project's own
# "data" folder exactly as before.
if os.environ.get("PIPELINE_DATA_DIR"):
    # Explicit override, e.g. for running from source against the same data
    # folder a packaged build uses.
    DATA_DIR = Path(os.environ["PIPELINE_DATA_DIR"])
elif getattr(sys, "frozen", False):
    # Deliberately NOT under AppData: Claude Desktop is an MSIX-packaged app,
    # and Windows silently redirects AppData writes from anything it launches
    # (including Pipeline-mcp.exe) into Claude's own private LocalCache. The
    # app window and the Claude connector then each get a separate database.
    # The user profile folder isn't virtualized, so both see the same file.
    # Keep in sync with desktop._writable_data_dir().
    DATA_DIR = Path.home() / "Pipeline Data"
else:
    DATA_DIR = BASE_DIR / "data"

(DATA_DIR / "db").mkdir(parents=True, exist_ok=True)
(DATA_DIR / "media").mkdir(parents=True, exist_ok=True)

env = environ.Env(DEBUG=(bool, False))
environ.Env.read_env(BASE_DIR / ".env")



def _load_secret_key():
    """Use SECRET_KEY from the environment/.env when it holds a real value.
    Otherwise generate a random one once and keep it in the data folder, so a
    fresh install never runs on a published or placeholder key."""
    key = env("SECRET_KEY", default="").strip()
    if key and key != "change-me":
        return key
    key_file = DATA_DIR / "secret_key.txt"
    if key_file.exists():
        existing = key_file.read_text(encoding="utf-8").strip()
        if existing:
            return existing
    from django.core.management.utils import get_random_secret_key

    key = get_random_secret_key()
    key_file.write_text(key, encoding="utf-8")
    return key


SECRET_KEY = _load_secret_key()
DEBUG = env.bool("DEBUG", default=True)
ALLOWED_HOSTS = env.list("ALLOWED_HOSTS", default=["127.0.0.1", "localhost"])

INSTALLED_APPS = [
    "adminita",
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "rest_framework.authtoken",
    "crm",
    "research",
]

# OAuth 2.1 Authorization Server for the Claude connector. Self-hosted only: the
# packaged desktop app does not ship django-oauth-toolkit, so it is added only
# when installed (requirements-server.txt installs it on the VPS).
try:
    import oauth2_provider  # noqa: F401

    INSTALLED_APPS.append("oauth2_provider")
except ImportError:
    pass

# The frontend (contact_list.html etc.) is server-rendered Django views, not
# API calls, so this only gates the REST endpoints (/api/contacts/,
# /api/research/...) themselves. SessionAuthentication covers a logged-in
# browser hitting the browsable API; TokenAuthentication covers scripts (see
# crm.management.commands.issue_api_token).
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": [
        "rest_framework.authentication.SessionAuthentication",
        "rest_framework.authentication.TokenAuthentication",
    ],
    "DEFAULT_PERMISSION_CLASSES": [
        "rest_framework.permissions.IsAuthenticated",
    ],
}

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.locale.LocaleMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
            ],
        },
    },
]

WSGI_APPLICATION = "config.wsgi.application"

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.sqlite3",
        "NAME": DATA_DIR / "db" / "db.sqlite3",
    }
}

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]

LANGUAGE_CODE = "en-gb"
LANGUAGES = [("en-gb", "English"), ("zh-hans", "简体中文")]
LANGUAGE_COOKIE_NAME = "pipeline_language"
LANGUAGE_COOKIE_HTTPONLY = True
LANGUAGE_COOKIE_SAMESITE = "Lax"
LOCALE_PATHS = [BASE_DIR / "locale"]
TIME_ZONE = "Europe/London"
USE_I18N = True
USE_TZ = True

STATIC_URL = "static/"
STATIC_ROOT = BASE_DIR / "staticfiles"
# The compiled stylesheet (static/css/output.css) lives here; see package.json.
STATICFILES_DIRS = [BASE_DIR / "static"]

# Desktop (PyWebView) mode: let WhiteNoise serve admin/DRF's static files
# straight from the installed packages via the staticfiles finders, so the
# packaged app works without having run collectstatic.
if os.environ.get("PIPELINE_DESKTOP") == "1":
    WHITENOISE_USE_FINDERS = True
    WHITENOISE_AUTOREFRESH = True

MEDIA_URL = "/media/"
MEDIA_ROOT = DATA_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# Browsers share cookies across every port on 127.0.0.1, and the desktop app
# picks a random port each launch. Other local Django apps (e.g. Lead
# Generation Studio) also use the default "sessionid"/"csrftoken" names, so
# logging into one silently logged you out of the other. Unique names keep
# Pipeline's login separate.
SESSION_COOKIE_NAME = "pipeline_sessionid"
CSRF_COOKIE_NAME = "pipeline_csrftoken"

LOGIN_URL = "login"
LOGIN_REDIRECT_URL = "crm:contact_list"
LOGOUT_REDIRECT_URL = "login"

# Used by crm.management.commands.followup_reminders to build links in the
# reminder email, and as DEFAULT_FROM_EMAIL's domain when nothing else is set.
# The first login. Leave the password empty to get a random one (see
# crm/management/commands/create_default_user.py).
DEFAULT_USER_EMAIL = env("DEFAULT_USER_EMAIL", default="owner@example.com")
DEFAULT_USER_PASSWORD = env("DEFAULT_USER_PASSWORD", default="")

PRIMARY_DOMAIN = env("PRIMARY_DOMAIN", default="http://127.0.0.1:8000")
FOLLOWUP_REMINDER_TO = env("FOLLOWUP_REMINDER_TO", default="")
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", default="pipeline@example.com")

# Follow-up reminder emails. With no mail settings, reminders are printed to the
# terminal instead of sent. To send real email, set EMAIL_BACKEND to
# django.core.mail.backends.smtp.EmailBackend and fill in the EMAIL_HOST values
# (see .env.example).
EMAIL_BACKEND = env(
    "EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend"
)
EMAIL_HOST = env("EMAIL_HOST", default="localhost")
EMAIL_PORT = env.int("EMAIL_PORT", default=587)
EMAIL_HOST_USER = env("EMAIL_HOST_USER", default="")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", default="")
EMAIL_USE_TLS = env.bool("EMAIL_USE_TLS", default=True)


# -----------------------------------------------------------------------------
# Self-hosted server (pipeline.djangify.com). The packaged desktop app ignores
# everything below: none of these switches are set there.
# -----------------------------------------------------------------------------
if env.bool("PIPELINE_SERVER", default=False):
    # Caddy terminates HTTPS and passes X-Forwarded-Proto to gunicorn.
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    LANGUAGE_COOKIE_SECURE = True
    CSRF_TRUSTED_ORIGINS = env.list("CSRF_TRUSTED_ORIGINS", default=[])

# Claude connector: Django is the OAuth Authorization Server, the mcp_server.app
# sidecar is the Resource Server. Same design as every other self-hosted Djangify
# site. PKCE (S256) required; one scope, "mcp".
OAUTH2_PROVIDER = {
    "PKCE_REQUIRED": True,
    "SCOPES": {"mcp": "Read and manage this Pipeline via MCP"},
    "DEFAULT_SCOPES": ["mcp"],
    "ACCESS_TOKEN_EXPIRE_SECONDS": env.int("MCP_ACCESS_TOKEN_EXPIRE_SECONDS", default=36000),
    "REFRESH_TOKEN_EXPIRE_SECONDS": env.int("MCP_REFRESH_TOKEN_EXPIRE_SECONDS", default=5184000),
    "ALLOWED_REDIRECT_URI_SCHEMES": env.list("MCP_ALLOWED_REDIRECT_URI_SCHEMES", default=["https"]),
}

# Error alerts: unhandled errors are emailed through the central alert mailbox,
# independent of this app's own mail. Off when no alert login is set, so the
# desktop app never tries to send. See crm/alerts.py.
ALERT_EMAIL_HOST = env("ALERT_EMAIL_HOST", default="smtp.gmail.com")
ALERT_EMAIL_PORT = env.int("ALERT_EMAIL_PORT", default=587)
ALERT_EMAIL_USE_TLS = env.bool("ALERT_EMAIL_USE_TLS", default=True)
ALERT_EMAIL_HOST_USER = env("ALERT_EMAIL_HOST_USER", default="")
ALERT_EMAIL_HOST_PASSWORD = env("ALERT_EMAIL_HOST_PASSWORD", default="")
ADMINS = [("Site Admin", env("ALERT_EMAIL_TO", default="admin@example.com"))]
SERVER_EMAIL = env("SERVER_EMAIL", default="pipeline@example.com")

LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "filters": {
        "disable_disallowed_host": {"()": "crm.alerts.DisallowedHostFilter"},
    },
    "handlers": {
        "mail_admins": {
            "level": "ERROR",
            "class": "crm.alerts.CentralAdminEmailHandler",
            "include_html": True,
            "filters": ["disable_disallowed_host"],
        },
    },
    "loggers": {
        "django": {"handlers": ["mail_admins"], "level": "ERROR", "propagate": True},
    },
}
