from django import forms
from django.conf import settings
from django.core.files.uploadedfile import UploadedFile
from django.contrib.auth.forms import AuthenticationForm, UserCreationForm

from apps.avisos.fotos import optimizar
from apps.core.antibots import AntiBotsMixin

from .models import Usuario

CLASE_INPUT = (
    "block w-full rounded-xl border-0 bg-white px-3.5 py-2.5 text-[15px] text-tinta shadow-sm ring-1 ring-inset "
    "ring-stone-300 placeholder:text-stone-400 focus:ring-2 focus:ring-inset focus:ring-marca-500 focus:outline-none "
    "file:mr-3 file:rounded-lg file:border-0 file:bg-stone-100 file:px-3 file:py-1.5 file:text-sm file:font-semibold"
)
CLASE_CHECK = "mt-0.5 h-4 w-4 shrink-0 rounded border-stone-300 accent-marca-600"


class EstiloTailwindMixin:
    """Aplica el estilo de QHHATU a todos los campos del formulario."""

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        for campo in self.fields.values():
            clase = CLASE_CHECK if isinstance(campo.widget, forms.CheckboxInput) else CLASE_INPUT
            campo.widget.attrs.setdefault("class", clase)


def validar_imagen(imagen):
    if imagen and hasattr(imagen, "size") and imagen.size > settings.TAMANO_MAXIMO_IMAGEN:
        raise forms.ValidationError("La imagen no debe pesar más de 2 MB.")
    return imagen


class RegistroForm(AntiBotsMixin, EstiloTailwindMixin, UserCreationForm):
    """RF02: nombre completo, teléfono, ciudad, correo y contraseña."""

    acepta_terminos = forms.BooleanField(
        required=True,
        label="Soy mayor de 18 años y acepto los Términos y Condiciones y la Política de Privacidad",
        error_messages={"required": "Debes aceptar los términos para crear tu cuenta."},
    )

    class Meta:
        model = Usuario
        fields = ("nombre_completo", "telefono", "ciudad", "email")
        widgets = {
            "nombre_completo": forms.TextInput(attrs={"placeholder": "Ej. María Quispe Huamán", "autocomplete": "name"}),
            "telefono": forms.TextInput(attrs={"placeholder": "9XXXXXXXX", "inputmode": "numeric", "autocomplete": "tel"}),
            "email": forms.EmailInput(attrs={"placeholder": "tucorreo@ejemplo.com", "autocomplete": "email"}),
        }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["ciudad"].empty_label = "Elige tu ciudad"

    def clean_email(self):
        email = self.cleaned_data["email"].strip().lower()
        if Usuario.objects.filter(email__iexact=email).exists():
            raise forms.ValidationError("Ya existe una cuenta con este correo.")  # RN01
        return email


class LoginForm(EstiloTailwindMixin, AuthenticationForm):
    """RF03: inicio de sesión con correo y contraseña."""

    error_messages = {
        "invalid_login": "Correo o contraseña incorrectos.",
        "inactive": "Esta cuenta está desactivada.",
    }

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["username"].label = "Correo electrónico"
        self.fields["username"].widget.attrs.update({"placeholder": "tucorreo@ejemplo.com", "autocomplete": "email"})

    def clean_username(self):
        return self.cleaned_data["username"].strip().lower()


class PerfilForm(EstiloTailwindMixin, forms.ModelForm):
    """RF10: datos que el usuario puede editar. El correo no se cambia aquí."""

    class Meta:
        model = Usuario
        fields = ("nombre_completo", "telefono", "ciudad", "foto")
        widgets = {"foto": forms.ClearableFileInput(attrs={"accept": "image/jpeg,image/png,image/webp"})}

    def clean_foto(self):
        foto = self.cleaned_data.get("foto")
        if isinstance(foto, UploadedFile):  # una foto nueva (no la que ya estaba guardada)
            if foto.size > settings.TAMANO_MAXIMO_FOTO_AVISO:
                raise forms.ValidationError("La imagen no debe pesar más de 8 MB.")
            # Igual que en los avisos: se achica, se pasa a WebP y se le quita el GPS (la foto es pública).
            return optimizar(foto, lado=512)
        return foto


class EliminarCuentaForm(EstiloTailwindMixin, forms.Form):
    clave = forms.CharField(label="Escribe tu contraseña para confirmar", widget=forms.PasswordInput(attrs={"autocomplete": "current-password"}))

    def __init__(self, *args, usuario, **kwargs):
        self.usuario = usuario
        super().__init__(*args, **kwargs)

    def clean_clave(self):
        if not self.usuario.check_password(self.cleaned_data["clave"]):
            raise forms.ValidationError("La contraseña no es correcta.")
        return self.cleaned_data["clave"]
