from django.shortcuts import render

CATEGORIAS = [
    {"nombre": "Empleos y prácticas", "icono": "💼", "texto": "Ofertas de trabajo y prácticas preprofesionales.", "color": "teal"},
    {"nombre": "Alojamientos", "icono": "🏠", "texto": "Cuartos, departamentos y casas en alquiler.", "color": "amber"},
    {"nombre": "Marketplace", "icono": "🛍️", "texto": "Compra y venta entre vecinos.", "color": "rose"},
    {"nombre": "Eventos", "icono": "🎉", "texto": "Ferias, conciertos, talleres y actividades locales.", "color": "sky"},
]


def inicio(request):
    """RF01: portada pública, sin exigir sesión."""
    return render(request, "core/inicio.html", {"categorias": CATEGORIAS})


def terminos(request):
    return render(request, "core/terminos.html")


def privacidad(request):
    return render(request, "core/privacidad.html")
