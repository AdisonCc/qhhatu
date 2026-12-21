"""
Asistente para poner en el .env las claves de los servicios externos, sin editar el archivo a mano.

    python manage.py configurar_servicios

Pregunta una por una (Enter = dejar como está):
  - correo de contacto y correo para avisos de errores,
  - Brevo (correos): clave API y remitente; comprueba la clave y puede mandar un correo de prueba,
  - Cloudflare Turnstile (anti-bots): clave del sitio y clave secreta; comprueba la secreta,
  - Google Search Console: código de verificación.

Las claves secretas no se ven al escribirlas ni se muestran después.
Al terminar, recarga la web (en PythonAnywhere: pestaña Web -> Reload).
"""
import getpass
import json
from email.utils import parseaddr
from urllib.error import HTTPError
from urllib.parse import urlencode
from urllib.request import Request, urlopen

from django.conf import settings
from django.core.management.base import BaseCommand, CommandError

from apps.core.antibots import URL_VERIFICAR

URL_CUENTA_BREVO = "https://api.brevo.com/v3/account"
URL_CORREO_BREVO = "https://api.brevo.com/v3/smtp/email"


def leer_env(ruta):
    """Devuelve las líneas del .env y un diccionario nombre -> valor."""
    lineas = ruta.read_text(encoding="utf-8").splitlines() if ruta.exists() else []
    valores = {}
    for linea in lineas:
        if "=" in linea and not linea.lstrip().startswith("#"):
            nombre, valor = linea.split("=", 1)
            valores[nombre.strip()] = valor.strip().strip('"').strip("'")
    return lineas, valores


def escribir_env(ruta, lineas, cambios):
    """Cambia o agrega variables, sin tocar el resto del archivo."""
    pendientes = dict(cambios)
    nuevas = []
    for linea in lineas:
        nombre = linea.split("=", 1)[0].strip() if "=" in linea and not linea.lstrip().startswith("#") else None
        if nombre in pendientes:
            nuevas.append(f"{nombre}={pendientes.pop(nombre)}")
        else:
            nuevas.append(linea)
    nuevas += [f"{nombre}={valor}" for nombre, valor in pendientes.items()]
    ruta.write_text("\n".join(nuevas) + "\n", encoding="utf-8")
    try:
        ruta.chmod(0o600)  # solo tu usuario puede leerlo
    except OSError:
        pass


def brevo_valida(clave):
    """True si Brevo acepta la clave; devuelve también el correo de la cuenta (o el motivo del error)."""
    peticion = Request(URL_CUENTA_BREVO, headers={"api-key": clave, "Accept": "application/json"})
    try:
        with urlopen(peticion, timeout=10) as r:
            return True, json.load(r).get("email", "")
    except HTTPError as error:
        return False, f"Brevo respondió {error.code}"
    except OSError as error:
        return False, f"sin conexión con Brevo ({error})"


def turnstile_secreta_valida(secreta):
    """Cloudflare responde 'invalid-input-secret' si la clave secreta está mal."""
    datos = urlencode({"secret": secreta, "response": "prueba"}).encode()
    try:
        with urlopen(Request(URL_VERIFICAR, data=datos), timeout=10) as r:
            errores = json.load(r).get("error-codes", [])
    except OSError as error:
        return None, f"sin conexión con Cloudflare ({error})"
    if "invalid-input-secret" in errores or "missing-input-secret" in errores:
        return False, "Cloudflare dice que la clave secreta no es válida"
    return True, ""


class Command(BaseCommand):
    help = "Pone en el .env las claves de Brevo, Cloudflare Turnstile y Google, y las comprueba."

    def add_arguments(self, parser):
        parser.add_argument("--sin-comprobar", action="store_true", help="No se conecta a Brevo ni a Cloudflare.")

    # --- Preguntas --------------------------------------------------------------
    def preguntar(self, texto, actual="", secreto=False):
        if secreto:
            muestra = " [ya hay una guardada, Enter = dejarla]" if actual else ""
            respuesta = getpass.getpass(f"{texto}{muestra}: ")
        else:
            muestra = f" [{actual}]" if actual else ""
            respuesta = input(f"{texto}{muestra}: ")
        return respuesta.strip() or actual

    def si_o_no(self, texto):
        return input(f"{texto} (s/n): ").strip().lower() in {"s", "si", "sí"}

    def titulo(self, texto):
        self.stdout.write("")
        self.stdout.write(self.style.MIGRATE_HEADING(texto))

    def bien(self, texto):
        self.stdout.write(self.style.SUCCESS(f"  ✓ {texto}"))

    def mal(self, texto):
        self.stdout.write(self.style.WARNING(f"  ✗ {texto}"))

    # --- Programa ---------------------------------------------------------------
    def handle(self, *args, sin_comprobar, **opciones):
        ruta = settings.BASE_DIR / ".env"
        if not ruta.exists():
            raise CommandError(f"No existe {ruta}. Primero crea el .env (ver docs/PUBLICAR-PYTHONANYWHERE.md).")
        lineas, actual = leer_env(ruta)
        cambios = {}
        comprobar = not sin_comprobar

        self.stdout.write("Asistente de QHHATU. Presiona Enter para dejar un valor como está.")
        self.stdout.write("Las claves secretas NO se ven mientras las escribes (es normal).")

        # 1. Correos de contacto
        self.titulo("1. Correos del proyecto")
        cambios["CORREO_CONTACTO"] = self.preguntar(
            "Correo público de contacto (aparece en Términos y Privacidad)", actual.get("CORREO_CONTACTO", ""))
        cambios["CORREO_ADMIN"] = self.preguntar(
            "Correo que recibe los avisos de errores del servidor", actual.get("CORREO_ADMIN", ""))

        # 2. Brevo
        self.titulo("2. Envío de correos (Brevo)")
        clave = self.preguntar("Clave API de Brevo (empieza con xkeysib-)", actual.get("BREVO_API_KEY", ""), secreto=True)
        if clave:
            remitente_actual = actual.get("DEFAULT_FROM_EMAIL", "")
            if remitente_actual.endswith(".local>") or remitente_actual.endswith(".local"):
                remitente_actual = ""
            remitente = self.preguntar("Correo remitente verificado en Brevo", parseaddr(remitente_actual)[1])
            if "@" not in remitente:
                self.mal("Ese remitente no parece un correo. No se activó Brevo.")
            else:
                valida, detalle = brevo_valida(clave) if comprobar else (True, "")
                if valida:
                    self.bien(f"Brevo aceptó la clave{f' (cuenta {detalle})' if detalle else ''}.")
                    cambios.update({
                        "EMAIL_BACKEND": "apps.core.correo.BrevoBackend",
                        "BREVO_API_KEY": clave,
                        "DEFAULT_FROM_EMAIL": f'"QHHATU <{remitente}>"',
                    })
                    if comprobar and self.si_o_no(f"¿Mando un correo de prueba a {remitente}?"):
                        self.correo_de_prueba(clave, remitente)
                else:
                    self.mal(f"La clave no funcionó: {detalle}. No se activó Brevo; revisa la clave y vuelve a intentarlo.")

        # 3. Turnstile
        self.titulo("3. Protección anti-bots (Cloudflare Turnstile)")
        sitio = self.preguntar("Site Key (clave del sitio, es pública)", actual.get("TURNSTILE_SITE_KEY", ""))
        secreta = self.preguntar("Secret Key (clave secreta)", actual.get("TURNSTILE_SECRET_KEY", ""), secreto=True)
        if sitio and secreta:
            valida, detalle = turnstile_secreta_valida(secreta) if comprobar else (True, "")
            if valida is False:
                self.mal(f"{detalle}. No se activó el anti-bots.")
            else:
                if valida is None:
                    self.mal(f"No se pudo comprobar ({detalle}), pero se guarda igual.")
                else:
                    self.bien("Cloudflare aceptó la clave secreta.")
                cambios.update({"TURNSTILE_SITE_KEY": sitio, "TURNSTILE_SECRET_KEY": secreta})
        elif sitio or secreta:
            self.mal("Faltó una de las dos claves. No se activó el anti-bots.")

        # 4. Google
        self.titulo("4. Google Search Console")
        codigo = self.preguntar('Código de verificación (solo lo que va dentro de content="...")',
                                actual.get("GOOGLE_VERIFICACION", ""))
        if 'content="' in codigo:
            codigo = codigo.split('content="', 1)[1].split('"', 1)[0]
        cambios["GOOGLE_VERIFICACION"] = codigo

        cambios = {k: v for k, v in cambios.items() if v != actual.get(k, "") or k not in actual}
        cambios = {k: v for k, v in cambios.items() if v or k in actual}
        if not cambios:
            self.stdout.write("\nNo hubo cambios.")
            return
        escribir_env(ruta, lineas, cambios)
        self.stdout.write("")
        self.bien("Guardado en el .env: " + ", ".join(sorted(cambios)))
        self.stdout.write(self.style.WARNING(
            "Ahora recarga la web para que tome los cambios (PythonAnywhere: pestaña Web -> botón Reload)."))

    def correo_de_prueba(self, clave, remitente):
        datos = {
            "sender": {"name": "QHHATU", "email": remitente},
            "to": [{"email": remitente}],
            "subject": "Prueba de QHHATU",
            "textContent": "Si lees esto, QHHATU ya puede enviar correos (por ejemplo, para recuperar contraseñas).",
        }
        peticion = Request(URL_CORREO_BREVO, data=json.dumps(datos).encode(),
                           headers={"api-key": clave, "Content-Type": "application/json", "Accept": "application/json"})
        try:
            with urlopen(peticion, timeout=10) as r:
                r.read()
            self.bien(f"Correo de prueba enviado a {remitente}. Revisa también la carpeta de spam.")
        except HTTPError as error:
            detalle = error.read().decode(errors="replace")[:200]
            self.mal(f"Brevo no envió el correo ({error.code}): {detalle}")
            self.mal("Suele pasar si el remitente todavía no está verificado en Brevo (Senders).")
        except OSError as error:
            self.mal(f"Sin conexión con Brevo: {error}")
