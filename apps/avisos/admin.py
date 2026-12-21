from django.contrib import admin

from .models import Aviso, FotoAviso


class FotoInline(admin.TabularInline):
    model = FotoAviso
    extra = 0


@admin.register(Aviso)
class AvisoAdmin(admin.ModelAdmin):
    list_display = ("titulo", "categoria", "ciudad", "usuario", "estado", "vence_el", "vistas", "creado")
    list_filter = ("categoria", "estado", "ciudad")
    search_fields = ("titulo", "descripcion", "usuario__email", "usuario__nombre_completo")
    readonly_fields = ("slug", "vistas", "creado", "actualizado")
    raw_id_fields = ("usuario",)
    date_hierarchy = "creado"
    inlines = [FotoInline]
