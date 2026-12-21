from django.db import migrations
from django.utils.text import slugify

# (ciudad, departamento, activa). Se empieza en Apurímac; el resto se activa al expandirse.
CIUDADES = [
    ("Abancay", "Apurímac", True),
    ("Andahuaylas", "Apurímac", True),
    ("Chachapoyas", "Amazonas", False),
    ("Huaraz", "Áncash", False),
    ("Chimbote", "Áncash", False),
    ("Arequipa", "Arequipa", False),
    ("Ayacucho", "Ayacucho", False),
    ("Cajamarca", "Cajamarca", False),
    ("Callao", "Callao", False),
    ("Cusco", "Cusco", False),
    ("Huancavelica", "Huancavelica", False),
    ("Huánuco", "Huánuco", False),
    ("Ica", "Ica", False),
    ("Huancayo", "Junín", False),
    ("Trujillo", "La Libertad", False),
    ("Chiclayo", "Lambayeque", False),
    ("Lima", "Lima", False),
    ("Iquitos", "Loreto", False),
    ("Puerto Maldonado", "Madre de Dios", False),
    ("Moquegua", "Moquegua", False),
    ("Cerro de Pasco", "Pasco", False),
    ("Piura", "Piura", False),
    ("Puno", "Puno", False),
    ("Juliaca", "Puno", False),
    ("Moyobamba", "San Martín", False),
    ("Tarapoto", "San Martín", False),
    ("Tacna", "Tacna", False),
    ("Tumbes", "Tumbes", False),
    ("Pucallpa", "Ucayali", False),
]


def crear(apps, schema_editor):
    Ciudad = apps.get_model("core", "Ciudad")
    for i, (nombre, depto, activa) in enumerate(CIUDADES):
        Ciudad.objects.get_or_create(
            nombre=nombre, departamento=depto,
            defaults={"slug": slugify(nombre), "activa": activa, "orden": i if activa else 100},
        )


def borrar(apps, schema_editor):
    apps.get_model("core", "Ciudad").objects.all().delete()


class Migration(migrations.Migration):
    dependencies = [("core", "0001_initial")]
    operations = [migrations.RunPython(crear, borrar)]
