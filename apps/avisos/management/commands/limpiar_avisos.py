"""
Limpieza periódica para que el disco no se llene y para cumplir la Política de Privacidad.

    python manage.py limpiar_avisos              # limpia
    python manage.py limpiar_avisos --simular    # solo muestra lo que haría

En el servidor se programa para que corra solo una vez al día.
"""
from datetime import timedelta

from django.conf import settings
from django.core.management.base import BaseCommand
from django.db import transaction
from django.db.models import Q
from django.utils import timezone

from apps.avisos.models import Aviso, FotoAviso


class Command(BaseCommand):
    help = "Borra fotos de avisos eliminados o vencidos hace tiempo, y los avisos que sus autores eliminaron."

    def add_arguments(self, parser):
        parser.add_argument("--dias", type=int, default=settings.DIAS_CONSERVAR_AVISOS,
                            help="Días que se conservan antes de limpiar (por defecto %(default)s).")
        parser.add_argument("--simular", action="store_true", help="No borra nada, solo informa.")

    def handle(self, *args, dias, simular, **opciones):
        limite_fecha = timezone.now() - timedelta(days=dias)
        limite_dia = timezone.localdate() - timedelta(days=dias)

        # 1) Fotos de avisos eliminados (por su autor o por moderación) o vencidos hace más de N días.
        fotos = FotoAviso.objects.filter(
            Q(aviso__estado=Aviso.Estado.RETIRADO, aviso__actualizado__lt=limite_fecha)
            | Q(aviso__vence_el__lt=limite_dia)
        )
        # 2) Avisos que el propio autor eliminó, sin reportes. Los eliminados por moderación
        #    se conservan (sin fotos) como registro de lo que pasó.
        avisos = Aviso.objects.filter(
            estado=Aviso.Estado.RETIRADO, motivo_retiro="", actualizado__lt=limite_fecha, reportes__isnull=True,
        )

        n_fotos, n_avisos = fotos.count(), avisos.count()
        if not simular:
            with transaction.atomic():
                for foto in fotos.iterator():
                    foto.delete()  # el archivo se borra con la señal post_delete
                avisos.delete()

        prefijo = "[SIMULACIÓN] Se borrarían" if simular else "Se borraron"
        self.stdout.write(self.style.SUCCESS(f"{prefijo} {n_fotos} foto(s) y {n_avisos} aviso(s) de más de {dias} días."))
