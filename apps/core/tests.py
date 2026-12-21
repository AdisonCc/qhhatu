from pathlib import Path
from unittest import mock

from django.conf import settings
from django.test import TestCase, override_settings
from django.urls import reverse

from apps.avisos.models import Aviso, FotoAviso
from apps.core.models import Ciudad
from apps.cuentas.models import Usuario


class LanzamientoTests(TestCase):
    def setUp(self):
        self.abancay = Ciudad.objects.get(slug="abancay")
        self.ana = Usuario.objects.create_user(
            email="ana@ejemplo.com", password="ClaveSegura123", nombre_completo="Ana Quispe",
            telefono="987654321", ciudad=self.abancay,
        )

    def test_css_compilado_existe_y_se_usa(self):
        self.assertTrue((Path(settings.BASE_DIR) / "static/css/qhhatu.css").exists())
        r = self.client.get(reverse("core:inicio"))
        self.assertContains(r, "css/qhhatu.css")
        self.assertNotContains(r, "cdn.jsdelivr.net")

    def test_pagina_404_propia(self):
        r = self.client.get("/esta-pagina-no-existe/")
        self.assertEqual(r.status_code, 404)
        self.assertContains(r, "No encontramos esta página", status_code=404)

    def test_robots_y_sitemap(self):
        aviso = Aviso.objects.create(
            usuario=self.ana, categoria="eventos", tipo="feria", titulo="Feria de prueba en la plaza",
            descripcion="x" * 30, ciudad=self.abancay, whatsapp="987654321",
        )
        robots = self.client.get("/robots.txt")
        self.assertContains(robots, "Sitemap: http://testserver/sitemap.xml")
        self.assertContains(robots, "Disallow: /cuentas/")
        mapa = self.client.get("/sitemap.xml")
        self.assertContains(mapa, aviso.get_absolute_url())
        self.assertContains(mapa, "/avisos/empleos/")

    def test_paginas_legales_completas(self):
        self.assertContains(self.client.get(reverse("core:privacidad")), "29733")
        self.assertContains(self.client.get(reverse("core:terminos")), "mayor de 18")

    # --- Seguridad ----------------------------------------------------------------
    def test_bloqueo_tras_5_intentos_fallidos(self):
        url = reverse("cuentas:login")
        for _ in range(5):
            self.client.post(url, {"username": "ana@ejemplo.com", "password": "incorrecta"})
        r = self.client.post(url, {"username": "ana@ejemplo.com", "password": "ClaveSegura123"})
        self.assertEqual(r.status_code, 429)
        self.assertContains(r, "Demasiados intentos", status_code=429)

    @override_settings(TURNSTILE_SECRET_KEY="secreto", TURNSTILE_SITE_KEY="sitio")
    def test_antibots_en_registro(self):
        datos = {
            "nombre_completo": "Beto Huamán", "telefono": "912345678", "ciudad": self.abancay.pk,
            "email": "beto@ejemplo.com", "password1": "OtraClave_2026", "password2": "OtraClave_2026",
            "acepta_terminos": "on",
        }
        url = reverse("cuentas:registro")
        self.assertContains(self.client.get(url), 'data-sitekey="sitio"')
        r = self.client.post(url, datos)  # sin token
        self.assertContains(r, "comprobar que eres una persona")
        self.assertFalse(Usuario.objects.filter(email="beto@ejemplo.com").exists())

        with mock.patch("apps.core.antibots.urlopen") as falso:
            falso.return_value.__enter__.return_value.read.return_value = b'{"success": true}'
            self.client.post(url, {**datos, "cf-turnstile-response": "token"})
        self.assertTrue(Usuario.objects.filter(email="beto@ejemplo.com").exists())

    def test_registro_vuelve_a_la_pagina_anterior(self):
        datos = {
            "nombre_completo": "Beto Huamán", "telefono": "912345678", "ciudad": self.abancay.pk,
            "email": "beto@ejemplo.com", "password1": "OtraClave_2026", "password2": "OtraClave_2026",
            "acepta_terminos": "on", "next": "/avisos/publicar/",
        }
        self.assertRedirects(self.client.post(reverse("cuentas:registro"), datos), "/avisos/publicar/")
        datos.update(email="caro@ejemplo.com", next="https://sitio-malo.com/")
        self.assertRedirects(self.client.post(reverse("cuentas:registro"), datos), "/")

    # --- Eliminar cuenta (derecho de cancelación) --------------------------------
    @override_settings(MEDIA_ROOT=settings.BASE_DIR / "media" / "_pruebas")
    def test_eliminar_cuenta_borra_todo(self):
        from apps.avisos.tests import foto_de_prueba
        from apps.avisos.fotos import optimizar

        aviso = Aviso.objects.create(
            usuario=self.ana, categoria="marketplace", tipo="usado", titulo="Bicicleta montañera usada",
            descripcion="x" * 30, ciudad=self.abancay, whatsapp="987654321",
        )
        foto = FotoAviso.objects.create(aviso=aviso, imagen=optimizar(foto_de_prueba()))
        ruta = Path(foto.imagen.path)
        self.client.force_login(self.ana)

        r = self.client.post(reverse("cuentas:eliminar_cuenta"), {"clave": "incorrecta"})
        self.assertContains(r, "no es correcta")
        with self.captureOnCommitCallbacks(execute=True):  # el archivo se borra al confirmar el cambio
            self.client.post(reverse("cuentas:eliminar_cuenta"), {"clave": "ClaveSegura123"})

        self.assertFalse(Usuario.objects.filter(email="ana@ejemplo.com").exists())
        self.assertFalse(Aviso.objects.exists())
        self.assertFalse(ruta.exists())
        import shutil
        shutil.rmtree(settings.BASE_DIR / "media" / "_pruebas", ignore_errors=True)


class PortadaYFotosTests(TestCase):
    def test_portada_tutorial_y_sin_etiqueta(self):
        r = self.client.get("/")
        self.assertContains(r, "data-tutorial")
        self.assertContains(r, "Pausar el tutorial")
        self.assertNotContains(r, '<span class="h-1.5 w-1.5 rounded-full bg-marca-500"></span>')  # la etiqueta quitada

    def test_menu_de_categorias_se_oculta_en_listados(self):
        menu = 'aria-label="Categorías">\n      <a href="/avisos/empleos/"'
        self.assertContains(self.client.get("/"), menu)
        self.assertNotContains(self.client.get("/avisos/empleos/"), menu)
        self.assertNotContains(self.client.get("/avisos/"), menu)

    def test_fondos_que_cambian_en_los_listados(self):
        from unittest import mock
        from apps.core import imagenes
        r = self.client.get("/avisos/empleos/")
        self.assertContains(r, "data-carrusel")
        self.assertEqual(r.content.count(b"data-lugar="), len(imagenes.FONDOS))
        self.assertEqual(r.content.count(b"data-src="), len(imagenes.FONDOS) - 1)  # solo la 1.ª se descarga al inicio
        # Si no hay ninguna foto, se usa la de por defecto y no falla.
        with mock.patch("apps.core.imagenes.finders.find", return_value=None):
            self.assertEqual(imagenes.fondos_al_azar(), [imagenes.FONDO_POR_DEFECTO])
