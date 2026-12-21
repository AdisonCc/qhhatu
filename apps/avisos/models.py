import uuid
from datetime import timedelta
from urllib.parse import quote

from django.conf import settings
from django.core.validators import MinValueValidator, RegexValidator
from django.db import models
from django.urls import reverse
from django.utils import timezone
from django.utils.text import slugify

from . import categorias

DIAS_VIGENCIA = 30  # RN: un aviso se publica por 30 días y luego se puede renovar


def vence_por_defecto():
    return timezone.localdate() + timedelta(days=DIAS_VIGENCIA)


class AvisoQuerySet(models.QuerySet):
    def publicos(self):
        """Lo que cualquier visitante puede ver: activos y no vencidos."""
        return self.filter(estado=Aviso.Estado.ACTIVO, vence_el__gte=timezone.localdate())

    def de_categoria(self, categoria):
        return self.filter(categoria=categoria) if categoria else self


class Aviso(models.Model):
    class Estado(models.TextChoices):
        ACTIVO = "activo", "Publicado"
        PAUSADO = "pausado", "Pausado"
        RETIRADO = "retirado", "Eliminado"

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="avisos")
    categoria = models.CharField("categoría", max_length=20, choices=categorias.OPCIONES, db_index=True)
    tipo = models.CharField(max_length=20, choices=categorias.TODOS_LOS_TIPOS, blank=True)

    titulo = models.CharField("título", max_length=100)
    slug = models.SlugField(max_length=110, blank=True)
    descripcion = models.TextField("descripción", max_length=3000)
    precio = models.DecimalField(
        max_digits=10, decimal_places=2, null=True, blank=True, validators=[MinValueValidator(0)]
    )

    ciudad = models.ForeignKey(
        "core.Ciudad", on_delete=models.PROTECT, related_name="avisos", limit_choices_to={"activa": True}
    )
    referencia = models.CharField(
        "dirección o referencia", max_length=120, blank=True,
        help_text="Barrio, calle o un lugar conocido. No pongas tu dirección exacta si no quieres.",
    )
    fecha_evento = models.DateTimeField("fecha y hora del evento", null=True, blank=True)

    whatsapp = models.CharField(
        "WhatsApp de contacto", max_length=9,
        validators=[RegexValidator(r"^9\d{8}$", "Escribe un celular peruano de 9 dígitos que empiece con 9.")],
    )

    estado = models.CharField(max_length=10, choices=Estado.choices, default=Estado.ACTIVO, db_index=True)
    vence_el = models.DateField("vence el", default=vence_por_defecto)
    vistas = models.PositiveIntegerField(default=0)
    creado = models.DateTimeField("publicado", auto_now_add=True)
    actualizado = models.DateTimeField(auto_now=True)

    objects = AvisoQuerySet.as_manager()

    class Meta:
        ordering = ["-creado"]
        indexes = [models.Index(fields=["categoria", "estado", "vence_el"])]

    def __str__(self):
        return self.titulo

    def save(self, *args, **kwargs):
        self.slug = slugify(self.titulo)[:110] or "aviso"
        super().save(*args, **kwargs)

    def get_absolute_url(self):
        return reverse("avisos:detalle", args=[self.pk, self.slug or "aviso"])

    # --- Datos de la categoría --------------------------------------------
    @property
    def info_categoria(self):
        return categorias.CATEGORIAS[self.categoria]

    @property
    def texto_precio(self):
        return None if self.precio is not None else self.info_categoria["sin_precio"]

    # --- Estado -------------------------------------------------------------
    @property
    def esta_vencido(self):
        return self.vence_el < timezone.localdate()

    @property
    def es_publico(self):
        return self.estado == self.Estado.ACTIVO and not self.esta_vencido

    @property
    def dias_restantes(self):
        return (self.vence_el - timezone.localdate()).days

    def calcular_vencimiento(self):
        """30 días desde hoy. Un evento, además, deja de mostrarse después de su fecha."""
        vence = vence_por_defecto()
        if self.categoria == categorias.EVENTOS and self.fecha_evento:
            vence = min(vence, timezone.localdate(self.fecha_evento))
        return vence

    def renovar(self):
        self.vence_el = self.calcular_vencimiento()
        self.estado = self.Estado.ACTIVO

    # --- Contacto y mapa ------------------------------------------------------
    @property
    def whatsapp_url(self):
        mensaje = f"Hola, vi tu aviso «{self.titulo}» en QHHATU. ¿Sigue disponible?"
        return f"https://wa.me/51{self.whatsapp}?text={quote(mensaje)}"

    @property
    def mapa_url(self):
        lugar = ", ".join(p for p in [self.referencia, self.ciudad.nombre, self.ciudad.departamento, "Perú"] if p)
        return f"https://www.google.com/maps/search/?api=1&query={quote(lugar)}"

    @property
    def portada(self):
        fotos = list(self.fotos.all())  # usa prefetch_related si se hizo
        return fotos[0] if fotos else None


def ruta_foto(instancia, nombre):
    hoy = timezone.localdate()
    return f"avisos/{hoy:%Y/%m}/{uuid.uuid4().hex}.webp"


class FotoAviso(models.Model):
    aviso = models.ForeignKey(Aviso, on_delete=models.CASCADE, related_name="fotos")
    imagen = models.ImageField(upload_to=ruta_foto)
    orden = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["orden", "pk"]
        verbose_name = "foto"

    def __str__(self):
        return f"Foto de «{self.aviso}»"

    def delete(self, *args, **kwargs):
        # Borra también el archivo del disco.
        almacen, nombre = self.imagen.storage, self.imagen.name
        super().delete(*args, **kwargs)
        if nombre:
            almacen.delete(nombre)


class Favorito(models.Model):
    """RF: guardar avisos para verlos después."""

    usuario = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="favoritos")
    aviso = models.ForeignKey(Aviso, on_delete=models.CASCADE, related_name="favoritos")
    creado = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["-creado"]
        constraints = [models.UniqueConstraint(fields=["usuario", "aviso"], name="favorito_unico")]

    def __str__(self):
        return f"{self.usuario} ♥ {self.aviso}"
