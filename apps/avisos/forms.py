from django import forms
from django.conf import settings
from django.utils import timezone

from apps.core.antibots import AntiBotsMixin
from apps.cuentas.forms import CLASE_CHECK, CLASE_INPUT, CelularField, EstiloTailwindMixin

from . import categorias
from .models import Aviso, FotoAviso, Reporte


class VariosArchivosInput(forms.ClearableFileInput):
    allow_multiple_selected = True


class VariasImagenesField(forms.ImageField):
    """Permite elegir varias fotos a la vez (forma recomendada por Django)."""

    def __init__(self, *args, **kwargs):
        kwargs.setdefault("widget", VariosArchivosInput(attrs={"accept": "image/jpeg,image/png,image/webp"}))
        super().__init__(*args, **kwargs)

    def clean(self, data, initial=None):
        if not data:
            return []
        if not isinstance(data, (list, tuple)):
            data = [data]
        return [super(VariasImagenesField, self).clean(d, initial) for d in data]


class AvisoForm(AntiBotsMixin, EstiloTailwindMixin, forms.ModelForm):
    """RF de publicación: el mismo formulario sirve para las 4 categorías."""

    tipo = forms.ChoiceField()
    fotos = VariasImagenesField(required=False, label="Fotos")
    quitar_fotos = forms.ModelMultipleChoiceField(
        queryset=FotoAviso.objects.none(), required=False, widget=forms.CheckboxSelectMultiple,
        label="Quitar fotos",
    )

    class Meta:
        model = Aviso
        fields = ("titulo", "tipo", "descripcion", "precio", "fecha_evento", "ciudad", "referencia", "whatsapp")
        field_classes = {"whatsapp": CelularField}
        widgets = {
            "descripcion": forms.Textarea(attrs={"rows": 6}),
            "precio": forms.NumberInput(attrs={"min": "0", "step": "0.01", "inputmode": "decimal", "placeholder": "0.00"}),
            "fecha_evento": forms.DateTimeInput(attrs={"type": "datetime-local"}, format="%Y-%m-%dT%H:%M"),
            "whatsapp": forms.TextInput(attrs={"inputmode": "tel", "placeholder": "9XXXXXXXX", "autocomplete": "tel"}),
            "referencia": forms.TextInput(attrs={"placeholder": "Ej. Jr. Arequipa, a media cuadra de la plaza"}),
        }

    def __init__(self, *args, categoria, usuario, **kwargs):
        super().__init__(*args, **kwargs)
        self.categoria = categoria
        self.usuario = usuario
        info = categorias.CATEGORIAS[categoria]

        self.fields["tipo"].label = info["etiqueta_tipo"]
        self.fields["tipo"].choices = [("", "Elige una opción")] + info["tipos"]
        self.fields["tipo"].widget.attrs["class"] = CLASE_INPUT
        self.fields["titulo"].widget.attrs.update(placeholder=info["ejemplo_titulo"], maxlength=100)
        self.fields["descripcion"].widget.attrs["placeholder"] = (
            "Cuenta los detalles importantes: horarios, requisitos, qué incluye, estado, etc."
        )
        self.fields["precio"].label = info["etiqueta_precio"]
        self.fields["precio"].help_text = info["ayuda_precio"]
        self.fields["ciudad"].empty_label = "Elige la ciudad"
        self.fields["whatsapp"].help_text = "Se mostrará un botón para que te escriban por WhatsApp."
        self.fields["fotos"].help_text = (
            f"Hasta {settings.FOTOS_POR_AVISO} fotos JPG, PNG o WebP. "
            "Las achicamos para que carguen rápido y les quitamos la ubicación GPS."
        )

        actuales = self.instance.fotos.count() if self.instance.pk else 0
        self.fields["fotos"].widget.attrs["data_max"] = max(settings.FOTOS_POR_AVISO - actuales, 0)

        if categoria == categorias.EVENTOS:
            self.fields["fecha_evento"].required = True
            # El calendario no deja elegir fechas pasadas (el servidor igual lo revisa).
            self.fields["fecha_evento"].widget.attrs["min"] = timezone.localtime().strftime("%Y-%m-%dT%H:%M")
        else:
            del self.fields["fecha_evento"]

        if self.instance.pk:
            self.fields["quitar_fotos"].widget.attrs["class"] = CLASE_CHECK
            self.fields["quitar_fotos"].queryset = self.instance.fotos.all()
        else:
            del self.fields["quitar_fotos"]
            # Aviso nuevo: se proponen el teléfono y la ciudad del perfil (se pueden cambiar).
            # Ojo: el aviso vacío ya trae estas claves en blanco, por eso no basta con setdefault.
            if not self.initial.get("whatsapp"):
                self.initial["whatsapp"] = usuario.telefono
            if not self.initial.get("ciudad"):
                self.initial["ciudad"] = usuario.ciudad_id

    def clean_titulo(self):
        titulo = " ".join(self.cleaned_data["titulo"].split())
        if len(titulo) < 10:
            raise forms.ValidationError("El título debe tener al menos 10 caracteres.")
        return titulo

    def clean_descripcion(self):
        descripcion = self.cleaned_data["descripcion"].strip()
        if len(descripcion) < 20:
            raise forms.ValidationError("Describe tu aviso con al menos 20 caracteres.")
        return descripcion

    def clean_fecha_evento(self):
        fecha = self.cleaned_data.get("fecha_evento")
        cambio = "fecha_evento" in self.changed_data
        if fecha and (not self.instance.pk or cambio) and fecha < timezone.now():
            raise forms.ValidationError("La fecha del evento debe ser en el futuro.")
        return fecha

    def clean_fotos(self):
        fotos = self.cleaned_data["fotos"]
        for foto in fotos:
            if foto.size > settings.TAMANO_MAXIMO_FOTO_AVISO:
                raise forms.ValidationError(f"«{foto.name}» pesa más de 8 MB.")
        return fotos

    def clean(self):
        datos = super().clean()
        actuales = self.instance.fotos.count() if self.instance.pk else 0
        quitadas = len(datos.get("quitar_fotos") or [])
        total = actuales - quitadas + len(datos.get("fotos") or [])
        # Solo se revisa al agregar fotos: un aviso antiguo con más fotos se puede seguir editando.
        if datos.get("fotos") and total > settings.FOTOS_POR_AVISO:
            self.add_error("fotos", f"Puedes tener como máximo {settings.FOTOS_POR_AVISO} fotos por aviso.")

        if not self.instance.pk:
            activos = Aviso.objects.filter(usuario=self.usuario, estado=Aviso.Estado.ACTIVO).count()
            if activos >= settings.AVISOS_ACTIVOS_POR_USUARIO:
                raise forms.ValidationError(
                    f"Ya tienes {activos} avisos publicados, el máximo permitido. Pausa o elimina alguno para publicar otro."
                )
        return datos


class FiltrosForm(forms.Form):
    """Filtros del listado (llegan por la URL, así se pueden compartir)."""

    ORDENES = [
        ("recientes", "Más recientes"),
        ("precio_menor", "Precio: menor a mayor"),
        ("precio_mayor", "Precio: mayor a menor"),
        ("vistos", "Más vistos"),
    ]

    q = forms.CharField(required=False, max_length=80)
    ciudad = forms.CharField(required=False, max_length=60)
    tipo = forms.MultipleChoiceField(required=False, widget=forms.CheckboxSelectMultiple)
    precio_min = forms.DecimalField(required=False, min_value=0, max_digits=10, decimal_places=2)
    precio_max = forms.DecimalField(required=False, min_value=0, max_digits=10, decimal_places=2)
    con_fotos = forms.BooleanField(required=False)
    orden = forms.ChoiceField(required=False)

    def __init__(self, *args, categoria=None, **kwargs):
        super().__init__(*args, **kwargs)
        ordenes = list(self.ORDENES)
        if categoria == categorias.EVENTOS:
            ordenes.insert(0, ("proximos", "Próximos primero"))
        self.fields["orden"].choices = ordenes
        self.orden_por_defecto = ordenes[0][0]
        self.fields["tipo"].choices = categorias.CATEGORIAS[categoria]["tipos"] if categoria else []

    def clean(self):
        datos = super().clean()
        minimo, maximo = datos.get("precio_min"), datos.get("precio_max")
        if minimo is not None and maximo is not None and minimo > maximo:
            datos["precio_min"], datos["precio_max"] = maximo, minimo  # se corrige solo
        datos["q"] = " ".join((datos.get("q") or "").split())
        datos["orden"] = datos.get("orden") or self.orden_por_defecto
        return datos


class ReporteForm(AntiBotsMixin, forms.ModelForm):
    class Meta:
        model = Reporte
        fields = ("motivo", "detalle")
        widgets = {
            "motivo": forms.RadioSelect(attrs={"class": "h-4 w-4 accent-carmin-500"}),
            "detalle": forms.Textarea(attrs={
                "rows": 4, "maxlength": 500, "class": CLASE_INPUT,
                "placeholder": "Opcional: cuéntanos qué viste (por ejemplo, te pidieron un adelanto).",
            }),
        }
        labels = {"motivo": "¿Qué problema tiene este aviso?", "detalle": "Más detalles"}
        error_messages = {"motivo": {"required": "Elige el motivo del reporte."}}

    def __init__(self, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.fields["motivo"].choices = Reporte.Motivo.choices  # sin la opción vacía "---------"


class ModeracionForm(forms.Form):
    ACCIONES = [
        ("descartar", "Descartar reportes: el aviso está bien"),
        ("eliminar", "Eliminar el aviso"),
        ("bloquear", "Eliminar el aviso y bloquear la cuenta"),
    ]
    accion = forms.ChoiceField(choices=ACCIONES, widget=forms.RadioSelect(attrs={"class": "h-4 w-4 accent-tinta"}))
    motivo = forms.CharField(
        required=False, max_length=200, label="Motivo (se envía al autor)",
        widget=forms.TextInput(attrs={"class": CLASE_INPUT, "placeholder": "Ej. Pide pagos por adelantado, posible estafa."}),
    )

    def clean(self):
        datos = super().clean()
        if datos.get("accion") in ("eliminar", "bloquear") and not datos.get("motivo", "").strip():
            self.add_error("motivo", "Escribe el motivo: se le enviará al autor del aviso.")
        return datos
