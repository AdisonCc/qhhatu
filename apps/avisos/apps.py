from django.apps import AppConfig


class AvisosConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.avisos"
    verbose_name = "Avisos"

    def ready(self):
        from django.db.models.signals import post_delete

        from apps.core.archivos import al_borrar

        from .models import FotoAviso

        post_delete.connect(al_borrar("imagen"), sender=FotoAviso, weak=False, dispatch_uid="borrar_foto_aviso")
