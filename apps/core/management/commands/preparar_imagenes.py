"""
Convierte las fotos que el equipo deja en static/img/fondos y static/img/categorias a WebP liviano
(máx. 1600 px, sin datos GPS). Borra el JPG/PNG original para que no se publique dos veces.

    python manage.py preparar_imagenes
"""
from pathlib import Path

from django.conf import settings
from django.core.management.base import BaseCommand
from PIL import Image, ImageOps

CARPETAS = ("img/fondos", "img/categorias")


class Command(BaseCommand):
    help = "Convierte a WebP las fotos de static/img/fondos y static/img/categorias."

    def handle(self, *args, **opciones):
        base = Path(settings.BASE_DIR) / "static"
        convertidas = 0
        for carpeta in CARPETAS:
            for original in sorted((base / carpeta).iterdir()):
                if original.suffix.lower() not in (".jpg", ".jpeg", ".png"):
                    continue
                destino = original.with_name(original.stem.lower() + ".webp")
                with Image.open(original) as imagen:
                    imagen = ImageOps.exif_transpose(imagen).convert("RGB")
                    imagen.thumbnail((1600, 1600), Image.Resampling.LANCZOS)
                    imagen.save(destino, "WEBP", quality=80, method=6)
                original.unlink()
                convertidas += 1
                self.stdout.write(f"  {carpeta}/{original.name} -> {destino.name} ({destino.stat().st_size // 1024} KB)")
        if convertidas:
            self.stdout.write(self.style.SUCCESS(f"Listo: {convertidas} foto(s) convertidas."))
        else:
            self.stdout.write("No hay fotos JPG o PNG nuevas en static/img/fondos ni static/img/categorias.")
