from django.utils.functional import SimpleLazyObject


def favoritos(request):
    """IDs de los avisos que el usuario guardó (solo se consulta si una página lo usa)."""

    def ids():
        if not request.user.is_authenticated:
            return frozenset()
        return frozenset(request.user.favoritos.values_list("aviso_id", flat=True))

    return {"favoritos_ids": SimpleLazyObject(ids)}
