import shutil
import tempfile
from datetime import timedelta
from io import BytesIO

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import Client, TestCase, override_settings
from django.urls import reverse
from django.utils import timezone
from PIL import Image

from apps.core.models import Ciudad
from apps.cuentas.models import Usuario

from .fotos import optimizar
from .models import Aviso, FotoAviso, Reporte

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

    def test_recargar_no_infla_las_vistas(self):
        aviso = self.crear()
        for _ in range(3):
            self.client.get(aviso.get_absolute_url())
        aviso.refresh_from_db()
        self.assertEqual(aviso.vistas, 1)
        otro = Client()  # otra persona sí suma
        otro.get(aviso.get_absolute_url())
        aviso.refresh_from_db()
        self.assertEqual(aviso.vistas, 2)

    def test_eventos_gratis_cuentan_como_cero_al_filtrar(self):
        from datetime import timedelta
        from django.utils import timezone
        gratis = self.crear(categoria="eventos", tipo="feria", titulo="Feria gratis en la plaza", precio=None,
                            fecha_evento=timezone.now() + timedelta(days=5))
        self.crear(categoria="eventos", tipo="feria", titulo="Concierto con entrada pagada", precio=50,
                   fecha_evento=timezone.now() + timedelta(days=5))
        r = self.client.get(reverse("avisos:categoria", args=["eventos"]) + "?precio_max=20")
        self.assertContains(r, gratis.titulo)
        self.assertNotContains(r, "Concierto con entrada")
        r = self.client.get(reverse("avisos:categoria", args=["eventos"]) + "?orden=precio_menor")
        self.assertLess(r.content.decode().index("Feria gratis"), r.content.decode().index("Concierto con entrada"))

    def test_slug_incorrecto_redirige(self):
        aviso = self.crear()
        r = self.client.get(reverse("avisos:detalle", args=[aviso.pk, "otro-texto"]))
        self.assertRedirects(r, aviso.get_absolute_url(), status_code=301)

    # --- Publicar ---------------------------------------------------------------
    def test_publicar_requiere_sesion(self):
        r = self.client.get(reverse("avisos:publicar"))
        self.assertEqual(r.status_code, 302)
        self.assertIn(reverse("cuentas:login"), r["Location"])

    def test_formulario_propone_ciudad_y_whatsapp_del_perfil(self):
        self.client.force_login(self.ana)
        r = self.client.get(reverse("avisos:publicar") + "?categoria=marketplace")
        self.assertEqual(r.context["form"]["whatsapp"].value(), "987654321")
        self.assertEqual(r.context["form"]["ciudad"].value(), self.abancay.pk)

    def test_publicar_con_errores_avisa_arriba_y_pide_las_fotos_de_nuevo(self):
        self.client.force_login(self.ana)
        datos = self.datos_form(titulo="Corto", fotos=[foto_de_prueba("a.jpg")])
        r = self.client.post(reverse("avisos:publicar") + "?categoria=marketplace", datos)
        self.assertEqual(r.status_code, 200)
        self.assertContains(r, "Todavía no se publicó")
        self.assertContains(r, "Vuelve a elegir tus fotos")
        self.assertContains(r, "data-error")
        self.assertFalse(Aviso.objects.exists())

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
            self.assertLessEqual(max(img.size), 1280)
            self.assertNotIn(0x8825, img.getexif())  # sin GPS

    def test_tipo_debe_ser_de_la_categoria(self):
        self.client.force_login(self.ana)
        r = self.client.post(reverse("avisos:publicar") + "?categoria=marketplace", self.datos_form(tipo="cuarto"))
        self.assertEqual(r.status_code, 200)
        self.assertFalse(Aviso.objects.exists())

    def test_maximo_de_fotos(self):
        self.client.force_login(self.ana)
        fotos = [foto_de_prueba(f"{i}.jpg", (50, 50)) for i in range(4)]
        r = self.client.post(reverse("avisos:publicar") + "?categoria=marketplace", self.datos_form(fotos=fotos))
        self.assertContains(r, "como máximo 3 fotos")
        self.assertFalse(Aviso.objects.exists())

    def test_fotos_quedan_livianas(self):
        # Foto "real" de celular (con detalle, no un color plano) de 4000x3000.
        foto = Image.effect_noise((4000, 3000), 40).convert("RGB")
        entrada = BytesIO()
        foto.save(entrada, "JPEG", quality=92)
        resultado = optimizar(SimpleUploadedFile("cel.jpg", entrada.getvalue()))
        self.assertLess(resultado.size, len(entrada.getvalue()) / 4)
        with Image.open(resultado) as img:
            self.assertEqual(max(img.size), 1280)

    def test_aviso_antiguo_con_mas_fotos_se_puede_editar(self):
        aviso = self.crear(categoria="marketplace", tipo="usado")
        for i in range(5):
            FotoAviso.objects.create(aviso=aviso, imagen=optimizar(foto_de_prueba(f"{i}.jpg", (50, 50))))
        self.client.force_login(self.ana)
        r = self.client.post(reverse("avisos:editar", args=[aviso.pk]), self.datos_form(titulo="Laptop Lenovo rebajada"))
        self.assertEqual(r.status_code, 302)
        aviso.refresh_from_db()
        self.assertEqual(aviso.titulo, "Laptop Lenovo rebajada")
        # Pero no se pueden agregar más fotos.
        r = self.client.post(reverse("avisos:editar", args=[aviso.pk]), self.datos_form(fotos=[foto_de_prueba("x.jpg", (50, 50))]))
        self.assertContains(r, "como máximo 3 fotos")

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
        with self.captureOnCommitCallbacks(execute=True):  # el archivo se borra al confirmar el cambio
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


class BusquedaYFavoritosTests(TestCase):
    def setUp(self):
        self.abancay = Ciudad.objects.get(slug="abancay")
        self.ana = Usuario.objects.create_user(
            email="ana@ejemplo.com", password="ClaveSegura123", nombre_completo="Ana Quispe",
            telefono="987654321", ciudad=self.abancay,
        )

    def crear(self, titulo, **extra):
        datos = dict(
            usuario=self.ana, categoria="marketplace", tipo="usado", titulo=titulo,
            descripcion="Descripción de prueba suficientemente larga.", ciudad=self.abancay, whatsapp="987654321",
        )
        datos.update(extra)
        return Aviso.objects.create(**datos)

    def titulos(self, url, **params):
        r = self.client.get(url, params)
        self.assertEqual(r.status_code, 200)
        return [a.titulo for a in r.context["pagina"].object_list]

    # --- Búsqueda y filtros -----------------------------------------------------
    def test_busqueda_con_varias_palabras_y_sin_tildes(self):
        self.crear("Teléfono Samsung Galaxy A54")
        self.crear("Funda para teléfono")
        url = reverse("avisos:listado")
        self.assertEqual(self.titulos(url, q="telefono samsung"), ["Teléfono Samsung Galaxy A54"])
        self.assertEqual(len(self.titulos(url, q="TELEFONO")), 2)

    def test_busqueda_con_tildes_y_enes_en_cualquier_base(self):
        self.crear("Chompa de NIÑO talla 8", descripcion="Lana de alpaca, ideal para el frío de Andahuaylas.")
        url = reverse("avisos:listado")
        for q in ("niño", "nino", "NINO", "frio andahuaylas", "ALPACA"):
            self.assertEqual(self.titulos(url, q=q), ["Chompa de NIÑO talla 8"], q)
        self.assertEqual(self.titulos(url, q="%"), [])  # los comodines se buscan como texto

    def test_editar_actualiza_la_busqueda(self):
        aviso = self.crear("Bicicleta montañera")
        aviso.titulo = "Scooter eléctrico"
        aviso.save()
        url = reverse("avisos:listado")
        self.assertEqual(self.titulos(url, q="electrico"), ["Scooter eléctrico"])
        self.assertEqual(self.titulos(url, q="bicicleta"), [])

    def test_filtro_por_tipo_y_precio(self):
        self.crear("Laptop nueva en caja", tipo="nuevo", precio=2500)
        self.crear("Laptop usada barata", tipo="usado", precio=900)
        self.crear("Laptop a tratar", tipo="usado")
        url = reverse("avisos:categoria", args=["marketplace"])
        self.assertEqual(self.titulos(url, tipo="nuevo"), ["Laptop nueva en caja"])
        self.assertEqual(self.titulos(url, precio_max="1000"), ["Laptop usada barata"])
        # mínimo y máximo invertidos se corrigen solos
        self.assertEqual(self.titulos(url, precio_min="3000", precio_max="2000"), ["Laptop nueva en caja"])

    def test_ordenar_por_precio_deja_a_tratar_al_final(self):
        self.crear("Barato", precio=10)
        self.crear("A tratar")
        self.crear("Caro", precio=500)
        url = reverse("avisos:listado")
        self.assertEqual(self.titulos(url, orden="precio_menor"), ["Barato", "Caro", "A tratar"])
        self.assertEqual(self.titulos(url, orden="precio_mayor"), ["Caro", "Barato", "A tratar"])

    def test_eventos_proximos_primero(self):
        ahora = timezone.now()
        self.crear("Evento lejano", categoria="eventos", tipo="feria", fecha_evento=ahora + timedelta(days=20))
        self.crear("Evento cercano", categoria="eventos", tipo="feria", fecha_evento=ahora + timedelta(days=2))
        url = reverse("avisos:categoria", args=["eventos"])
        self.assertEqual(self.titulos(url), ["Evento cercano", "Evento lejano"])

    def test_solo_con_fotos(self):
        con = self.crear("Con foto")
        con.fotos.create(imagen="avisos/prueba.webp")
        self.crear("Sin foto")
        self.assertEqual(self.titulos(reverse("avisos:listado"), con_fotos="on"), ["Con foto"])

    def test_filtros_invalidos_no_rompen_la_pagina(self):
        self.crear("Algo a la venta")
        url = reverse("avisos:listado")
        self.assertEqual(self.titulos(url, precio_min="abc", orden="hackeo", tipo="xx"), ["Algo a la venta"])

    # --- Favoritos --------------------------------------------------------------
    def test_guardar_y_quitar_favorito(self):
        aviso = self.crear("Bicicleta montañera")
        self.client.force_login(self.ana)
        url = reverse("avisos:favorito", args=[aviso.pk])

        r = self.client.post(url, {"next": "/avisos/"})
        self.assertRedirects(r, "/avisos/")
        self.assertContains(self.client.get(reverse("avisos:mis_favoritos")), "Bicicleta montañera")

        r = self.client.post(url, headers={"X-Requested-With": "fetch"})
        self.assertEqual(r.json(), {"guardado": False})
        self.assertFalse(self.ana.favoritos.exists())

    def test_favorito_requiere_sesion_y_post(self):
        aviso = self.crear("Bicicleta montañera")
        url = reverse("avisos:favorito", args=[aviso.pk])
        self.assertEqual(self.client.post(url).status_code, 302)  # a iniciar sesión
        self.client.force_login(self.ana)
        self.assertEqual(self.client.get(url).status_code, 405)

    def test_next_externo_no_se_sigue(self):
        aviso = self.crear("Bicicleta montañera")
        self.client.force_login(self.ana)
        r = self.client.post(reverse("avisos:favorito", args=[aviso.pk]), {"next": "https://sitio-malo.com/"})
        self.assertRedirects(r, aviso.get_absolute_url())

    def test_favorito_no_disponible_se_avisa(self):
        aviso = self.crear("Bicicleta montañera")
        self.client.force_login(self.ana)
        self.client.post(reverse("avisos:favorito", args=[aviso.pk]))
        Aviso.objects.filter(pk=aviso.pk).update(estado="pausado")
        r = self.client.get(reverse("avisos:mis_favoritos"))
        self.assertNotContains(r, "Bicicleta montañera")
        self.assertContains(r, "ya no está disponible")


class ModeracionTests(TestCase):
    def setUp(self):
        from django.contrib.auth.models import Group
        self.abancay = Ciudad.objects.get(slug="abancay")
        self.autor = self.usuario("autor@ejemplo.com")
        self.moderador = self.usuario("mod@ejemplo.com")
        self.moderador.groups.add(Group.objects.get(name="Moderadores"))
        self.aviso = Aviso.objects.create(
            usuario=self.autor, categoria="empleos", tipo="completo", titulo="Trabajo fácil desde casa",
            descripcion="Gana mucho dinero, solo deposita 50 soles para empezar.", ciudad=self.abancay,
            whatsapp="987654321",
        )

    def usuario(self, email, telefono="987654321"):
        return Usuario.objects.create_user(
            email=email, password="ClaveSegura123", nombre_completo=email.split("@")[0].title(),
            telefono=telefono, ciudad=self.abancay,
        )

    def reportar(self, quien, motivo="estafa"):
        self.client.force_login(quien)
        return self.client.post(reverse("avisos:reportar", args=[self.aviso.pk]), {"motivo": motivo, "detalle": "Pide depósito"})

    # --- Reportar ---------------------------------------------------------------
    def test_reportar_requiere_sesion(self):
        r = self.client.get(reverse("avisos:reportar", args=[self.aviso.pk]))
        self.assertIn(reverse("cuentas:login"), r["Location"])

    def test_reportar_una_sola_vez(self):
        vecino = self.usuario("vecino@ejemplo.com")
        self.reportar(vecino)
        self.reportar(vecino)
        self.assertEqual(self.aviso.reportes.count(), 1)

    def test_no_se_reporta_el_propio_aviso(self):
        self.reportar(self.autor)
        self.assertFalse(self.aviso.reportes.exists())

    def test_tres_reportes_ocultan_el_aviso(self):
        for i in range(3):
            self.reportar(self.usuario(f"vecino{i}@ejemplo.com"))
        self.aviso.refresh_from_db()
        self.assertEqual(self.aviso.estado, "revision")
        self.client.logout()
        self.assertEqual(self.client.get(self.aviso.get_absolute_url()).status_code, 404)
        self.client.force_login(self.autor)  # el autor sí lo ve, con el aviso de revisión
        self.assertContains(self.client.get(self.aviso.get_absolute_url()), "en revisión")

    @override_settings(AVISOS_ACTIVOS_POR_USUARIO=100)
    def test_limite_de_reportes_por_dia(self):
        from . import views
        vecino = self.usuario("vecino@ejemplo.com")
        for i in range(views.REPORTES_POR_DIA):
            otro = Aviso.objects.create(
                usuario=self.autor, categoria="eventos", tipo="feria", titulo=f"Evento número {i}",
                descripcion="x" * 30, ciudad=self.abancay, whatsapp="987654321",
            )
            Reporte.objects.create(aviso=otro, usuario=vecino, motivo="spam")
        self.reportar(vecino)
        self.assertFalse(self.aviso.reportes.exists())

    # --- Panel de moderación ------------------------------------------------------
    def test_panel_solo_para_moderadores(self):
        self.client.force_login(self.autor)
        self.assertEqual(self.client.get(reverse("moderacion:panel")).status_code, 403)
        self.client.force_login(self.moderador)
        self.assertEqual(self.client.get(reverse("moderacion:panel")).status_code, 200)

    def test_panel_lista_avisos_reportados(self):
        self.reportar(self.usuario("vecino@ejemplo.com"))
        self.client.force_login(self.moderador)
        r = self.client.get(reverse("moderacion:panel"))
        self.assertContains(r, self.aviso.titulo)
        self.assertContains(r, "1 reporte")

    def test_descartar_reportes_vuelve_a_publicar(self):
        for i in range(3):
            self.reportar(self.usuario(f"vecino{i}@ejemplo.com"))
        self.client.force_login(self.moderador)
        self.client.post(reverse("moderacion:revisar", args=[self.aviso.pk]), {"accion": "descartar"})
        self.aviso.refresh_from_db()
        self.assertEqual(self.aviso.estado, "activo")
        self.assertFalse(self.aviso.reportes.filter(estado="pendiente").exists())

    def test_eliminar_exige_motivo_y_avisa_al_autor(self):
        from django.core import mail
        self.reportar(self.usuario("vecino@ejemplo.com"))
        self.client.force_login(self.moderador)
        url = reverse("moderacion:revisar", args=[self.aviso.pk])
        r = self.client.post(url, {"accion": "eliminar"})
        self.assertContains(r, "Escribe el motivo")
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(url, {"accion": "eliminar", "motivo": "Pide pagos por adelantado"})
        self.aviso.refresh_from_db()
        self.assertEqual(self.aviso.estado, "retirado")
        self.assertEqual(self.aviso.motivo_retiro, "Pide pagos por adelantado")
        self.assertEqual(len(mail.outbox), 1)
        self.assertIn("Pide pagos por adelantado", mail.outbox[0].body)
        self.assertEqual(mail.outbox[0].to, ["autor@ejemplo.com"])
        self.assertEqual(self.aviso.reportes.get().estado, "atendido")
        self.assertEqual(self.client.get(reverse("moderacion:panel")).context["resumen"]["resueltos_hoy"], 1)

    def test_bloquear_cuenta_oculta_todos_sus_avisos(self):
        otro = Aviso.objects.create(
            usuario=self.autor, categoria="marketplace", tipo="usado", titulo="Celular robado barato",
            descripcion="x" * 30, ciudad=self.abancay, whatsapp="987654321",
        )
        self.reportar(self.usuario("vecino@ejemplo.com"))
        self.client.force_login(self.moderador)
        self.client.post(reverse("moderacion:revisar", args=[self.aviso.pk]), {"accion": "bloquear", "motivo": "Estafa"})
        self.autor.refresh_from_db()
        self.assertFalse(self.autor.is_active)
        self.client.logout()
        self.assertNotContains(self.client.get(reverse("avisos:listado")), otro.titulo)
        self.assertEqual(self.client.get(otro.get_absolute_url()).status_code, 404)
        r = self.client.post(reverse("cuentas:login"), {"username": "autor@ejemplo.com", "password": "ClaveSegura123"})
        self.assertFalse(r.wsgi_request.user.is_authenticated)

    def test_no_se_bloquea_al_equipo(self):
        self.autor.is_staff = True
        self.autor.save()
        self.reportar(self.usuario("vecino@ejemplo.com"))
        self.client.force_login(self.moderador)
        self.client.post(reverse("moderacion:revisar", args=[self.aviso.pk]), {"accion": "bloquear", "motivo": "x"})
        self.autor.refresh_from_db()
        self.assertTrue(self.autor.is_active)


@override_settings(MEDIA_ROOT=MEDIA_TEMPORAL)
class ArchivosYCompartirTests(TestCase):
    """Revisión antes de publicar: fotos de perfil, archivos huérfanos, limpieza, favoritos y compartir."""

    def setUp(self):
        self.abancay = Ciudad.objects.get(slug="abancay")
        self.ana = Usuario.objects.create_user(
            email="ana@ejemplo.com", password="ClaveSegura123", nombre_completo="Ana Quispe",
            telefono="987654321", ciudad=self.abancay,
        )

    def crear_con_foto(self, **extra):
        from .models import FotoAviso
        datos = dict(usuario=self.ana, categoria="marketplace", tipo="usado", titulo="Bicicleta montañera aro 26",
                     descripcion="Bicicleta en buen estado, con frenos nuevos.", precio=450,
                     ciudad=self.abancay, whatsapp="987654321")
        datos.update(extra)
        aviso = Aviso.objects.create(**datos)
        foto = FotoAviso.objects.create(aviso=aviso, imagen=SimpleUploadedFile("f.webp", b"x"))
        return aviso, foto

    def existe(self, campo):
        return campo.storage.exists(campo.name)

    def test_foto_de_perfil_cuadrada_sin_gps_y_la_anterior_se_borra(self):
        self.client.force_login(self.ana)
        url = reverse("cuentas:cambiar_foto")
        with self.captureOnCommitCallbacks(execute=True):
            r = self.client.post(url, {"foto": foto_de_prueba()}, headers={"X-Requested-With": "fetch"})
        self.assertEqual(r.status_code, 200)
        self.ana.refresh_from_db()
        self.assertEqual(r.json()["url"], self.ana.foto.url)
        primera = self.ana.foto.name
        self.assertTrue(primera.endswith(".webp"))
        with Image.open(self.ana.foto.path) as imagen:
            self.assertEqual(imagen.size, (512, 512))  # foto de 2400x1800: se recorta cuadrada
            self.assertNotIn(0x8825, imagen.getexif())  # sin GPS
        # Cambiar la foto (sin JavaScript, formulario normal): la anterior desaparece del disco.
        with self.captureOnCommitCallbacks(execute=True):
            r = self.client.post(url, {"foto": foto_de_prueba("otra.jpg")})
        self.assertRedirects(r, reverse("cuentas:perfil"))
        self.ana.refresh_from_db()
        self.assertNotEqual(self.ana.foto.name, primera)
        self.assertFalse(self.ana.foto.storage.exists(primera))
        # Eliminar la foto: se borra el archivo y vuelve la inicial.
        segunda = self.ana.foto.name
        with self.captureOnCommitCallbacks(execute=True):
            self.client.post(reverse("cuentas:quitar_foto"))
        self.ana.refresh_from_db()
        self.assertFalse(self.ana.foto)
        self.assertFalse(self.ana.foto.storage.exists(segunda))
        self.assertContains(self.client.get(reverse("cuentas:perfil")), "Agregar foto")

    def test_foto_de_perfil_invalida_y_permisos(self):
        url = reverse("cuentas:cambiar_foto")
        self.assertEqual(self.client.post(url).status_code, 302)  # sin sesión: al login
        self.client.force_login(self.ana)
        self.assertEqual(self.client.get(url).status_code, 405)    # solo POST
        falso = SimpleUploadedFile("virus.jpg", b"esto no es una imagen", content_type="image/jpeg")
        r = self.client.post(url, {"foto": falso}, headers={"X-Requested-With": "fetch"})
        self.assertEqual(r.status_code, 400)
        self.assertIn("no es una imagen", r.json()["error"])
        self.ana.refresh_from_db()
        self.assertFalse(self.ana.foto)
        # Guardar los datos del perfil no toca la foto.
        self.client.post(reverse("cuentas:perfil"), {"nombre_completo": "Ana Q.", "telefono": "987654321", "ciudad": self.abancay.pk})
        self.ana.refresh_from_db()
        self.assertEqual(self.ana.nombre_completo, "Ana Q.")

    def test_borrar_aviso_o_usuario_borra_los_archivos(self):
        aviso, foto = self.crear_con_foto()
        self.assertTrue(self.existe(foto.imagen))
        with self.captureOnCommitCallbacks(execute=True):
            aviso.delete()  # como desde el panel de administración (en cascada)
        self.assertFalse(self.existe(foto.imagen))

        _, foto2 = self.crear_con_foto()
        with self.captureOnCommitCallbacks(execute=True):
            self.ana.delete()
        self.assertFalse(self.existe(foto2.imagen))

    def test_limpiar_avisos(self):
        from django.core.management import call_command
        hace_mucho = timezone.now() - timedelta(days=120)
        eliminado, f1 = self.crear_con_foto(estado=Aviso.Estado.RETIRADO)
        moderado, f2 = self.crear_con_foto(estado=Aviso.Estado.RETIRADO, motivo_retiro="Estafa")
        vencido, f3 = self.crear_con_foto(vence_el=timezone.localdate() - timedelta(days=100))
        reciente, f4 = self.crear_con_foto(estado=Aviso.Estado.RETIRADO)
        activo, f5 = self.crear_con_foto()
        Aviso.objects.filter(pk__in=[eliminado.pk, moderado.pk]).update(actualizado=hace_mucho)

        call_command("limpiar_avisos", "--simular", stdout=__import__("io").StringIO())
        self.assertEqual(Aviso.objects.count(), 5)  # simular no borra nada

        with self.captureOnCommitCallbacks(execute=True):
            call_command("limpiar_avisos", stdout=__import__("io").StringIO())
        self.assertFalse(Aviso.objects.filter(pk=eliminado.pk).exists())   # lo borró su autor: se va
        self.assertTrue(Aviso.objects.filter(pk=moderado.pk).exists())     # moderado: queda el registro…
        self.assertFalse(moderado.fotos.exists())                          # …pero sin fotos
        self.assertFalse(vencido.fotos.exists())
        for foto in (f1, f2, f3):
            self.assertFalse(self.existe(foto.imagen))
        for foto in (f4, f5):  # recientes o activos: no se tocan
            self.assertTrue(self.existe(foto.imagen))

    def test_quitar_favorito_de_aviso_no_disponible(self):
        from .models import Favorito
        aviso, _ = self.crear_con_foto()
        otro, _ = self.crear_con_foto()
        self.client.force_login(self.ana)
        Favorito.objects.create(usuario=self.ana, aviso=aviso)
        Favorito.objects.create(usuario=self.ana, aviso=otro)
        Aviso.objects.filter(pk__in=[aviso.pk, otro.pk]).update(estado=Aviso.Estado.PAUSADO)
        # Quitar uno con el corazón sí se puede…
        self.client.post(reverse("avisos:favorito", args=[aviso.pk]))
        self.assertFalse(Favorito.objects.filter(aviso=aviso).exists())
        # …pero volver a guardarlo no, porque no está publicado.
        self.assertEqual(self.client.post(reverse("avisos:favorito", args=[aviso.pk])).status_code, 404)
        # Y el botón "Quitar de la lista" quita todos los no disponibles.
        self.assertContains(self.client.get(reverse("avisos:mis_favoritos")), "Quitar de la lista")
        self.client.post(reverse("avisos:limpiar_favoritos"))
        self.assertFalse(Favorito.objects.filter(usuario=self.ana).exists())

    def test_vista_previa_con_foto_y_boton_compartir(self):
        aviso, foto = self.crear_con_foto()
        r = self.client.get(aviso.get_absolute_url())
        self.assertContains(r, f'<meta property="og:image" content="http://testserver{foto.imagen.url}">', html=False)
        self.assertContains(r, "summary_large_image")
        self.assertContains(r, "data-compartir")
        self.assertContains(r, "https://wa.me/?text=")

    def test_sin_fuentes_de_google(self):
        r = self.client.get("/")
        self.assertNotContains(r, "fonts.googleapis.com")
        self.assertContains(r, "plus-jakarta-sans-latin-wght-normal.woff2")
