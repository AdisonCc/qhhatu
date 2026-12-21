from django.conf import settings


def _version_css():
    """En tu PC, cambia cada vez que recompilas el CSS, así el navegador no usa una copia vieja."""
    if not settings.DEBUG:
        return ""  # en producción el nombre del archivo ya incluye una huella (WhiteNoise)
    try:
        return int((settings.BASE_DIR / "static" / "css" / "qhhatu.css").stat().st_mtime)
    except OSError:
        return ""


def sitio(request):
    """Datos que usan varias plantillas."""
    return {
        "turnstile_site_key": settings.TURNSTILE_SITE_KEY,
        "correo_contacto": settings.CORREO_CONTACTO,
        "version_css": _version_css(),
        "google_verificacion": settings.GOOGLE_VERIFICACION,
    }
