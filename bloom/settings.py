"""
Django settings for the BLOOM online flower store.

Values that differ between machines (secret key, debug flag, MySQL
credentials) are read from environment variables so the same settings
module works in development and in production.  A local `.env` file is
loaded automatically when `python-dotenv` is installed.
"""

import os
from pathlib import Path

from dotenv import load_dotenv

# BASE_DIR points at the repository root (the folder holding manage.py).
BASE_DIR = Path(__file__).resolve().parent.parent

# Read key/value pairs from <BASE_DIR>/.env into os.environ (never overrides
# variables that are already exported by the shell / process manager).
load_dotenv(BASE_DIR / ".env")


def env_bool(name, default=False):
    """Read a boolean-ish environment variable ("1", "true", "yes")."""
    return os.environ.get(name, str(default)).strip().lower() in {"1", "true", "yes", "on"}


# --------------------------------------------------------------------------- #
# Core                                                                        #
# --------------------------------------------------------------------------- #

SECRET_KEY = os.environ.get(
    "DJANGO_SECRET_KEY",
    "django-insecure-change-me-in-production-bloom-flower-store",
)

DEBUG = env_bool("DJANGO_DEBUG", True)

ALLOWED_HOSTS = [
    h.strip()
    for h in os.environ.get("DJANGO_ALLOWED_HOSTS", "localhost,127.0.0.1,[::1]").split(",")
    if h.strip()
]

# Hosts that are trusted for CSRF-protected POSTs (needed behind a proxy /
# when the site is reached through a tunnelled https URL).
CSRF_TRUSTED_ORIGINS = [
    o.strip()
    for o in os.environ.get("DJANGO_CSRF_TRUSTED_ORIGINS", "").split(",")
    if o.strip()
]


# --------------------------------------------------------------------------- #
# Applications                                                                #
# --------------------------------------------------------------------------- #

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Local apps
    "web.apps.WebConfig",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "bloom.urls"

TEMPLATES = [
    {
        "BACKEND": "django.template.backends.django.DjangoTemplates",
        # Project-wide templates live in <BASE_DIR>/templates; app templates
        # are still discovered through APP_DIRS.
        "DIRS": [BASE_DIR / "templates"],
        "APP_DIRS": True,
        "OPTIONS": {
            "context_processors": [
                "django.template.context_processors.debug",
                "django.template.context_processors.request",
                "django.contrib.auth.context_processors.auth",
                "django.contrib.messages.context_processors.messages",
                # Makes `categories` and `cart_count` available in every
                # template so the navbar can render without per-view work.
                "web.context_processors.storefront",
            ],
        },
    },
]

WSGI_APPLICATION = "bloom.wsgi.application"


# --------------------------------------------------------------------------- #
# Database - MySQL                                                            #
# --------------------------------------------------------------------------- #

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.environ.get("MYSQL_DATABASE", "bloom_db"),
        "USER": os.environ.get("MYSQL_USER", "bloom"),
        "PASSWORD": os.environ.get("MYSQL_PASSWORD", "bloom_pass"),
        "HOST": os.environ.get("MYSQL_HOST", "127.0.0.1"),
        "PORT": os.environ.get("MYSQL_PORT", "3306"),
        "OPTIONS": {
            "charset": "utf8mb4",
            # STRICT_TRANS_TABLES turns silent truncation into an error.
            "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
        },
        "TEST": {"CHARSET": "utf8mb4", "COLLATION": "utf8mb4_unicode_ci"},
    }
}

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --------------------------------------------------------------------------- #
# Password validation                                                         #
# --------------------------------------------------------------------------- #

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator"},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# --------------------------------------------------------------------------- #
# Internationalisation                                                        #
# --------------------------------------------------------------------------- #

LANGUAGE_CODE = "en-us"
TIME_ZONE = os.environ.get("DJANGO_TIME_ZONE", "UTC")
USE_I18N = True
USE_TZ = True


# --------------------------------------------------------------------------- #
# Static & media files                                                        #
# --------------------------------------------------------------------------- #

STATIC_URL = "/static/"
# Hand-written assets (css/js/images) that ship with the repository.
STATICFILES_DIRS = [os.path.join(BASE_DIR, "static")]
# Target of `manage.py collectstatic` for production deployments.
STATIC_ROOT = os.path.join(BASE_DIR, "staticfiles")

MEDIA_URL = "/media/"
# Product images uploaded through the Django admin.
MEDIA_ROOT = os.path.join(BASE_DIR, "media")


# --------------------------------------------------------------------------- #
# Authentication                                                              #
# --------------------------------------------------------------------------- #

LOGIN_URL = "web:login"
LOGIN_REDIRECT_URL = "web:index"
LOGOUT_REDIRECT_URL = "web:index"

# Keep the cart alive for two weeks of inactivity.
SESSION_COOKIE_AGE = 60 * 60 * 24 * 14
SESSION_SAVE_EVERY_REQUEST = True

MESSAGE_STORAGE = "django.contrib.messages.storage.session.SessionStorage"
