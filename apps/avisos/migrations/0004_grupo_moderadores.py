"""Crea el grupo «Moderadores». Para dar acceso al panel, agrega a una persona a este grupo desde el admin."""
from django.contrib.auth.management import create_permissions
from django.db import migrations


def crear_grupo(apps, schema_editor):
    # Los permisos normalmente se crean al final de migrate; aquí los necesitamos antes.
    config = apps.get_app_config("avisos")
    config.models_module = True
    create_permissions(config, apps=apps, verbosity=0)
    config.models_module = None

    Group = apps.get_model("auth", "Group")
    Permission = apps.get_model("auth", "Permission")
    grupo, _ = Group.objects.get_or_create(name="Moderadores")
    grupo.permissions.add(Permission.objects.get(codename="moderar_avisos", content_type__app_label="avisos"))


def quitar_grupo(apps, schema_editor):
    apps.get_model("auth", "Group").objects.filter(name="Moderadores").delete()


class Migration(migrations.Migration):
    dependencies = [
        ("avisos", "0003_moderacion"),
        ("auth", "0012_alter_user_first_name_max_length"),
        ("contenttypes", "0002_remove_content_type_name"),
    ]
    operations = [migrations.RunPython(crear_grupo, quitar_grupo)]
