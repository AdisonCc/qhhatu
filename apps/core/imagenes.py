"""
Fotos de fondo del encabezado de los listados (cambian solas cada 5 segundos).

Para agregar o quitar una foto:
  1. Deja el archivo en static/img/fondos/ (JPG, PNG o WebP).
  2. Ejecuta: python manage.py preparar_imagenes   (la convierte a WebP liviano)
  3. Agrégala a la lista FONDOS de abajo con el nombre del lugar.
Si un archivo de la lista no existe, simplemente se salta.
"""
import random

from django.contrib.staticfiles import finders

FONDOS = [
    ("img/fondos/abancay.webp", "Vista de Abancay · Apurímac"),
    ("img/fondos/laguna-pacucha.webp", "Laguna de Pacucha · Andahuaylas"),
    ("img/fondos/plaza-andahuaylas.webp", "Plaza de Armas · Andahuaylas"),
    ("img/fondos/laguna-ampay.webp", "Laguna en el Santuario del Ampay · Abancay"),
    ("img/fondos/machu-picchu.webp", "Machu Picchu · Cusco"),
    ("img/fondos/costa-verde-lima.webp", "Costa Verde, Miraflores · Lima"),
]
FONDO_POR_DEFECTO = ("img/tutorial/marketplace.webp", "")


def fondos_al_azar():
    """Las fotos que existen, en orden al azar (así cada visita empieza con un lugar distinto)."""
    fondos = [(ruta, lugar) for ruta, lugar in FONDOS if finders.find(ruta)]
    random.shuffle(fondos)
    return fondos or [FONDO_POR_DEFECTO]


def video_tutorial():
    for ruta in ("video/tutorial.mp4", "video/tutorial.webm"):
        if finders.find(ruta):
            return ruta
    return None
