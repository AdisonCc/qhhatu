import shutil
import tempfile
from datetime import timedelta
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from apps.core.models import Ciudad
from apps.cuentas.models import Usuario

from .models import Aviso

MEDIA_TEMPORAL = tempfile.mkdtemp()


def foto_de_prueba(nombre="foto.jpg", tam=(2400, 1800)):
    """Una foto JPG con datos GPS falsos en el EXIF, como las de un celular."""
    salida = BytesIO()
    exif = Image.Exif()
    exif[0x8825] = {1: "S", 2: (13.0, 38.0, 0.0)}  # GPSInfo
    Image.new("RGB", tam, (200, 80, 40)).save(salida, "JPEG", exif=exif)
    return SimpleUploadedFile(nombre, salida.getvalue(), content_type="image/jpeg")


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class AvisosTests(TestCase):
    @classmethod
    def tearDownClass(cls):
        super().tearDownClass()
        shutil.rmtree(MEDIA_TEMPORAL, ignore_errors=True)

    def setUp(self):
        self.abancay = Ciudad.objects.get(slug="abancay")
        self.ana = Usuario.objects.create_user(
            email="ana@ejemplo.com", password="ClaveSegura123", nombre_completo="Ana Quispe",
            telefono="987654321", ciudad=self.abancay,
        )
        self.beto = Usuario.objects.create_user(
            email="beto@ejemplo.com", password="ClaveSegura123", nombre_completo="Beto Huamán",
            telefono="912345678", ciudad=self.abancay,
        )

    def crear(self, **extra):
        datos = dict(
            usuario=self.ana, categoria="alojamientos", tipo="cuarto", titulo="Cuarto amoblado cerca a la plaza",
            descripcion="Cuarto con baño propio, agua caliente e internet.", precio=350,
            ciudad=self.abancay, whatsapp="987654321",
        )
        datos.update(extra)
        return Aviso.objects.create(**datos)

    def datos_form(self, **extra):
        datos = {
            "titulo": "Se vende laptop Lenovo en buen estado", "tipo": "usado",
            "descripcion": "Laptop de 8 GB de RAM, poco uso, con cargador original.",
            "precio": "1200", "ciudad": self.abancay.pk, "referencia": "Av. Díaz Bárcenas",
            "whatsapp": "987654321",
        }
        datos.update(extra)
        return datos

    # --- Ver avisos (público) -------------------------------------------------
    def test_listado_y_detalle_son_publicos(self):
        aviso = self.crear()
        self.assertContains(self.client.get(reverse("avisos:listado")), aviso.titulo)
        self.assertContains(self.client.get(reverse("avisos:categoria", args=["alojamientos"])), aviso.titulo)
        r = self.client.get(aviso.get_absolute_url())
        self.assertContains(r, "wa.me/51987654321")
        self.assertContains(r, "S/ 350")
        self.assertNotContains(r, "ana@ejemplo.com")  # nunca se muestra el correo

    def test_categoria_inexistente_da_404(self):
        self.assertEqual(self.client.get("/avisos/inventada/").status_code, 404)

    def test_vencidos_pausados_y_eliminados_no_se_muestran(self):
        vencido = self.crear(titulo="Aviso vencido de prueba", vence_el=timezone.localdate() - timedelta(days=1))
        pausado = self.crear(titulo="Aviso pausado de prueba", estado="pausado")
        eliminado = self.crear(titulo="Aviso eliminado de prueba", estado="retirado")
        r = self.client.get(reverse("avisos:listado"))
        for a in (vencido, pausado, eliminado):
            self.assertNotContains(r, a.titulo)
            self.assertEqual(self.client.get(a.get_absolute_url()).status_code, 404)

    def test_dueno_ve_su_aviso_pausado(self):
        pausado = self.crear(estado="pausado")
        self.client.force_login(self.ana)
        self.assertContains(self.client.get(pausado.get_absolute_url()), "pausado")

    def test_filtro_por_palabra_y_ciudad(self):
        self.crear(titulo="Cuarto amoblado cerca a la plaza")
        self.crear(titulo="Departamento grande en Andahuaylas", ciudad=Ciudad.objects.get(slug="andahuaylas"))
        r = self.client.get(reverse("avisos:listado"), {"q": "amoblado"})
        self.assertContains(r, "Cuarto amoblado")
        self.assertNotContains(r, "Departamento grande")
        r = self.client.get(reverse("avisos:listado"), {"ciudad": "andahuaylas"})
        self.assertContains(r, "Departamento grande")
        self.assertNotContains(r, "Cuarto amoblado")

    def test_vistas_cuentan_solo_visitantes(self):
        aviso = self.crear()
        self.client.get(aviso.get_absolute_url())
        self.client.force_login(self.ana)
        self.client.get(aviso.get_absolute_url())
        aviso.refresh_from_db()
        self.assertEqual(aviso.vistas, 1)

    def test_slug_incorrecto_redirige(self):
        aviso = self.crear()
        r = self.client.get(reverse("avisos:detalle", args=[aviso.pk, "otro-texto"]))
        self.assertRedirects(r, aviso.get_absolute_url(), status_code=301)

    # --- Publicar ---------------------------------------------------------------
    def test_publicar_requiere_sesion(self):
        r = self.client.get(reverse("avisos:publicar"))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse("cuentas:login"), r["Location"])

    def test_publicar_con_fotos(self):
        self.client.force_login(self.ana)
        datos = self.datos_form(fotos=[foto_de_prueba("a.jpg"), foto_de_prueba("b.jpg")])
        r = self.client.post(reverse("avisos:publicar") + "?categoria=marketplace", datos)
        aviso = Aviso.objects.get()
        self.assertRedirects(r, aviso.get_absolute_url())
        self.assertEqual(aviso.usuario, self.ana)
        self.assertEqual(aviso.categoria, "marketplace")
        self.assertEqual(aviso.vence_el, timezone.localdate() + timedelta(days=30))
        self.assertEqual(aviso.fotos.count(), 2)
        with Image.open(aviso.fotos.first().imagen.path) as img:
            self.assertEqual(img.format, "WEBP")
            self.assertLessEqual(max(img.size), 1600)
            self.assertNotIn(0x8825, img.getexif())  # sin GPS

    def test_tipo_debe_ser_de_la_categoria(self):
        self.client.force_login(self.ana)
        r = self.client.post(reverse("avisos:publicar") + "?categoria=marketplace", self.datos_form(tipo="cuarto"))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Aviso.objects.exists())

    def test_maximo_de_fotos(self):
        self.client.force_login(self.ana)
        fotos = [foto_de_prueba(f"{i}.jpg", (50, 50)) for i in range(7)]
        r = self.client.post(reverse("avisos:publicar") + "?categoria=marketplace", self.datos_form(fotos=fotos))
        self.assertContains(r, "como máximo 6 fotos")
        self.assertFalse(Aviso.objects.exists())

    def test_archivo_que_no_es_imagen(self):
        self.client.force_login(self.ana)
        falso = SimpleUploadedFile("virus.jpg", b"esto no es una imagen", content_type="image/jpeg")
        r = self.client.post(reverse("avisos:publicar") + "?categoria=marketplace", self.datos_form(fotos=[falso]))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Aviso.objects.exists())

    def test_evento_exige_fecha_futura_y_vence_ese_dia(self):
        self.client.force_login(self.ana)
        url = reverse("avisos:publicar") + "?categoria=eventos"
        pasado = (timezone.localtime() - timedelta(days=1)).strftime("%Y-%m-%dT%H:%M")
        r = self.client.post(url, self.datos_form(tipo="feria", fecha_evento=pasado))
        self.assertContains(r, "debe ser en el futuro")
        futuro = timezone.localtime() + timedelta(days=5)
        self.client.post(url, self.datos_form(tipo="feria", fecha_evento=futuro.strftime("%Y-%m-%dT%H:%M")))
        self.assertEqual(Aviso.objects.get().vence_el, futuro.date())

    @override_settings(AVISOS_ACTIVOS_POR_USUARIO=1)
    def test_limite_de_avisos_activos(self):
        self.crear()
        self.client.force_login(self.ana)
        r = self.client.post(reverse("avisos:publicar") + "?categoria=marketplace", self.datos_form())
        self.assertContains(r, "el máximo permitido")
        self.assertEqual(Aviso.objects.count(), 1)

    # --- Gestionar mis avisos ---------------------------------------------------
    def test_editar_y_quitar_foto(self):
        self.client.force_login(self.ana)
        self.client.post(reverse("avisos:publicar") + "?categoria=marketplace", self.datos_form(fotos=[foto_de_prueba()]))
        aviso = Aviso.objects.get()
        foto = aviso.fotos.get()
        ruta = foto.imagen.path
        self.client.post(reverse("avisos:editar", args=[aviso.pk]),
                         self.datos_form(titulo="Laptop Lenovo rebajada de precio", quitar_fotos=[foto.pk]))
        aviso.refresh_from_db()
        self.assertEqual(aviso.titulo, "Laptop Lenovo rebajada de precio")
        self.assertEqual(aviso.fotos.count(), 0)
        import os
        self.assertFalse(os.path.exists(ruta))  # el archivo también se borró

    def test_nadie_edita_avisos_ajenos(self):
        aviso = self.crear()
        self.client.force_login(self.beto)
        self.assertEqual(self.client.get(reverse("avisos:editar", args=[aviso.pk])).status_code, 404)
        r = self.client.post(reverse("avisos:cambiar_estado", args=[aviso.pk, "eliminar"]))
        self.assertEqual(r.status_code, 404)
        aviso.refresh_from_db()
        self.assertEqual(aviso.estado, "activo")

    def test_pausar_reactivar_renovar_eliminar(self):
        aviso = self.crear(vence_el=timezone.localdate() + timedelta(days=2))
        self.client.force_login(self.ana)
        url = lambda accion: reverse("avisos:cambiar_estado", args=[aviso.pk, accion])  # noqa: E731

        self.assertEqual(self.client.get(url("pausar")).status_code, 405)  # solo POST
        self.client.post(url("pausar"))
        aviso.refresh_from_db(); self.assertEqual(aviso.estado, "pausado")  # noqa: E702
        self.client.post(url("reactivar"))
        aviso.refresh_from_db(); self.assertEqual(aviso.estado, "activo")  # noqa: E702
        self.client.post(url("renovar"))
        aviso.refresh_from_db(); self.assertEqual(aviso.vence_el, timezone.localdate() + timedelta(days=30))  # noqa: E702
        self.client.post(url("eliminar"))
        aviso.refresh_from_db(); self.assertEqual(aviso.estado, "retirado")  # noqa: E702
        self.assertNotContains(self.client.get(reverse("avisos:mis_avisos")), aviso.titulo)

    def test_portada_muestra_avisos_recientes(self):
        aviso = self.crear()
        r = self.client.get(reverse("core:inicio"))
        self.assertContains(r, aviso.titulo)
        self.assertContains(r, "1 aviso")
