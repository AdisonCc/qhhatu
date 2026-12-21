"""
Procesa las fotos de los avisos antes de guardarlas:
- corrige la orientación de las fotos tomadas con celular,
- las achica a 1600 px como máximo y las convierte a WebP (pesan mucho menos),
- elimina los metadatos EXIF (por ejemplo, la ubicación GPS de quien tomó la foto).
"""
import uuid
from io import BytesIO

from django.core.files.base import ContentFile
from PIL import Image, ImageOps

LADO_MAXIMO = 1600


def optimizar(archivo, lado=LADO_MAXIMO):
    archivo.seek(0)
    with Image.open(archivo) as imagen:
        imagen = ImageOps.exif_transpose(imagen)
        if imagen.mode not in ("RGB", "RGBA"):
            imagen = imagen.convert("RGBA" if "transparency" in imagen.info else "RGB")
        imagen.thumbnail((lado, lado), Image.Resampling.LANCZOS)
        salida = BytesIO()
        imagen.save(salida, format="WEBP", quality=82, method=4)  # sin exif = sin GPS
    return ContentFile(salida.getvalue(), name=f"{uuid.uuid4().hex}.webp")


LADO_FOTO_PERFIL = 512


def foto_perfil(archivo):
    """Foto de perfil: cuadrada de 512 px, en WebP y sin GPS.
    El editor del navegador ya la envía recortada; si llega sin recortar (sin JavaScript),
    se recorta al centro aquí."""
    archivo.seek(0)
    with Image.open(archivo) as imagen:
        imagen = ImageOps.exif_transpose(imagen).convert("RGB")
        imagen = ImageOps.fit(imagen, (LADO_FOTO_PERFIL, LADO_FOTO_PERFIL), Image.Resampling.LANCZOS)
        salida = BytesIO()
        imagen.save(salida, format="WEBP", quality=85, method=4)
    return ContentFile(salida.getvalue(), name=f"{uuid.uuid4().hex}.webp")
