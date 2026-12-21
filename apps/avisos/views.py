from datetime import timedelta
from urllib.parse import quote, urlencode

from django.contrib import messages
from django.contrib.auth.decorators import login_required
from django.core.paginator import Paginator
from django.db import transaction
from django.db.models import Count, DecimalField, F, Q, Sum, Value
from django.db.models.functions import Coalesce
from django.http import Http404, JsonResponse
from django.shortcuts import get_object_or_404, redirect, render
from django.utils import timezone
from django.utils.http import url_has_allowed_host_and_scheme
from django.views.decorators.http import require_POST

from apps.core.imagenes import fondos_al_azar
from apps.core.models import Ciudad

from . import categorias
from .busqueda import normalizar
from .fotos import optimizar
from .forms import AvisoForm, FiltrosForm, ReporteForm
from .models import Aviso, Favorito, FotoAviso, Reporte

AVISOS_POR_PAGINA = 12


def listado(request, categoria=None):
    """RF de búsqueda: avisos públicos con filtros por palabra, ciudad, tipo, precio y orden."""
    if categoria and categoria not in categorias.CATEGORIAS:
        raise Http404("Categoría no encontrada")

    filtros = FiltrosForm(request.GET, categoria=categoria)
    filtros.is_valid()  # los valores inválidos simplemente se ignoran
    f = filtros.cleaned_data

    avisos = (
        Aviso.objects.publicos().de_categoria(categoria)
        .select_related("ciudad").prefetch_related("fotos")
    )

    ciudades = Ciudad.objects.filter(activa=True)
    ciudad = ciudades.filter(slug=f.get("ciudad") or "").first()
    if ciudad:
        avisos = avisos.filter(ciudad=ciudad)

    # Cada palabra debe aparecer en el título o en la descripción, sin importar
    # tildes ni mayúsculas: "telefono" encuentra "Teléfono" (ver busqueda.py).
    for palabra in normalizar(f["q"]).split()[:6]:
        avisos = avisos.filter(texto_busqueda__contains=palabra)

    if f.get("tipo"):
        avisos = avisos.filter(tipo__in=f["tipo"])
    # En eventos, sin precio significa "entrada libre" (S/ 0). En lo demás significa "a tratar".
    if categoria == categorias.EVENTOS:
        avisos = avisos.annotate(precio_orden=Coalesce("precio", Value(0, output_field=DecimalField())))
    else:
        avisos = avisos.annotate(precio_orden=F("precio"))
    if f.get("precio_min") is not None:
        avisos = avisos.filter(precio_orden__gte=f["precio_min"])
    if f.get("precio_max") is not None:
        avisos = avisos.filter(precio_orden__lte=f["precio_max"])
    if f.get("con_fotos"):
        avisos = avisos.filter(fotos__isnull=False).distinct()

    avisos = avisos.order_by(*ORDENES[f["orden"]])

    pagina = Paginator(avisos, AVISOS_POR_PAGINA).get_page(request.GET.get("pagina"))
    sin_pagina = request.GET.copy()
    sin_pagina.pop("pagina", None)
    hay_filtros = any(f.get(k) for k in ("tipo", "precio_min", "precio_max", "con_fotos")) or (
        f["orden"] != filtros.orden_por_defecto
    )

    return render(request, "avisos/listado.html", {
        "categoria": {"slug": categoria, **categorias.CATEGORIAS[categoria]} if categoria else None,
        "fondos": fondos_al_azar(),
        "categorias": categorias.lista(),
        "pagina": pagina,
        "ciudades": ciudades,
        "ciudad": ciudad,
        "q": f["q"],
        "filtros": filtros,
        "f": f,
        "hay_filtros": hay_filtros,
        "query": sin_pagina.urlencode(),
        # Al cambiar de categoría se conservan solo la palabra y la ciudad.
        "query_base": urlencode({k: v for k, v in (("q", f["q"]), ("ciudad", ciudad.slug if ciudad else "")) if v}),
    })


ORDENES = {
    "recientes": ["-creado"],
    "precio_menor": [F("precio_orden").asc(nulls_last=True), "-creado"],
    "precio_mayor": [F("precio_orden").desc(nulls_last=True), "-creado"],
    "vistos": ["-vistas", "-creado"],
    "proximos": [F("fecha_evento").asc(nulls_last=True)],
}


def detalle(request, pk, slug):
    aviso = get_object_or_404(
        Aviso.objects.select_related("ciudad", "usuario").prefetch_related("fotos"), pk=pk
    )
    es_dueno = request.user.is_authenticated and aviso.usuario_id == request.user.pk
    moderador = request.user.has_perm("avisos.moderar_avisos")
    puede_ver = aviso.es_publico or es_dueno or moderador
    eliminado = aviso.estado == Aviso.Estado.RETIRADO
    if not puede_ver or (eliminado and not moderador):
        raise Http404("Este aviso ya no está disponible")
    if slug != aviso.slug:
        return redirect(aviso, permanent=True)

    # Una vista por persona al día: recargar la página no infla el contador.
    # Se usa una cookie pequeña (no la sesión) para no crear un registro por cada visitante.
    vistos = [v for v in request.COOKIES.get("vistos", "").split(".") if v.isdigit()]
    contar = not es_dueno and str(aviso.pk) not in vistos
    if contar:
        Aviso.objects.filter(pk=aviso.pk).update(vistas=F("vistas") + 1)

    similares = (
        Aviso.objects.publicos().filter(categoria=aviso.categoria, ciudad=aviso.ciudad)
        .exclude(pk=aviso.pk).select_related("ciudad").prefetch_related("fotos")[:4]
    )
    enlace = request.build_absolute_uri(aviso.get_absolute_url())
    respuesta = render(request, "avisos/detalle.html", {
        "aviso": aviso, "es_dueno": es_dueno, "similares": similares,
        "enlace": enlace,
        "compartir_whatsapp": "https://wa.me/?text=" + quote(f"{aviso.titulo} · {aviso.ciudad.nombre}\n{enlace}"),
    })
    if contar:
        respuesta.set_cookie("vistos", ".".join((vistos + [str(aviso.pk)])[-60:]), max_age=86400,
                             httponly=True, samesite="Lax", secure=request.is_secure())
    return respuesta


@login_required
def publicar(request):
    categoria = request.GET.get("categoria")
    if categoria not in categorias.CATEGORIAS:
        return render(request, "avisos/elegir_categoria.html", {"categorias": categorias.lista()})
    return _formulario(request, Aviso(categoria=categoria, usuario=request.user))


@login_required
def editar(request, pk):
    aviso = get_object_or_404(Aviso, pk=pk, usuario=request.user, estado__in=["activo", "pausado"])
    return _formulario(request, aviso)


def _formulario(request, aviso):
    nuevo = aviso.pk is None
    form = AvisoForm(
        request.POST or None, request.FILES or None,
        instance=aviso, categoria=aviso.categoria, usuario=request.user,
        request=request if nuevo and request.method == "POST" else None,  # anti-bots solo al publicar
    )
    if request.method == "POST" and form.is_valid():
        with transaction.atomic():
            aviso = form.save(commit=False)
            if nuevo or "fecha_evento" in form.changed_data:
                aviso.vence_el = aviso.calcular_vencimiento()
            aviso.save()
            for foto in form.cleaned_data.get("quitar_fotos") or []:
                foto.delete()
            siguiente = aviso.fotos.count()
            for i, archivo in enumerate(form.cleaned_data["fotos"]):
                FotoAviso.objects.create(aviso=aviso, imagen=optimizar(archivo), orden=siguiente + i)
        messages.success(request, "¡Tu aviso ya está publicado!" if nuevo else "Guardamos los cambios de tu aviso.")
        return redirect(aviso)
    if request.method == "POST":
        aviso_fotos = " Vuelve a elegir tus fotos: el navegador no las conserva al recargar." if request.FILES else ""
        messages.error(request, ("Todavía no se publicó: revisa los campos marcados en rojo." if nuevo
                                 else "No se guardaron los cambios: revisa los campos marcados en rojo.") + aviso_fotos)

    return render(request, "avisos/formulario.html", {
        "form": form, "aviso": aviso, "nuevo": nuevo,
        "categoria": {"slug": aviso.categoria, **aviso.info_categoria},
    })


@login_required
def mis_avisos(request):
    avisos = (
        Aviso.objects.filter(usuario=request.user).exclude(estado=Aviso.Estado.RETIRADO)
        .select_related("ciudad", "usuario").prefetch_related("fotos")
    )
    resumen = avisos.aggregate(
        total=Count("pk"),
        publicados=Count("pk", filter=Q(estado="activo")),
        vistas=Sum("vistas"),
    )
    return render(request, "avisos/mis_avisos.html", {"avisos": avisos, "resumen": resumen})


ACCIONES = {
    "pausar": "Pausaste tu aviso. Ya no aparece en las búsquedas.",
    "reactivar": "Tu aviso vuelve a estar publicado.",
    "renovar": "Renovaste tu aviso por 30 días más.",
    "eliminar": "Eliminaste tu aviso.",
}


@login_required
@require_POST
def cambiar_estado(request, pk, accion):
    if accion not in ACCIONES:
        raise Http404
    aviso = get_object_or_404(Aviso, pk=pk, usuario=request.user, estado__in=["activo", "pausado"])

    if accion in ("reactivar", "renovar") and aviso.categoria == categorias.EVENTOS \
            and aviso.fecha_evento and aviso.fecha_evento.date() < timezone.localdate():
        messages.error(request, "La fecha de este evento ya pasó. Edítalo y pon la nueva fecha.")
        return redirect("avisos:mis_avisos")

    if accion == "pausar":
        aviso.estado = Aviso.Estado.PAUSADO
    elif accion == "reactivar":
        if aviso.esta_vencido:
            aviso.renovar()
        aviso.estado = Aviso.Estado.ACTIVO
    elif accion == "renovar":
        aviso.renovar()
    elif accion == "eliminar":
        # No se borra de la base de datos: queda como respaldo si hubo un reporte (moderación).
        aviso.estado = Aviso.Estado.RETIRADO
    aviso.save(update_fields=["estado", "vence_el", "actualizado"])

    messages.success(request, ACCIONES[accion])
    return redirect("avisos:mis_avisos")


# --- Favoritos ----------------------------------------------------------------

@login_required
@require_POST
def favorito(request, pk):
    """Guarda o quita un aviso de favoritos. Funciona con y sin JavaScript."""
    aviso = get_object_or_404(Aviso.objects.select_related("usuario"), pk=pk)
    borrados, _ = Favorito.objects.filter(usuario=request.user, aviso=aviso).delete()
    creado = not borrados
    if creado:
        if not aviso.es_publico:  # quitar siempre se puede; guardar, solo avisos publicados
            raise Http404("Este aviso ya no está disponible")
        Favorito.objects.get_or_create(usuario=request.user, aviso=aviso)

    if request.headers.get("x-requested-with") == "fetch":
        return JsonResponse({"guardado": creado})

    messages.success(request, "Guardado en tus favoritos." if creado else "Quitado de tus favoritos.")
    destino = request.POST.get("next", "")
    if url_has_allowed_host_and_scheme(destino, {request.get_host()}, request.is_secure()):
        return redirect(destino)
    return redirect(aviso)


@login_required
def mis_favoritos(request):
    favoritos = (
        Favorito.objects.filter(usuario=request.user)
        .select_related("aviso__ciudad", "aviso__usuario").prefetch_related("aviso__fotos")
    )
    disponibles = [f.aviso for f in favoritos if f.aviso.es_publico]
    no_disponibles = len(favoritos) - len(disponibles)
    return render(request, "avisos/mis_favoritos.html", {
        "avisos": disponibles, "no_disponibles": no_disponibles,
    })


@login_required
@require_POST
def limpiar_favoritos(request):
    """Quita de favoritos los avisos que ya no están disponibles (vencidos, pausados o eliminados)."""
    publicos = Aviso.objects.publicos().values("pk")
    borrados, _ = Favorito.objects.filter(usuario=request.user).exclude(aviso__in=publicos).delete()
    messages.success(request, f"Quitamos {borrados} aviso{'s' if borrados != 1 else ''} no disponible{'s' if borrados != 1 else ''}.")
    return redirect("avisos:mis_favoritos")


# --- Reportes -----------------------------------------------------------------

REPORTES_POR_DIA = 10  # evita que una cuenta use los reportes para molestar


@login_required
def reportar(request, pk):
    aviso = get_object_or_404(Aviso.objects.publicos().select_related("ciudad"), pk=pk)
    if aviso.usuario_id == request.user.pk:
        messages.info(request, "No puedes reportar tu propio aviso.")
        return redirect(aviso)
    if Reporte.objects.filter(aviso=aviso, usuario=request.user).exists():
        messages.info(request, "Ya reportaste este aviso. Nuestro equipo lo está revisando.")
        return redirect(aviso)

    form = ReporteForm(request.POST or None, request=request if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        hace_un_dia = timezone.now() - timedelta(days=1)
        if Reporte.objects.filter(usuario=request.user, creado__gte=hace_un_dia).count() >= REPORTES_POR_DIA:
            messages.error(request, "Hiciste muchos reportes hoy. Inténtalo de nuevo mañana.")
            return redirect(aviso)

        with transaction.atomic():
            reporte = form.save(commit=False)
            reporte.aviso, reporte.usuario = aviso, request.user
            reporte.save()
            pendientes = aviso.reportes.filter(estado=Reporte.Estado.PENDIENTE).count()
            if pendientes >= Reporte.REPORTES_PARA_OCULTAR:
                Aviso.objects.filter(pk=aviso.pk, estado=Aviso.Estado.ACTIVO).update(estado=Aviso.Estado.REVISION)

        messages.success(request, "Gracias por avisarnos. Nuestro equipo revisará este aviso.")
        return redirect("avisos:categoria", aviso.categoria)

    return render(request, "avisos/reportar.html", {"aviso": aviso, "form": form})
