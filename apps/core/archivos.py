"""
Borra del disco los archivos de fotos cuando ya no se usan.

Django borra las filas de la base de datos, pero NO los archivos. Estas señales cubren
todos los casos: borrar desde la web, desde el panel de administración o en cascada
(por ejemplo, al eliminar un usuario se borran sus avisos y las fotos de esos avisos).
"""
from django.db import transaction


def borrar_archivo(almacen, nombre):
    """Borra el archivo cuando la transacción se confirma (si algo falla, no se pierde nada)."""
    if nombre:
        transaction.on_commit(lambda: almacen.delete(nombre))


def al_borrar(campo):
    def receptor(sender, instance, **kwargs):
        archivo = getattr(instance, campo)
        borrar_archivo(archivo.storage, archivo.name)
    return receptor


def al_reemplazar(campo):
    """Si se sube una foto nueva (o se quita), borra la anterior."""
    def receptor(sender, instance, **kwargs):
        if not instance.pk:
            return
        anterior = sender.objects.filter(pk=instance.pk).values_list(campo, flat=True).first()
        if anterior and anterior != getattr(instance, campo).name:
            borrar_archivo(sender._meta.get_field(campo).storage, anterior)
    return receptor
