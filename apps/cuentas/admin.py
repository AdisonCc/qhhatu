from django.contrib import admin
from django.contrib.auth.admin import UserAdmin

from .models import Usuario


@admin.register(Usuario)
class UsuarioAdmin(UserAdmin):
    ordering = ("-date_joined",)
    list_display = ("email", "nombre_completo", "ciudad", "telefono", "is_staff", "is_active", "date_joined")
    list_filter = ("ciudad", "is_staff", "is_active")
    search_fields = ("email", "nombre_completo", "telefono")

    fieldsets = (
        (None, {"fields": ("email", "password")}),
        ("Datos personales", {"fields": ("nombre_completo", "telefono", "ciudad", "foto")}),
        ("Permisos", {"fields": ("is_active", "is_staff", "is_superuser", "groups", "user_permissions")}),
        ("Fechas", {"fields": ("last_login", "date_joined")}),
    )
    add_fieldsets = (
        (None, {
            "classes": ("wide",),
            "fields": ("email", "nombre_completo", "telefono", "ciudad", "password1", "password2"),
        }),
    )
