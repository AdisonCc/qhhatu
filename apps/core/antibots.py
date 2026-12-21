"""
Protección anti-bots con Cloudflare Turnstile (https://www.cloudflare.com/products/turnstile/).
Es gratis, no muestra imágenes para elegir y casi nunca molesta a las personas.

Si TURNSTILE_SECRET_KEY está vacío (por ejemplo en tu PC), no se pide nada.
"""
import json
import logging
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django import forms
from django.conf import settings

from .red import ip_cliente

URL_VERIFICAR = "https://challenges.cloudflare.com/turnstile/v0/siteverify"
MENSAJE = "No pudimos comprobar que eres una persona. Espera unos segundos y vuelve a intentarlo."
log = logging.getLogger(__name__)


def turnstile_valido(request):
    if not settings.TURNSTILE_SECRET_KEY:
        return True
    token = request.POST.get("cf-turnstile-response", "")
    if not token:
        return False
    datos = urlencode({
        "secret": settings.TURNSTILE_SECRET_KEY,
        "response": token,
        "remoteip": ip_cliente(request),
    }).encode()
    try:
        with urlopen(Request(URL_VERIFICAR, data=datos), timeout=5) as r:
            return bool(json.load(r).get("success"))
    except Exception:  # sin conexión con Cloudflare: por seguridad no se deja pasar
        log.exception("No se pudo verificar Turnstile")
        return False


class AntiBotsMixin:
    """Agrega la verificación anti-bots a un formulario. La vista debe pasar request=request."""

    def __init__(self, *args, request=None, **kwargs):
        self._request = request
        super().__init__(*args, **kwargs)

    def clean(self):
        datos = super().clean()
        if self._request is not None and not turnstile_valido(self._request):
            raise forms.ValidationError(MENSAJE, code="captcha")
        return datos
