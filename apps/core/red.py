"""
IP real del visitante.

Detrás de un servidor intermedio (PythonAnywhere, Nginx), REMOTE_ADDR es la IP de ese
servidor y no la del visitante. Si eso pasara, el bloqueo por intentos fallidos de
contraseña bloquearía a TODOS a la vez. Por eso la cabecera con la IP real se configura
en el .env con IP_CABECERA (en PythonAnywhere: HTTP_X_REAL_IP).
"""
from django.conf import settings


def ip_cliente(request):
    cabecera = getattr(settings, "IP_CABECERA", "")
    if cabecera:
        ip = request.META.get(cabecera, "").split(",")[0].strip()
        if ip:
            return ip
    return request.META.get("REMOTE_ADDR", "")
