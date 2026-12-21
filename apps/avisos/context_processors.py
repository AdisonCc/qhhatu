from django.utils.functional import SimpleLazyObject


def favoritos(request):
    """IDs de los avisos que el usuario guardó (solo se consulta si una página lo usa)."""

    def ids():
        if not request.user.is_authenticated:
            return frozenset()
        return frozenset(request.user.favoritos.values_list("aviso_id", flat=True))

    return {"favoritos_ids": SimpleLazyObject(ids)}


def moderacion(request):
    """Cantidad de reportes pendientes, solo para el equipo de moderación."""

    def pendientes():
        if not request.user.has_perm("avisos.moderar_avisos"):
            return 0
        from .models import Reporte
        return Reporte.objects.filter(estado=Reporte.Estado.PENDIENTE).count()

    return {"moderacion_pendientes": SimpleLazyObject(pendientes)}
