from decimal import Decimal

from django import template

register = template.Library()


@register.filter
def soles(valor):
    """1200 -> "S/ 1,200"  ·  35.5 -> "S/ 35.50" (formato usado en el Perú)."""
    if valor in (None, ""):
        return ""
    valor = Decimal(valor)
    if valor == valor.to_integral_value():
        return f"S/ {int(valor):,}"
    return f"S/ {valor:,.2f}"


@register.filter
def hace(fecha):
    """"hace 3 días" (solo la unidad más grande)."""
    from django.utils import timezone
    from django.utils.timesince import timesince
    if not fecha:
        return ""
    if (timezone.now() - fecha).total_seconds() < 60:
        return "hace un momento"
    return f"hace {timesince(fecha, depth=1)}"


@register.filter
def en(valor, coleccion):
    """{{ aviso.pk|en:favoritos_ids }} -> True si está en la colección."""
    try:
        return valor in coleccion
    except TypeError:
        return False


@register.filter
def fecha_evento(fecha, corta=False):
    """Fecha de un evento en hora de Lima. Agrega el año solo si no es el actual
    ("vie 15 ene 2027, 6:30 p.m."), para que no haya confusión en diciembre."""
    if not fecha:
        return ""
    from django.utils import timezone
    from django.utils.dateformat import format as formatear
    fecha = timezone.localtime(fecha)
    otro_anio = fecha.year != timezone.localdate().year
    if corta:
        patron = "D j M Y, g:i a" if otro_anio else "D j M, g:i a"
    else:
        patron = r"l j \d\e F \d\e Y, g:i a" if otro_anio else r"l j \d\e F, g:i a"
    return formatear(fecha, patron)
