"""
Configuración de Django para QHHATU.

Los datos secretos (clave secreta, contraseña de MySQL) NO se escriben aquí:
se leen del archivo .env, que no se sube a GitHub. Ver .env.example.
"""

import os
from datetime import timedelta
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

# "produccion" activa HTTPS obligatorio, cookies seguras y archivos estáticos optimizados.
PRODUCCION = env("ENTORNO", "desarrollo") == "produccion"

# Dirección del panel de administración. En producción usa una difícil de adivinar (ej. "gestion-7f3k/").
ADMIN_URL = env("ADMIN_URL", "admin/")


# --- Aplicaciones -----------------------------------------------------------

INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "django.contrib.sitemaps",
    "axes",  # bloquea intentos repetidos de adivinar contraseñas
    # Módulos de QHHATU
    "apps.core",
    "apps.cuentas",
    "apps.avisos",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "whitenoise.middleware.WhiteNoiseMiddleware",  # sirve CSS, JS e imágenes del sitio
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
    "axes.middleware.AxesMiddleware",  # debe ir al final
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
                "apps.core.context_processors.sitio",
                "apps.avisos.context_processors.favoritos",
                "apps.avisos.context_processors.moderacion",
            ],
        },
    },
]

WSGI_APPLICATION = "qhhatu.wsgi.application"


# --- Base de datos -----------------------------------------------------------
# MySQL es la base de datos de QHHATU. SQLite (un solo archivo, sin servidor) solo se usa
# para probar gratis en PythonAnywhere, donde las cuentas gratis nuevas no tienen MySQL.
# Se elige en el .env con DB_MOTOR=mysql (por defecto) o DB_MOTOR=sqlite.

DB_MOTOR = env("DB_MOTOR", "mysql").lower()

if DB_MOTOR == "sqlite":
    DATABASES = {
        "default": {
            "ENGINE": "django.db.backends.sqlite3",
            "NAME": BASE_DIR / env("DB_ARCHIVO", "qhhatu.sqlite3"),
            "OPTIONS": {"timeout": 20},  # espera si otra petición está escribiendo
        }
    }
elif DB_MOTOR == "mysql":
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
                "NAME": env("DB_TEST_NAME", "test_qhhatu"),
                "CHARSET": "utf8mb4",
                "COLLATION": "utf8mb4_unicode_ci",
            },
        }
    }
else:
    raise ImproperlyConfigured("DB_MOTOR en el .env debe ser mysql o sqlite")


# --- Usuarios y contraseñas -------------------------------------------------

# Usuario propio: inicia sesión con correo (RF03) y el correo es único (RN01).
AUTH_USER_MODEL = "cuentas.Usuario"

AUTHENTICATION_BACKENDS = [
    "axes.backends.AxesStandaloneBackend",  # primero: revisa si la cuenta o la IP están bloqueadas
    "django.contrib.auth.backends.ModelBackend",
]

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
# Clave de la API de Brevo, si EMAIL_BACKEND=apps.core.correo.BrevoBackend (ver apps/core/correo.py)
BREVO_API_KEY = env("BREVO_API_KEY", "")

# --- Avisos -----------------------------------------------------------------
FOTOS_POR_AVISO = 3                          # máximo de fotos en un aviso (cuida el espacio del servidor)
TAMANO_MAXIMO_FOTO_AVISO = 8 * 1024 * 1024   # 8 MB por foto (luego se comprime a WebP)
AVISOS_ACTIVOS_POR_USUARIO = 20              # evita que una sola cuenta llene la web
DIAS_CONSERVAR_AVISOS = 90                   # luego "limpiar_avisos" borra fotos de avisos eliminados o vencidos


# --- Protección contra robo de contraseñas (django-axes) ---------------------
# 5 intentos fallidos con el mismo correo desde la misma IP = bloqueo de 30 minutos.
AXES_FAILURE_LIMIT = 5
AXES_COOLOFF_TIME = timedelta(minutes=30)
AXES_LOCKOUT_PARAMETERS = [["username", "ip_address"]]
AXES_RESET_ON_SUCCESS = True
# El formulario de inicio de sesión envía el correo en el campo "username" (así funciona Django).
AXES_USERNAME_FORM_FIELD = "username"
AXES_LOCKOUT_TEMPLATE = "cuentas/bloqueo.html"
# Cabecera con la IP real del visitante cuando hay un servidor intermedio delante de Django.
# Vacía en tu PC. En PythonAnywhere: HTTP_X_REAL_IP. Ver apps/core/red.py.
IP_CABECERA = env("IP_CABECERA", "")
AXES_CLIENT_IP_CALLABLE = "apps.core.red.ip_cliente"


# --- Anti-bots: Cloudflare Turnstile (gratis y respetuoso con la privacidad) --
# Si las claves están vacías (en tu PC), el captcha no se muestra.
TURNSTILE_SITE_KEY = env("TURNSTILE_SITE_KEY", "")
# Código de Google Search Console (método "etiqueta HTML"): solo el valor de content="..."
GOOGLE_VERIFICACION = env("GOOGLE_VERIFICACION", "")
TURNSTILE_SECRET_KEY = env("TURNSTILE_SECRET_KEY", "")

# Correo público para consultas y solicitudes de datos personales (aparece en Términos y Privacidad)
CORREO_CONTACTO = env("CORREO_CONTACTO", "")


# --- Archivos subidos ---------------------------------------------------------
FILE_UPLOAD_PERMISSIONS = 0o644
DATA_UPLOAD_MAX_MEMORY_SIZE = 5 * 1024 * 1024
DATA_UPLOAD_MAX_NUMBER_FILES = 10


# --- Producción ---------------------------------------------------------------
STORAGES = {
    "default": {"BACKEND": "django.core.files.storage.FileSystemStorage"},
    "staticfiles": {
        "BACKEND": "whitenoise.storage.CompressedManifestStaticFilesStorage"
        if PRODUCCION else "django.contrib.staticfiles.storage.StaticFilesStorage",
    },
}

CSRF_TRUSTED_ORIGINS = [o.strip() for o in env("CSRF_TRUSTED_ORIGINS", "").split(",") if o.strip()]

SECURE_CONTENT_TYPE_NOSNIFF = True
SECURE_REFERRER_POLICY = "strict-origin-when-cross-origin"
SESSION_COOKIE_HTTPONLY = True
X_FRAME_OPTIONS = "DENY"

if PRODUCCION:
    SECURE_PROXY_SSL_HEADER = ("HTTP_X_FORWARDED_PROTO", "https")
    # Si el hosting ya obliga a usar HTTPS (PythonAnywhere: "Force HTTPS"), puede ponerse en False.
    SECURE_SSL_REDIRECT = env("REDIRIGIR_HTTPS", "True") == "True"
    SESSION_COOKIE_SECURE = True
    CSRF_COOKIE_SECURE = True
    SECURE_HSTS_SECONDS = int(env("HSTS_SEGUNDOS", "3600"))  # sube a 31536000 cuando todo funcione
    SECURE_HSTS_INCLUDE_SUBDOMAINS = True
    SECURE_HSTS_PRELOAD = False
    ADMINS = [("QHHATU", a) for a in env("CORREO_ADMIN", "").split(",") if a]
    SERVER_EMAIL = DEFAULT_FROM_EMAIL


# --- Registro de errores ------------------------------------------------------
LOGGING = {
    "version": 1,
    "disable_existing_loggers": False,
    "formatters": {"simple": {"format": "{asctime} {levelname} {name}: {message}", "style": "{"}},
    "handlers": {
        "consola": {"class": "logging.StreamHandler", "formatter": "simple"},
        "correo_admin": {"class": "django.utils.log.AdminEmailHandler", "level": "ERROR"},
    },
    "root": {"handlers": ["consola"], "level": "WARNING"},
    "loggers": {
        "django.request": {"handlers": ["consola", "correo_admin"], "level": "ERROR", "propagate": False},
    },
}

CSRF_FAILURE_VIEW = "apps.core.views.error_csrf"

# HSTS "preload" se deja apagado a propósito: es casi irreversible. Actívalo solo cuando
# el dominio y todos sus subdominios funcionen con HTTPS por varios meses.
SILENCED_SYSTEM_CHECKS = ["security.W021"]
