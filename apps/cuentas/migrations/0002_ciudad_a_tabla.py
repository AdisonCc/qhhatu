"""Cambia la ciudad del usuario de texto a la tabla Ciudad (para crecer a todo el Perú)."""
import django.db.models.deletion
from django.db import migrations, models


def copiar_ciudades(apps, schema_editor):
    Usuario = apps.get_model("cuentas", "Usuario")
    Ciudad = apps.get_model("core", "Ciudad")
    por_defecto = Ciudad.objects.get(nombre="Abancay")
    for u in Usuario.objects.all():
        u.ciudad_ref = Ciudad.objects.filter(nombre=u.ciudad).first() or por_defecto
        u.save(update_fields=["ciudad_ref"])


class Migration(migrations.Migration):
    dependencies = [
        ("cuentas", "0001_initial"),
        ("core", "0002_ciudades_iniciales"),
    ]

    operations = [
        migrations.AddField(
            model_name="usuario", name="ciudad_ref",
            field=models.ForeignKey(null=True, on_delete=django.db.models.deletion.PROTECT, related_name="+", to="core.ciudad"),
        ),
        migrations.RunPython(copiar_ciudades, migrations.RunPython.noop),
        migrations.RemoveField(model_name="usuario", name="ciudad"),
        migrations.RenameField(model_name="usuario", old_name="ciudad_ref", new_name="ciudad"),
        migrations.AlterField(
            model_name="usuario", name="ciudad",
            field=models.ForeignKey(
                limit_choices_to={"activa": True}, on_delete=django.db.models.deletion.PROTECT,
                related_name="usuarios", to="core.ciudad", verbose_name="ciudad",
            ),
        ),
    ]
