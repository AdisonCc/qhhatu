# Archivo WSGI para PythonAnywhere.
#
# NO se usa en tu PC. Copia este contenido en el archivo WSGI de PythonAnywhere
# (pestaña "Web" -> sección "Code" -> enlace "WSGI configuration file") y
# cambia TU_USUARIO por tu nombre de usuario de PythonAnywhere.
#
# Los secretos NO van aquí: Django los lee del archivo .env de la carpeta del proyecto.

import os
import sys

RUTA_PROYECTO = "/home/TU_USUARIO/QHAATU"

if RUTA_PROYECTO not in sys.path:
    sys.path.insert(0, RUTA_PROYECTO)

os.environ["DJANGO_SETTINGS_MODULE"] = "qhhatu.settings"

from django.core.wsgi import get_wsgi_application  # noqa: E402

application = get_wsgi_application()
