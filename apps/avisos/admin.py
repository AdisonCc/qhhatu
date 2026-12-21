from django.contrib import admin

from .models import Aviso, FotoAviso, Reporte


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


@admin.register(Reporte)
class ReporteAdmin(admin.ModelAdmin):
    list_display = ("aviso", "motivo", "usuario", "estado", "creado", "revisado_por")
    list_filter = ("estado", "motivo")
    search_fields = ("aviso__titulo", "usuario__email", "detalle")
    raw_id_fields = ("aviso", "usuario", "revisado_por")
    readonly_fields = ("creado", "revisado_el")
