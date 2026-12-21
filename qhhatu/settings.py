"""
Configuración de Django para QHHATU.

Los datos secretos (clave secreta, contraseña de MySQL) NO se escriben aquí:
se leen del archivo .env, que no se sube a GitHub. Ver .env.example.
"""

import os
from pathlib import Path

from django.core.exceptions import ImproperlyConfigured
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent

load_dotenv(BASE_DIR / ".env")


def env(nombre, defecto=None):
    """Lee una variable del .env. Si es obligatoria y falta, avisa claramente."""
    valor = os.environ.get(nombre, defecto)
    if valor is None:
        raise ImproperlyConfigured(f"Falta la variable {nombre} en el archivo .env")
    return valor


# --- Seguridad --------------------------------------------------------------

SECRET_KEY = env("SECRET_KEY")
DEBUG = env("DEBUG", "False") == "True"
ALLOWED_HOSTS = [h.strip() for h in env("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()]


# --- Aplicaciones -----------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    # Módulos de QHHATU
    "apps.core",
    "apps.cuentas",
    "apps.avisos",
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

ROOT_URLCONF = "qhhatu.urls"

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
                "apps.avisos.context_processors.favoritos",
                "apps.avisos.context_processors.moderacion",
            ],
        },
    },
]

WSGI_APPLICATION = "qhhatu.wsgi.application"


# --- Base de datos (MySQL) --------------------------------------------------

DATABASES = {
    "default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": env("DB_NAME", "qhhatu"),
        "USER": env("DB_USER", "qhhatu_user"),
        "PASSWORD": env("DB_PASSWORD"),
        "HOST": env("DB_HOST", "localhost"),
        "PORT": env("DB_PORT", "3306"),
        "OPTIONS": {
            "charset": "utf8mb4",
            "init_command": "SET sql_mode='STRICT_TRANS_TABLES'",
        },
        "TEST": {
            "NAME": "test_qhhatu",
            "CHARSET": "utf8mb4",
            "COLLATION": "utf8mb4_unicode_ci",
        },
    }
}


# --- Usuarios y contraseñas -------------------------------------------------

# Usuario propio: inicia sesión con correo (RF03) y el correo es único (RN01).
AUTH_USER_MODEL = "cuentas.Usuario"

AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.UserAttributeSimilarityValidator"},
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
    {"NAME": "django.contrib.auth.password_validation.NumericPasswordValidator"},
]


# --- Idioma y hora ----------------------------------------------------------

LANGUAGE_CODE = "es"
TIME_ZONE = "America/Lima"
USE_I18N = True
USE_TZ = True


# --- Archivos estáticos (CSS, logo) y subidos por usuarios (fotos) ----------

STATIC_URL = "static/"
STATICFILES_DIRS = [BASE_DIR / "static"]
STATIC_ROOT = BASE_DIR / "staticfiles"

MEDIA_URL = "media/"
MEDIA_ROOT = BASE_DIR / "media"

DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"


# --- Inicio y cierre de sesión ----------------------------------------------

LOGIN_URL = "cuentas:login"
LOGIN_REDIRECT_URL = "core:inicio"
LOGOUT_REDIRECT_URL = "core:inicio"


# --- Correo (recuperar contraseña) ------------------------------------------
# En tu PC los correos se muestran en la terminal (no se envían de verdad).
# En producción se configura un servidor SMTP real en el .env.

EMAIL_BACKEND = env("EMAIL_BACKEND", "django.core.mail.backends.console.EmailBackend")
EMAIL_HOST = env("EMAIL_HOST", "")
EMAIL_PORT = int(env("EMAIL_PORT", "587"))
EMAIL_HOST_USER = env("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = env("EMAIL_HOST_PASSWORD", "")
EMAIL_USE_TLS = env("EMAIL_USE_TLS", "True") == "True"
DEFAULT_FROM_EMAIL = env("DEFAULT_FROM_EMAIL", "QHHATU <no-responder@qhhatu.local>")

# Tamaño máximo de una foto subida (2 MB)
TAMANO_MAXIMO_IMAGEN = 2 * 1024 * 1024

# --- Avisos -----------------------------------------------------------------
FOTOS_POR_AVISO = 6                          # máximo de fotos en un aviso
TAMANO_MAXIMO_FOTO_AVISO = 8 * 1024 * 1024   # 8 MB por foto (luego se comprime a WebP)
AVISOS_ACTIVOS_POR_USUARIO = 20              # evita que una sola cuenta llene la web
