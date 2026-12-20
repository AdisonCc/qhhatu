from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.core.validators import RegexValidator
from django.db import models


class Ciudad(models.TextChoices):
    ABANCAY = "Abancay", "Abancay"
    ANDAHUAYLAS = "Andahuaylas", "Andahuaylas"


validar_telefono = RegexValidator(
    regex=r"^9\d{8}$",
    message="Ingresa un celular peruano de 9 dígitos que empiece con 9.",
)


class UsuarioManager(BaseUserManager):
    """Crea usuarios usando el correo en lugar de un nombre de usuario."""

    use_in_migrations = True

    def _crear(self, email, password, **extra):
        if not email:
            raise ValueError("El correo electrónico es obligatorio.")
        email = self.normalize_email(email).lower()
        usuario = self.model(email=email, **extra)
        usuario.set_password(password)
        usuario.save(using=self._db)
        return usuario

    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._crear(email, password, **extra)

    def create_superuser(self, email, password=None, **extra):
        extra["is_staff"] = True
        extra["is_superuser"] = True
        return self._crear(email, password, **extra)


class Usuario(AbstractUser):
    """
    Cuenta de QHHATU (RF02, RF03, RF10).
    - Inicia sesión con correo y contraseña.
    - Cada correo pertenece a una sola cuenta (RN01).
    - Administrador = is_staff (RF11).
    """

    username = None
    first_name = None
    last_name = None

    email = models.EmailField("correo electrónico", unique=True)
    nombre_completo = models.CharField("nombre completo", max_length=120)
    telefono = models.CharField("teléfono", max_length=9, validators=[validar_telefono])
    ciudad = models.CharField("ciudad", max_length=20, choices=Ciudad.choices)
    foto = models.ImageField("foto de perfil", upload_to="perfiles/", blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["nombre_completo", "telefono", "ciudad"]

    objects = UsuarioManager()

    class Meta:
        verbose_name = "usuario"
        verbose_name_plural = "usuarios"

    def __str__(self):
        return f"{self.nombre_completo} <{self.email}>"

    def get_full_name(self):
        return self.nombre_completo

    def get_short_name(self):
        return self.nombre_completo.split(" ")[0] if self.nombre_completo else self.email
