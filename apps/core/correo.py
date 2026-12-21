"""
Envío de correos con la API web de Brevo (https://www.brevo.com, 300 correos al día gratis).

Se usa en vez de SMTP porque el plan gratis de PythonAnywhere solo permite salir a
internet por HTTPS (y api.brevo.com está en su lista de sitios permitidos). También
funciona en el plan de pago.

En el .env:
    EMAIL_BACKEND=apps.core.correo.BrevoBackend
    BREVO_API_KEY=tu-clave-api-de-brevo
"""
import json
import logging
from email.utils import parseaddr
from urllib.error import HTTPError
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.exceptions import ImproperlyConfigured
from django.core.mail.backends.base import BaseEmailBackend

URL_ENVIAR = "https://api.brevo.com/v3/smtp/email"
log = logging.getLogger(__name__)


def _persona(direccion):
    nombre, correo = parseaddr(direccion)
    return {"email": correo, "name": nombre} if nombre else {"email": correo}


class BrevoBackend(BaseEmailBackend):
    def __init__(self, fail_silently=False, **kwargs):
        super().__init__(fail_silently=fail_silently, **kwargs)
        self.clave = getattr(settings, "BREVO_API_KEY", "")
        if not self.clave:
            raise ImproperlyConfigured("Falta BREVO_API_KEY en el .env para enviar correos con Brevo.")

    def send_messages(self, mensajes):
        enviados = 0
        for mensaje in mensajes or []:
            try:
                self._enviar(mensaje)
                enviados += 1
            except Exception:
                log.exception("No se pudo enviar el correo con Brevo")
                if not self.fail_silently:
                    raise
        return enviados

    def _enviar(self, mensaje):
        datos = {
            "sender": _persona(mensaje.from_email or settings.DEFAULT_FROM_EMAIL),
            "to": [_persona(d) for d in mensaje.to],
            "subject": mensaje.subject,
            "textContent": mensaje.body or " ",
        }
        if mensaje.cc:
            datos["cc"] = [_persona(d) for d in mensaje.cc]
        if mensaje.bcc:
            datos["bcc"] = [_persona(d) for d in mensaje.bcc]
        if mensaje.reply_to:
            datos["replyTo"] = _persona(mensaje.reply_to[0])
        for contenido, tipo in getattr(mensaje, "alternatives", []) or []:
            if tipo == "text/html":
                datos["htmlContent"] = contenido

        peticion = Request(
            URL_ENVIAR,
            data=json.dumps(datos).encode(),
            headers={"api-key": self.clave, "Content-Type": "application/json", "Accept": "application/json"},
        )
        try:
            with urlopen(peticion, timeout=10) as respuesta:
                respuesta.read()
        except HTTPError as error:
            detalle = error.read().decode(errors="replace")[:300]
            raise RuntimeError(f"Brevo respondió {error.code}: {detalle}") from error
