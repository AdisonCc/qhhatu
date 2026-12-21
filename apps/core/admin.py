from django.contrib import admin

from .models import Ciudad


@admin.register(Ciudad)
class CiudadAdmin(admin.ModelAdmin):
    list_display = ("nombre", "departamento", "activa", "orden")
    list_editable = ("activa", "orden")
    list_filter = ("activa", "departamento")
    search_fields = ("nombre", "departamento")
    prepopulated_fields = {"slug": ("nombre",)}
