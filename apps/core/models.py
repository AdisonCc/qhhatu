from django.db import models


class Ciudad(models.Model):
    """
    Ciudades donde funciona QHHATU.
    Se empieza con Abancay y Andahuaylas (activa=True). Para crecer a todo el Perú
    basta con activar más ciudades desde el panel de administración, sin tocar código.
    """

    nombre = models.CharField(max_length=80)
    departamento = models.CharField(max_length=40)
    slug = models.SlugField(max_length=90, unique=True)
    activa = models.BooleanField(default=False, help_text="Si está activa, aparece en registros, avisos y filtros.")
    orden = models.PositiveSmallIntegerField(default=100)

    class Meta:
        verbose_name = "ciudad"
        verbose_name_plural = "ciudades"
        ordering = ("orden", "nombre")
        constraints = [models.UniqueConstraint(fields=("nombre", "departamento"), name="ciudad_unica_por_departamento")]

    def __str__(self):
        return self.nombre
