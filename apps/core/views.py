from django.shortcuts import render

from .models import Ciudad

CATEGORIAS = [
    {
        "slug": "empleos", "nombre": "Empleos y prácticas", "icono": "briefcase",
        "texto": "Ofertas de trabajo, prácticas preprofesionales y trabajos por temporada.",
        "imagen": "img/categorias/empleos.webp",
    },
    {
        "slug": "alojamientos", "nombre": "Alojamientos", "icono": "home",
        "texto": "Cuartos, minidepartamentos y casas en alquiler cerca de ti.",
        "imagen": "img/categorias/alojamientos.webp",
    },
    {
        "slug": "marketplace", "nombre": "Marketplace", "icono": "bag",
        "texto": "Compra y vende entre vecinos: tecnología, ropa, muebles y más.",
        "imagen": "img/categorias/marketplace.webp",
    },
    {
        "slug": "eventos", "nombre": "Eventos", "icono": "calendar",
        "texto": "Ferias, conciertos, talleres y fiestas costumbristas.",
        "imagen": "img/categorias/eventos.webp",
    },
]


def inicio(request):
    """RF01: portada pública, sin exigir sesión."""
    return render(request, "core/inicio.html", {
        "categorias": CATEGORIAS,
        "ciudades": Ciudad.objects.filter(activa=True),
        "ciudades_proximas": Ciudad.objects.filter(activa=False).count(),
    })


def terminos(request):
    return render(request, "core/terminos.html")


def privacidad(request):
    return render(request, "core/privacidad.html")


def creditos(request):
    return render(request, "core/creditos.html")
