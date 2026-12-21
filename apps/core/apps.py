from django.apps import AppConfig


class CoreConfig(AppConfig):
    default_auto_field = "django.db.models.BigAutoField"
    name = "apps.core"
    verbose_name = "Portada y páginas generales"

    def ready(self):
        from . import checks  # noqa: F401  (registra la lista de lanzamiento)
