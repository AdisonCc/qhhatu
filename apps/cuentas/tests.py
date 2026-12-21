from django.core import mail
from django.test import TestCase
from django.urls import reverse

from apps.core.models import Ciudad

from .models import Usuario

DATOS_REGISTRO = {
    "nombre_completo": "María Quispe",
    "telefono": "987654321",
    "email": "Maria@Ejemplo.com",
    "password1": "ClaveSegura_2026",
    "password2": "ClaveSegura_2026",
    "acepta_terminos": "on",
}


def ciudad(nombre="Abancay"):
    return Ciudad.objects.get(nombre=nombre)


def datos_registro(**cambios):
    return {**DATOS_REGISTRO, "ciudad": ciudad().pk, **cambios}


def crear_usuario(email="ana@ejemplo.com", clave="ClaveSegura_2026"):
    return Usuario.objects.create_user(
        email=email, password=clave, nombre_completo="Ana Torres", telefono="912345678", ciudad=ciudad("Andahuaylas")
    )


class PaginasPublicasTests(TestCase):
    def test_portada_visible_sin_sesion(self):  # RF01
        r = self.client.get(reverse("core:inicio"))
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "QHHATU")

    def test_paginas_legales(self):
        for nombre in ("core:terminos", "core:privacidad", "core:creditos"):
            self.assertEqual(self.client.get(reverse(nombre)).status_code, 200)


class RegistroTests(TestCase):
    def test_registro_crea_cuenta_e_inicia_sesion(self):  # RF02, CU02
        r = self.client.post(reverse("cuentas:registro"), datos_registro())
        self.assertRedirects(r, reverse("core:inicio"))
        usuario = Usuario.objects.get()
        self.assertEqual(usuario.email, "maria@ejemplo.com")  # se guarda en minúsculas
        self.assertFalse(usuario.is_staff)
        self.assertEqual(int(self.client.session["_auth_user_id"]), usuario.pk)

    def test_correo_duplicado_no_crea_otra_cuenta(self):  # RN01
        crear_usuario(email="maria@ejemplo.com")
        r = self.client.post(reverse("cuentas:registro"), datos_registro())
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Ya existe una cuenta con este correo")
        self.assertEqual(Usuario.objects.count(), 1)

    def test_telefono_invalido(self):
        datos = datos_registro(telefono="12345")
        r = self.client.post(reverse("cuentas:registro"), datos)
        self.assertContains(r, "celular peruano")
        self.assertFalse(Usuario.objects.exists())

    def test_telefono_con_espacios_o_prefijo(self):
        for i, escrito in enumerate(["987 654 321", "+51 987-654-321"]):
            self.client.post(reverse("cuentas:registro"), datos_registro(email=f"m{i}@ejemplo.com", telefono=escrito))
            self.assertEqual(Usuario.objects.get(email=f"m{i}@ejemplo.com").telefono, "987654321")
            self.client.logout()

    def test_login_explica_por_que_se_pide(self):
        r = self.client.get(reverse("cuentas:login") + "?next=/avisos/publicar/")
        self.assertContains(r, "Para publicar un aviso necesitas una cuenta")

    def test_debe_aceptar_terminos(self):
        datos = {k: v for k, v in datos_registro().items() if k != "acepta_terminos"}
        r = self.client.post(reverse("cuentas:registro"), datos)
        self.assertContains(r, "Debes aceptar los términos")
        self.assertFalse(Usuario.objects.exists())


class SesionTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()

    def test_login_con_correo(self):  # RF03
        r = self.client.post(reverse("cuentas:login"), {"username": "ANA@ejemplo.com", "password": "ClaveSegura_2026"})
        self.assertRedirects(r, reverse("core:inicio"))

    def test_login_incorrecto_muestra_mensaje(self):  # CU03 flujo alternativo
        r = self.client.post(reverse("cuentas:login"), {"username": "ana@ejemplo.com", "password": "mala"})
        self.assertContains(r, "Correo o contraseña incorrectos")
        self.assertNotIn("_auth_user_id", self.client.session)

    def test_logout_por_post(self):  # RF04
        self.client.force_login(self.usuario)
        r = self.client.post(reverse("cuentas:logout"))
        self.assertRedirects(r, reverse("core:inicio"))
        self.assertNotIn("_auth_user_id", self.client.session)


class PerfilTests(TestCase):
    def setUp(self):
        self.usuario = crear_usuario()

    def test_perfil_exige_sesion(self):  # RNF02
        r = self.client.get(reverse("cuentas:perfil"))
        self.assertRedirects(r, f"{reverse('cuentas:login')}?next={reverse('cuentas:perfil')}")

    def test_editar_perfil(self):  # RF10
        self.client.force_login(self.usuario)
        r = self.client.post(reverse("cuentas:perfil"), {"nombre_completo": "Ana T. Rojas", "telefono": "998877665", "ciudad": ciudad().pk})
        self.assertRedirects(r, reverse("cuentas:perfil"))
        self.usuario.refresh_from_db()
        self.assertEqual(self.usuario.nombre_completo, "Ana T. Rojas")
        self.assertEqual(self.usuario.ciudad.nombre, "Abancay")


class RecuperarClaveTests(TestCase):
    def test_envia_correo_de_recuperacion(self):
        crear_usuario()
        r = self.client.post(reverse("cuentas:recuperar"), {"email": "ana@ejemplo.com"})
        self.assertRedirects(r, reverse("cuentas:recuperar_enviado"))
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("/cuentas/clave/nueva/", mail.outbox[0].body)


class CiudadesTests(TestCase):
    def test_solo_ciudades_activas_en_registro(self):
        Ciudad.objects.filter(nombre="Lima").update(activa=False)
        r = self.client.post(reverse("cuentas:registro"), datos_registro(ciudad=ciudad("Lima").pk))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Usuario.objects.exists())


class CrearAdministradorTests(TestCase):
    def test_createsuperuser_con_la_ciudad_como_numero(self):
        """En la consola, createsuperuser pide la ciudad por su número (1 = Abancay)."""
        from io import StringIO
        from django.core.management import call_command

        call_command(
            "createsuperuser", interactive=False, stdout=StringIO(),
            email="Admin@QHHATU.test", nombre_completo="Admin", telefono="987654321", ciudad=str(ciudad().pk),
        )
        admin = Usuario.objects.get(email="admin@qhhatu.test")
        self.assertTrue(admin.is_superuser and admin.is_staff)
        self.assertEqual(admin.ciudad, ciudad())
