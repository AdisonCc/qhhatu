from django.apps import AppConfig


class CuentasConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.cuentas"
    verbose_name = "Cuentas de usuario"

    def ready(self):
        from django.db.models.signals import post_delete, pre_save

        from apps.core.archivos import al_borrar, al_reemplazar

        from .models import Usuario

        post_delete.connect(al_borrar("foto"), sender=Usuario, weak=False, dispatch_uid="borrar_foto_perfil")
        pre_save.connect(al_reemplazar("foto"), sender=Usuario, weak=False, dispatch_uid="reemplazar_foto_perfil")
