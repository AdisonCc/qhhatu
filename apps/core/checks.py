"""
Revisión antes del lanzamiento. Se ejecuta con:  python manage.py check --deploy
Avisa de lo que falta configurar en el servidor real (archivo .env de producción).
"""
from django.conf import settings
from django.core.checks import Tags, Warning, register


@register(Tags.security, deploy=True)
def lista_de_lanzamiento(app_configs, **kwargs):
    avisos = []

    def falta(id_, mensaje, ayuda):
        avisos.append(Warning(mensaje, hint=ayuda, id=f"qhhatu.{id_}"))

    if not getattr(settings, "PRODUCCION", False):
        falta("W001", "ENTORNO no es 'produccion'.", "En el .env del servidor pon ENTORNO=produccion (activa HTTPS y cookies seguras).")
    if not settings.CORREO_CONTACTO:
        falta("W002", "Falta CORREO_CONTACTO.", "Los Términos y la Política de Privacidad muestran «[correo de contacto pendiente]».")
    if settings.EMAIL_BACKEND.endswith("console.EmailBackend"):
        falta("W003", "Los correos se escriben en la consola, no se envían.",
              "Configura EMAIL_BACKEND=apps.core.correo.BrevoBackend y BREVO_API_KEY (o los datos SMTP), o nadie podrá recuperar su contraseña.")
    if settings.DEFAULT_FROM_EMAIL.endswith(".local>") or settings.DEFAULT_FROM_EMAIL.endswith(".local"):
        falta("W004", "DEFAULT_FROM_EMAIL usa un dominio de prueba (.local).", "Usa un remitente real, por ejemplo: QHHATU <no-responder@tudominio.pe>.")
    if not (settings.TURNSTILE_SITE_KEY and settings.TURNSTILE_SECRET_KEY):
        falta("W005", "Falta Cloudflare Turnstile (anti-bots).", "Sin TURNSTILE_SITE_KEY y TURNSTILE_SECRET_KEY, los bots pueden crear cuentas y avisos.")
    if settings.ADMIN_URL == "admin/":
        falta("W006", "El panel de administración está en /admin/, la dirección que prueban los atacantes.",
              "Cambia ADMIN_URL por algo difícil de adivinar, por ejemplo: gestion-7f3k/.")
    return avisos
