from django.contrib import messages
from django.contrib.auth import login
from django.contrib.auth import views as auth_views
from django.contrib.auth.decorators import login_required
from django.contrib.auth.forms import PasswordChangeForm, PasswordResetForm, SetPasswordForm
from django.shortcuts import redirect, render
from django.urls import reverse_lazy

from .forms import EstiloTailwindMixin, LoginForm, PerfilForm, RegistroForm


def registro(request):
    """RF02 / CU02: crear una cuenta. Al terminar, la sesión queda iniciada."""
    if request.user.is_authenticated:
        return redirect("core:inicio")

    form = RegistroForm(request.POST or None)
    if request.method == "POST" and form.is_valid():
        usuario = form.save()
        login(request, usuario, backend="django.contrib.auth.backends.ModelBackend")
        messages.success(request, f"¡Bienvenido(a) a QHHATU, {usuario.get_short_name()}!")
        return redirect("core:inicio")
    return render(request, "cuentas/registro.html", {"form": form})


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


# --- Contraseñas (formularios de Django con el estilo de QHHATU) -------------

class CambioClaveForm(EstiloTailwindMixin, PasswordChangeForm):
    pass


class RecuperarClaveForm(EstiloTailwindMixin, PasswordResetForm):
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


class RecuperarEnviadoView(auth_views.PasswordResetDoneView):
    template_name = "cuentas/clave_recuperar_enviado.html"


class NuevaClaveView(auth_views.PasswordResetConfirmView):
    template_name = "cuentas/clave_nueva.html"
    form_class = NuevaClaveForm
    success_url = reverse_lazy("cuentas:recuperar_listo")


class RecuperarListoView(auth_views.PasswordResetCompleteView):
    template_name = "cuentas/clave_recuperar_listo.html"
