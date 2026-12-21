from django.http import HttpResponse
from django.shortcuts import render
from django.urls import reverse

from django.db.models import Count

from apps.avisos import categorias
from apps.avisos.models import Aviso

from .imagenes import video_tutorial
from .models import Ciudad

TUTORIAL_PASOS = ["Busca", "Elige", "Escribe", "Publica"]
TUTORIAL_AVISOS = [
    ("Cuarto amoblado cerca a la plaza", "S/ 350", "hace 2 horas"),
    ("Minidepartamento con baño propio", "S/ 600", "hace 5 horas"),
    ("Cuarto para estudiante, zona UNAMBA", "S/ 280", "ayer"),
]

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
        "video": video_tutorial(),
        "tutorial_pasos": TUTORIAL_PASOS,
        "tutorial_avisos": TUTORIAL_AVISOS,
    })


def terminos(request):
    return render(request, "core/terminos.html")


def privacidad(request):
    return render(request, "core/privacidad.html")


def creditos(request):
    return render(request, "core/creditos.html")


def error_csrf(request, reason=""):
    """Página amable cuando un formulario expiró (token CSRF inválido)."""
    return render(request, "403_csrf.html", status=403)


def robots(request):
    lineas = [
        "User-agent: *",
        "Disallow: /cuentas/",
        "Disallow: /moderacion/",
        "Disallow: /avisos/publicar/",
        "Disallow: /avisos/mis-avisos/",
        "Disallow: /avisos/favoritos/",
        "",
        f"Sitemap: {request.build_absolute_uri(reverse('sitemap'))}",
    ]
    return HttpResponse("\n".join(lineas) + "\n", content_type="text/plain")
