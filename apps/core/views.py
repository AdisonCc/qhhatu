from django.shortcuts import render

from django.db.models import Count

from apps.avisos import categorias
from apps.avisos.models import Aviso

from .models import Ciudad

def inicio(request):
    """RF01: portada pública, sin exigir sesión."""
    publicos = Aviso.objects.publicos()
    conteo = dict(publicos.values_list("categoria").annotate(n=Count("pk")).order_by())
    lista = [{**c, "total": conteo.get(c["slug"], 0)} for c in categorias.lista()]
    return render(request, "core/inicio.html", {
        "categorias": lista,
        "recientes": publicos.select_related("ciudad").prefetch_related("fotos")[:8],
        "ciudades": Ciudad.objects.filter(activa=True),
        "ciudades_proximas": Ciudad.objects.filter(activa=False).count(),
    })


def terminos(request):
    return render(request, "core/terminos.html")


def privacidad(request):
    return render(request, "core/privacidad.html")


def creditos(request):
    return render(request, "core/creditos.html")
