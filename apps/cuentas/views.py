from django.contrib import messages
from django.contrib.auth import login, logout
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm, PasswordResetForm, SetPasswordForm
from django.http import JsonResponse
from django.shortcuts import redirect, render
from django.views.decorators.http import require_POST
from django.urls import reverse_lazy
from django.utils.http import url_has_allowed_host_and_scheme

from apps.core.antibots import AntiBotsMixin

from .forms import EliminarCuentaForm, EstiloTailwindMixin, FotoPerfilForm, LoginForm, PerfilForm, RegistroForm


def registro(request):
    """RF02 / CU02: crear una cuenta. Al terminar, la sesión queda iniciada."""
    if request.user.is_authenticated:
        return redirect("core:inicio")

    siguiente = request.POST.get("next") or request.GET.get("next", "")
    if not url_has_allowed_host_and_scheme(siguiente, {request.get_host()}, request.is_secure()):
        siguiente = ""

    form = RegistroForm(request.POST or None, request=request if request.method == "POST" else None)
    if request.method == "POST" and form.is_valid():
        usuario = form.save()
        login(request, usuario, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(request, f"¡Bienvenido(a) a QHHATU, {usuario.get_short_name()}!")
        return redirect(siguiente or "core:inicio")
    return render(request, "cuentas/registro.html", {"form": form, "next": siguiente})


class IniciarSesionView(auth_views.LoginView):
    """RF03 / CU03."""

    template_name = "cuentas/login.html"
    authentication_form = LoginForm
    redirect_authenticated_user = True


class CerrarSesionView(auth_views.LogoutView):
    """RF04 / CU09. Solo por POST (protección contra cierres de sesión forzados)."""

    def post(self, request, *args, **kwargs):
        messages.info(request, "Cerraste sesión. Puedes seguir viendo los avisos.")
        return super().post(request, *args, **kwargs)


@login_required
def perfil(request):
    """RF10 / CU14: ver y editar el perfil propio."""
    form = PerfilForm(request.POST or None, request.FILES or None, instance=request.user)
    if request.method == "POST":
        if form.is_valid():
            form.save()
            messages.success(request, "Tu perfil se actualizó correctamente.")
            return redirect("cuentas:perfil")
        messages.error(request, "No se guardaron los cambios. Revisa los campos marcados.")  # RNF07
    return render(request, "cuentas/perfil.html", {"form": form})


def _es_fetch(request):
    return request.headers.get("X-Requested-With") == "fetch"


@login_required
@require_POST
def cambiar_foto(request):
    """Guarda la foto que la persona encuadró en el editor (o la recorta al centro si no hay JavaScript)."""
    form = FotoPerfilForm(request.POST, request.FILES)
    if not form.is_valid():
        error = form.errors["foto"][0]
        if _es_fetch(request):
            return JsonResponse({"error": error}, status=400)
        messages.error(request, error)
        return redirect("cuentas:perfil")
    usuario = request.user
    usuario.foto = form.cleaned_data["foto"]
    usuario.save(update_fields=["foto"])  # la foto anterior se borra sola (apps/core/archivos.py)
    messages.success(request, "Tu foto de perfil se actualizó.")
    if _es_fetch(request):
        return JsonResponse({"url": usuario.foto.url})
    return redirect("cuentas:perfil")


@login_required
@require_POST
def quitar_foto(request):
    usuario = request.user
    if usuario.foto:
        usuario.foto = ""
        usuario.save(update_fields=["foto"])  # el archivo se borra solo
        messages.success(request, "Eliminaste tu foto de perfil.")
    return redirect("cuentas:perfil")


# --- Contraseñas (formularios de Django con el estilo de QHHATU) -------------

class CambioClaveForm(EstiloTailwindMixin, PasswordChangeForm):
    pass


class RecuperarClaveForm(AntiBotsMixin, EstiloTailwindMixin, PasswordResetForm):
    pass


class NuevaClaveForm(EstiloTailwindMixin, SetPasswordForm):
    pass


class CambiarClaveView(auth_views.PasswordChangeView):
    template_name = "cuentas/clave_cambiar.html"
    form_class = CambioClaveForm
    success_url = reverse_lazy("cuentas:perfil")

    def form_valid(self, form):
        messages.success(self.request, "Tu contraseña se cambió correctamente.")
        return super().form_valid(form)


class RecuperarClaveView(auth_views.PasswordResetView):
    template_name = "cuentas/clave_recuperar.html"
    email_template_name = "cuentas/correo_recuperar.txt"
    subject_template_name = "cuentas/correo_recuperar_asunto.txt"
    form_class = RecuperarClaveForm
    success_url = reverse_lazy("cuentas:recuperar_enviado")

    def get_form_kwargs(self):
        return {**super().get_form_kwargs(), "request": self.request if self.request.method == "POST" else None}


class RecuperarEnviadoView(auth_views.PasswordResetDoneView):
    template_name = "cuentas/clave_recuperar_enviado.html"


class NuevaClaveView(auth_views.PasswordResetConfirmView):
    template_name = "cuentas/clave_nueva.html"
    form_class = NuevaClaveForm
    success_url = reverse_lazy("cuentas:recuperar_listo")


class RecuperarListoView(auth_views.PasswordResetCompleteView):
    template_name = "cuentas/clave_recuperar_listo.html"


@login_required
def eliminar_cuenta(request):
    """Derecho de cancelación (Ley 29733): borra la cuenta, sus avisos y sus fotos."""
    if request.user.is_superuser:
        messages.error(request, "Una cuenta de superusuario no se puede eliminar desde aquí.")
        return redirect("cuentas:perfil")

    form = EliminarCuentaForm(request.POST or None, usuario=request.user)
    if request.method == "POST" and form.is_valid():
        usuario = request.user
        logout(request)
        usuario.delete()  # en cascada: avisos, fotos y favoritos (los archivos se borran solos)
        messages.success(request, "Eliminamos tu cuenta y todos tus datos. ¡Gracias por haber usado QHHATU!")
        return redirect("core:inicio")
    return render(request, "cuentas/eliminar_cuenta.html", {"form": form})
