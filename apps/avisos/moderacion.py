"""
Panel de moderación (RF de reportes y moderación).
Solo entra quien tiene el permiso «Puede revisar reportes y moderar avisos»:
los superusuarios y las personas del grupo «Moderadores».
"""
from django.conf import settings
from django.contrib import messages
from django.contrib.auth.decorators import login_required, permission_required
from django.core.mail import send_mail
from django.db import transaction
from django.db.models import Count, Max, Q
from django.shortcuts import get_object_or_404, redirect, render
from django.template.loader import render_to_string
from django.urls import path
from django.utils import timezone

from .forms import ModeracionForm
from .models import Aviso, Reporte


def solo_moderadores(vista):
    return login_required(permission_required("avisos.moderar_avisos", raise_exception=True)(vista))


@solo_moderadores
def panel(request):
    pendiente = Q(reportes__estado=Reporte.Estado.PENDIENTE)
    avisos = (
        Aviso.objects.filter(pendiente)
        .annotate(n_reportes=Count("reportes", filter=pendiente), ultimo=Max("reportes__creado"))
        .select_related("ciudad", "usuario").prefetch_related("fotos")
        .order_by("-n_reportes", "-ultimo")
    )
    # Inicio del día en hora de Lima. (No se usa __date: en Windows, MySQL no trae las tablas de zonas horarias.)
    inicio_del_dia = timezone.localtime().replace(hour=0, minute=0, second=0, microsecond=0)
    resumen = {
        "pendientes": Reporte.objects.filter(estado=Reporte.Estado.PENDIENTE).count(),
        "en_revision": Aviso.objects.filter(estado=Aviso.Estado.REVISION).count(),
        "resueltos_hoy": Reporte.objects.exclude(estado=Reporte.Estado.PENDIENTE)
        .filter(revisado_el__gte=inicio_del_dia).count(),
        "publicados": Aviso.objects.publicos().count(),
    }
    return render(request, "moderacion/panel.html", {"avisos": avisos, "resumen": resumen})


@solo_moderadores
def revisar(request, pk):
    aviso = get_object_or_404(Aviso.objects.select_related("ciudad", "usuario").prefetch_related("fotos"), pk=pk)
    autor = aviso.usuario
    form = ModeracionForm(request.POST or None)

    if request.method == "POST" and form.is_valid():
        accion, motivo = form.cleaned_data["accion"], form.cleaned_data["motivo"].strip()
        if accion == "bloquear" and (autor.is_staff or autor.is_superuser or autor == request.user):
            messages.error(request, "No se puede bloquear a una cuenta del equipo desde aquí.")
            return redirect("moderacion:revisar", aviso.pk)

        with transaction.atomic():
            pendientes = aviso.reportes.filter(estado=Reporte.Estado.PENDIENTE)
            if accion == "descartar":
                pendientes.update(estado=Reporte.Estado.DESCARTADO, revisado_por=request.user, revisado_el=timezone.now())
                if aviso.estado == Aviso.Estado.REVISION:
                    aviso.estado = Aviso.Estado.ACTIVO
                    aviso.save(update_fields=["estado", "actualizado"])
                messages.success(request, "Reportes descartados. El aviso sigue publicado.")
            else:
                pendientes.update(estado=Reporte.Estado.ATENDIDO, revisado_por=request.user, revisado_el=timezone.now())
                aviso.estado, aviso.motivo_retiro = Aviso.Estado.RETIRADO, motivo
                aviso.save(update_fields=["estado", "motivo_retiro", "actualizado"])
                if accion == "bloquear":
                    autor.is_active = False  # no puede iniciar sesión y sus avisos dejan de mostrarse
                    autor.save(update_fields=["is_active"])
                transaction.on_commit(lambda: _avisar_al_autor(aviso, motivo, bloqueado=accion == "bloquear"))
                messages.success(
                    request,
                    "Aviso eliminado y cuenta bloqueada." if accion == "bloquear" else "Aviso eliminado. Le avisamos al autor por correo.",
                )
        return redirect("moderacion:panel")

    return render(request, "moderacion/revisar.html", {
        "aviso": aviso,
        "autor": autor,
        "reportes": aviso.reportes.select_related("usuario"),
        "motivos": [
            {"nombre": Reporte.Motivo(m["motivo"]).label, "n": m["n"]}
            for m in aviso.reportes.filter(estado=Reporte.Estado.PENDIENTE)
            .values("motivo").annotate(n=Count("pk")).order_by("-n")
        ],
        "historial_autor": {
            "avisos": autor.avisos.count(),
            "eliminados": autor.avisos.exclude(motivo_retiro="").count(),
        },
        "form": form,
    })


def _avisar_al_autor(aviso, motivo, bloqueado):
    texto = render_to_string("moderacion/correo_retiro.txt", {
        "aviso": aviso, "motivo": motivo, "bloqueado": bloqueado, "usuario": aviso.usuario,
    })
    send_mail(
        "Tu aviso en QHHATU fue retirado", texto, settings.DEFAULT_FROM_EMAIL, [aviso.usuario.email],
        fail_silently=True,
    )


app_name = "moderacion"
urlpatterns = [
    path("", panel, name="panel"),
    path("aviso/<int:pk>/", revisar, name="revisar"),
]
