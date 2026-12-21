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


class IpRealTests(TestCase):
    """Detrás de PythonAnywhere, REMOTE_ADDR es el balanceador; la IP real viene en X-Real-IP."""

    def peticion(self, **meta):
        from django.test import RequestFactory
        return RequestFactory().get("/", REMOTE_ADDR="10.0.0.1", **meta)

    def test_sin_cabecera_usa_remote_addr(self):
        from apps.core.red import ip_cliente
        self.assertEqual(ip_cliente(self.peticion(HTTP_X_REAL_IP="200.1.2.3")), "10.0.0.1")

    @override_settings(IP_CABECERA="HTTP_X_REAL_IP")
    def test_con_cabecera_usa_la_ip_del_visitante(self):
        from apps.core.red import ip_cliente
        self.assertEqual(ip_cliente(self.peticion(HTTP_X_REAL_IP="200.1.2.3")), "200.1.2.3")
        self.assertEqual(ip_cliente(self.peticion()), "10.0.0.1")

    @override_settings(IP_CABECERA="HTTP_X_REAL_IP")
    def test_bloqueo_de_claves_es_por_visitante(self):
        """5 intentos fallidos desde una IP no deben bloquear a otra IP con el mismo correo."""
        Usuario.objects.create_user(email="ip@qhhatu.test", password="Clave-segura-123", nombre_completo="Ip", telefono="912345678", ciudad=Ciudad.objects.first())
        url = reverse("cuentas:login")
        for _ in range(6):
            self.client.post(url, {"username": "ip@qhhatu.test", "password": "mala"}, HTTP_X_REAL_IP="200.1.1.1")
        r = self.client.post(url, {"username": "ip@qhhatu.test", "password": "Clave-segura-123"}, HTTP_X_REAL_IP="200.2.2.2")
        self.assertEqual(r.status_code, 302)


class CorreoBrevoTests(TestCase):
    """Los correos salen por la API web de Brevo (funciona en el plan gratis de PythonAnywhere)."""

    @override_settings(EMAIL_BACKEND="apps.core.correo.BrevoBackend", BREVO_API_KEY="clave-de-prueba",
                       DEFAULT_FROM_EMAIL="QHHATU <hola@qhhatu.test>")
    def test_envia_a_la_api_de_brevo(self):
        import json
        from django.core.mail import EmailMultiAlternatives

        respuesta = mock.MagicMock()
        respuesta.__enter__.return_value.read.return_value = b'{"messageId": "1"}'
        with mock.patch("apps.core.correo.urlopen", return_value=respuesta) as urlopen:
            correo = EmailMultiAlternatives("Asunto", "Texto", to=["Ana Q <ana@qhhatu.test>"])
            correo.attach_alternative("<p>Texto</p>", "text/html")
            self.assertEqual(correo.send(), 1)
        peticion = urlopen.call_args.args[0]
        self.assertEqual(peticion.full_url, "https://api.brevo.com/v3/smtp/email")
        self.assertEqual(peticion.get_header("Api-key"), "clave-de-prueba")
        datos = json.loads(peticion.data)
        self.assertEqual(datos["sender"], {"email": "hola@qhhatu.test", "name": "QHHATU"})
        self.assertEqual(datos["to"], [{"email": "ana@qhhatu.test", "name": "Ana Q"}])
        self.assertEqual(datos["htmlContent"], "<p>Texto</p>")

    @override_settings(EMAIL_BACKEND="apps.core.correo.BrevoBackend", BREVO_API_KEY="clave-de-prueba")
    def test_un_error_de_brevo_no_rompe_la_pagina_si_es_silencioso(self):
        from django.core.mail import send_mail

        with mock.patch("apps.core.correo.urlopen", side_effect=OSError("sin internet")):
            self.assertEqual(send_mail("A", "B", None, ["x@qhhatu.test"], fail_silently=True), 0)
            with self.assertRaises(OSError):
                send_mail("A", "B", None, ["x@qhhatu.test"])


class BuscadoresTests(TestCase):
    def test_portada_lleva_el_nombre_primero_para_google(self):
        r = self.client.get(reverse("core:inicio"))
        html = r.content.decode()
        self.assertIn("<title>QHHATU · ", html)
        self.assertIn('"@type":"WebSite","name":"QHHATU"', html)
        self.assertIn('name="description" content="QHHATU ', html)

    @override_settings(GOOGLE_VERIFICACION="abc123")
    def test_etiqueta_de_google_search_console(self):
        r = self.client.get(reverse("core:inicio"))
        self.assertContains(r, '<meta name="google-site-verification" content="abc123">', html=False)


class AsistenteServiciosTests(TestCase):
    """python manage.py configurar_servicios: pone las claves en el .env sin editarlo a mano."""

    def setUp(self):
        import tempfile
        self.carpeta = Path(tempfile.mkdtemp())
        self.env = self.carpeta / ".env"
        self.env.write_text('SECRET_KEY="no-tocar#$"\nDEBUG=False\nCORREO_CONTACTO=\nTURNSTILE_SITE_KEY=\n', encoding="utf-8")

    def tearDown(self):
        import shutil
        shutil.rmtree(self.carpeta, ignore_errors=True)

    def correr(self, respuestas, secretos, brevo_ok=True, cloudflare_errores=("invalid-input-response",)):
        import io
        import json
        from urllib.error import HTTPError
        from django.core.management import call_command

        def falso_urlopen(peticion, timeout=None):
            r = mock.MagicMock()
            if "api.brevo.com/v3/account" in peticion.full_url:
                if not brevo_ok:
                    raise HTTPError(peticion.full_url, 401, "no", {}, io.BytesIO(b"{}"))
                r.__enter__.return_value = io.BytesIO(json.dumps({"email": "cuenta@qhhatu.test"}).encode())
            else:
                r.__enter__.return_value = io.BytesIO(json.dumps({"success": False, "error-codes": list(cloudflare_errores)}).encode())
            return r

        salida = io.StringIO()
        with override_settings(BASE_DIR=self.carpeta), \
                mock.patch("builtins.input", side_effect=respuestas), \
                mock.patch("getpass.getpass", side_effect=secretos), \
                mock.patch("apps.core.management.commands.configurar_servicios.urlopen", side_effect=falso_urlopen):
            call_command("configurar_servicios", stdout=salida)
        from apps.core.management.commands.configurar_servicios import leer_env
        return leer_env(self.env)[1], salida.getvalue()

    def test_guarda_todo_y_no_toca_lo_demas(self):
        valores, salida = self.correr(
            ["contacto@qhhatu.test", "", "hola@qhhatu.test", "n", "sitio-123", '<meta name="google-site-verification" content="g-456" />'],
            ["xkeysib-clave", "secreta-789"],
        )
        self.assertEqual(valores["SECRET_KEY"], "no-tocar#$")
        self.assertEqual(valores["CORREO_CONTACTO"], "contacto@qhhatu.test")
        self.assertEqual(valores["EMAIL_BACKEND"], "apps.core.correo.BrevoBackend")
        self.assertEqual(valores["BREVO_API_KEY"], "xkeysib-clave")
        self.assertEqual(valores["DEFAULT_FROM_EMAIL"], "QHHATU <hola@qhhatu.test>")
        self.assertEqual(valores["TURNSTILE_SECRET_KEY"], "secreta-789")
        self.assertEqual(valores["GOOGLE_VERIFICACION"], "g-456")
        self.assertNotIn("xkeysib-clave", salida)  # las claves secretas nunca se muestran
        self.assertNotIn("secreta-789", salida)
        # el .env sigue siendo legible por Django/dotenv
        from dotenv import dotenv_values
        self.assertEqual(dotenv_values(self.env)["DEFAULT_FROM_EMAIL"], "QHHATU <hola@qhhatu.test>")

    def test_clave_mala_no_se_guarda(self):
        valores, salida = self.correr(
            ["", "", "hola@qhhatu.test", "sitio-123", ""],
            ["xkeysib-mala", "secreta-mala"],
            brevo_ok=False, cloudflare_errores=("invalid-input-secret",),
        )
        self.assertNotIn("BREVO_API_KEY", valores)
        self.assertNotIn("EMAIL_BACKEND", valores)
        self.assertEqual(valores["TURNSTILE_SITE_KEY"], "")
        self.assertIn("No se activó Brevo", salida)
        self.assertIn("No se activó el anti-bots", salida)

    def test_todo_en_blanco_no_cambia_nada(self):
        antes = self.env.read_text(encoding="utf-8")
        _, salida = self.correr(["", "", "", ""], ["", ""])
        self.assertEqual(self.env.read_text(encoding="utf-8"), antes)
        self.assertIn("No hubo cambios", salida)
