# Publicar QHHATU en PythonAnywhere

Guía paso a paso. Primero se publica **gratis** para probar con un grupo pequeño. Cuando se lance de verdad, se pasa al plan de pago con MySQL (paso 13).

> **Regla de oro:** las contraseñas y claves se escriben **solo** en PythonAnywhere (en el archivo `.env` del servidor o en sus pantallas). Nunca en GitHub, nunca en el chat.

Datos verificados en la ayuda oficial de PythonAnywhere el 21/12/2026.

---

## 0. Los dos planes

| | **Gratis (para la prueba)** | Developer: 10 dólares al mes (para el lanzamiento) |
|---|---|---|
| Base de datos | **SQLite** (las cuentas gratis nuevas no tienen MySQL) | MySQL |
| Dirección | `tuusuario.pythonanywhere.com` con HTTPS | También un dominio propio con HTTPS gratis |
| Correos (Brevo) y anti-bots (Cloudflare) | Sí, porque los dos están en la lista de sitios permitidos | Sí |
| Limpieza diaria automática | No (se corre a mano, paso 10) | Sí |
| Disco | 512 MB | 5 GB |
| ¿Se apaga solo? | **Sí: cada mes hay que renovarlo con un clic** (paso 10) | No |

**¿Por qué SQLite en la prueba?** Es una base de datos guardada en un solo archivo y viene con Python. QHHATU sigue siendo un proyecto con MySQL: en tu PC y en el lanzamiento se usa MySQL. Se cambia con una sola línea del `.env` (`DB_MOTOR`).

---

## 1. Crear la cuenta gratis

1. Entra a https://www.pythonanywhere.com → **Pricing & signup** → **Create a Beginner account**. No pide tarjeta.
2. **El nombre de usuario aparece en la dirección** (`tuusuario.pythonanywhere.com`), así que elige uno serio, por ejemplo `qhhatu`.
3. Confirma tu correo.
4. En **Account → System image**, comprueba que esté la imagen más nueva (**innit**, con Python 3.13).

> QHHATU se programó con Python 3.14, pero PythonAnywhere llega hasta 3.13. Ya se comprobó que el código y todos los paquetes funcionan con 3.13.

En toda la guía, cambia **`TU_USUARIO`** por tu nombre de usuario.

## 2. Bajar el proyecto desde GitHub

Abre **Consoles → Bash** y escribe:

```bash
git clone https://github.com/AdisonCc/qhhatu.git ~/QHAATU
cd ~/QHAATU
```

Si el repositorio es **privado**, GitHub te pedirá tu usuario y un *token* (no tu contraseña). Créalo en GitHub → Settings → Developer settings → Personal access tokens. Otra opción es ponerlo público, porque no tiene secretos.

## 3. Instalar Python y los paquetes

En la misma consola:

```bash
mkvirtualenv --python=python3.13 qhhatu
pip install -r requirements.txt
```

La próxima vez que abras una consola, actívalo con `workon qhhatu`.

## 4. Crear las claves de los servicios gratis

**Correos: Brevo** (300 correos al día gratis)
1. Crea una cuenta en https://www.brevo.com.
2. Ve a **Senders, domains & dedicated IPs → Senders** y agrega el correo que enviará los mensajes, por ejemplo un Gmail del proyecto. Brevo te manda un correo para verificarlo.
3. Ve a **SMTP & API → API keys → Generate a new API key**. Copia la clave; solo se muestra una vez.

**Anti-bots: Cloudflare Turnstile**
1. Entra a https://dash.cloudflare.com (cuenta gratis) → **Turnstile → Add widget**.
2. En *Hostname* agrega `TU_USUARIO.pythonanywhere.com`. Modo: **Managed**.
3. Copia la **Site Key** y la **Secret Key**.

## 5. Crear el archivo `.env` del servidor

En la consola Bash, genera una clave secreta nueva (no uses la de tu PC):

```bash
python -c "from django.core.management.utils import get_random_secret_key as g; print(g())"
```

Copia el resultado. Luego crea el archivo:

```bash
cp .env.example .env
nano .env
```

Borra lo que tenga y déjalo así, con tus datos:

```ini
SECRET_KEY=la-clave-que-generaste
DEBUG=False
ENTORNO=produccion
ALLOWED_HOSTS=TU_USUARIO.pythonanywhere.com
CSRF_TRUSTED_ORIGINS=https://TU_USUARIO.pythonanywhere.com
ADMIN_URL=una-direccion-dificil-7k2p/
IP_CABECERA=HTTP_X_REAL_IP
REDIRIGIR_HTTPS=True
HSTS_SEGUNDOS=3600

DB_MOTOR=sqlite
DB_ARCHIVO=qhhatu.sqlite3

EMAIL_BACKEND=apps.core.correo.BrevoBackend
BREVO_API_KEY=la-clave-api-de-brevo
DEFAULT_FROM_EMAIL=QHHATU <el-correo-que-verificaste-en-brevo>
CORREO_CONTACTO=el-correo-de-contacto-del-proyecto
CORREO_ADMIN=tu-correo-para-recibir-avisos-de-errores

TURNSTILE_SITE_KEY=la-site-key-de-cloudflare
TURNSTILE_SECRET_KEY=la-secret-key-de-cloudflare
```

Para guardar en `nano`: **Ctrl+O**, Enter y luego **Ctrl+X** para salir.

- **`ADMIN_URL`:** el panel de administración quedará en esa dirección. Invéntala y que termine en `/`.
- **`CORREO_CONTACTO`** aparece en los Términos y la Política de Privacidad.

### Forma fácil: el asistente

Cuando ya tengas las claves de Brevo y Cloudflare (paso 4), en vez de editar el `.env` a mano puedes usar:

```bash
workon qhhatu
cd ~/QHAATU
python manage.py configurar_servicios
```

Te pregunta una por una: el correo de contacto, la clave de Brevo, el remitente, las dos claves de Cloudflare y el código de Google. **Las claves secretas no se ven mientras las escribes.** Comprueba con Brevo y con Cloudflare que funcionen, y solo guarda las que funcionan. También puede mandarte un correo de prueba. Si dejas algo en blanco, se queda como estaba. Al terminar, en la pestaña **Web**, haz clic en **Reload**.

## 6. Preparar Django

```bash
python manage.py migrate
python manage.py createsuperuser
python manage.py collectstatic --noinput
python manage.py check --deploy
```

- `migrate` crea la base de datos (el archivo `qhhatu.sqlite3`) con todas las tablas y las ciudades.
- `createsuperuser` crea tu cuenta de administrador. Te pide la contraseña ahí mismo, en la consola.
- `check --deploy` revisa la configuración. Si sale **qhhatu.W00x**, lee el mensaje: indica qué falta en el `.env`.

## 7. Crear la aplicación web

En la pestaña **Web**:

1. **Add a new web app** → **Next** → **Manual configuration** (no elijas "Django") → **Python 3.13**.
2. Sección **Virtualenv**: escribe `/home/TU_USUARIO/.virtualenvs/qhhatu`.
3. Sección **Code**:
   - *Source code*: `/home/TU_USUARIO/QHAATU`
   - Abre el enlace del **WSGI configuration file**, borra todo y pega el contenido de [`docs/pythonanywhere_wsgi.py`](pythonanywhere_wsgi.py), cambiando `TU_USUARIO`. Guarda.
4. Sección **Static files**: agrega estas dos filas:

| URL | Directory |
|---|---|
| `/static/` | `/home/TU_USUARIO/QHAATU/staticfiles` |
| `/media/` | `/home/TU_USUARIO/QHAATU/media` |

5. Sección **Security**: activa **Force HTTPS**.
6. Arriba, botón verde **Reload**.

Abre `https://TU_USUARIO.pythonanywhere.com`. Debe verse QHHATU.

> **Si sale "demasiadas redirecciones":** en el `.env` cambia `REDIRIGIR_HTTPS=False` y vuelve a hacer clic en **Reload**. Con *Force HTTPS* activado, PythonAnywhere ya se encarga de eso.

## 8. Probar que todo funciona

Prueba en el sitio publicado, desde tu celular y desde la PC:

- [ ] La portada, las 4 categorías y la búsqueda (prueba palabras sin tildes).
- [ ] Crear una cuenta (debe aparecer el control anti-bots de Cloudflare).
- [ ] Publicar un aviso con fotos y verlo.
- [ ] Cambiar la foto de perfil.
- [ ] Cerrar sesión, ir a "¿Olvidaste tu contraseña?" y comprobar que **llega el correo** (revisa también la carpeta de spam).
- [ ] Entrar al panel en `https://TU_USUARIO.pythonanywhere.com/una-direccion-dificil-7k2p/`.
- [ ] Reportar un aviso y retirarlo desde Moderación.

Si algo falla, en la pestaña **Web** están los registros **Error log** y **Server log**.

## 9. Invitar al grupo de prueba

Comparte el enlace `https://TU_USUARIO.pythonanywhere.com`. Pídeles que te cuenten qué no entendieron o qué falló, con captura de pantalla.

Para dar a alguien permiso de **moderar**: en el panel de administración → *Usuarios* → elige a la persona → *Grupos* → **Moderadores** → Guardar.

## 9b. Que Google encuentre QHHATU

Google tarda días o semanas en encontrar un sitio nuevo por su cuenta. Para acelerarlo (gratis):

1. Entra a https://search.google.com/search-console con tu cuenta de Google.
2. **Agregar propiedad** → **Prefijo de la URL** → `https://TU_USUARIO.pythonanywhere.com/`.
3. Elige el método **Etiqueta HTML**. Copia solo el código que está dentro de `content="..."`.
4. En el `.env` del servidor: `GOOGLE_VERIFICACION=ese-codigo`, y en la pestaña **Web**, **Reload**.
5. En Search Console, haz clic en **Verificar**.
6. Ve a **Sitemaps**, escribe `sitemap.xml` y haz clic en **Enviar**.

La portada ya está preparada para buscadores: su título empieza con **QHHATU** y le dice a Google que ese es el nombre del sitio. Mientras más gente comparta el enlace, antes aparece al buscar "QHHATU".

## 10. Mantenimiento del plan gratis (una vez al mes)

1. **Renovar:** en la pestaña **Web**, botón **Run until 1 month from today**. PythonAnywhere te avisa por correo antes de que venza. **Si no lo renuevas, la página se apaga** (los datos no se pierden, pero nadie la puede ver).
2. **Limpieza:** en una consola Bash:

```bash
workon qhhatu
cd ~/QHAATU
python manage.py limpiar_avisos
```

3. **Copia de seguridad:** en la misma consola:

```bash
mkdir -p ~/copias
cp qhhatu.sqlite3 ~/copias/qhhatu-$(date +%F).sqlite3
```

Descarga esa copia desde la pestaña **Files** y guárdala en un lugar seguro, porque tiene datos personales de los usuarios.

## 11. Publicar cambios después

En tu PC, guarda y sube los cambios a GitHub (`git add -A`, `git commit`, `git push`). Luego, en la consola Bash de PythonAnywhere:

```bash
workon qhhatu
cd ~/QHAATU
git pull
pip install -r requirements.txt
python manage.py migrate
python manage.py collectstatic --noinput
```

Y en la pestaña **Web**, **Reload**.

> Si cambiaste estilos, recuerda correr `npm run css` en tu PC **antes** del commit. El servidor no compila el CSS.

## 12. Si el espacio se acaba

El plan gratis tiene 512 MB. Para ver cuánto usas, en Bash:

```bash
du -sh ~/QHAATU/media ~/QHAATU/qhhatu.sqlite3 ~/.virtualenvs
```

Las fotos se comprimen a WebP, así que alcanza para cientos de avisos. Si se llena, toca pasar al plan Developer (paso 13).

---

## 13. Lanzamiento real: pasar al plan Developer con MySQL

Cuando la prueba termine y quieran lanzarlo para todos:

1. **Account** → contratar **Developer** (10 dólares al mes, se puede cancelar).
2. **Databases**: crea una contraseña de MySQL y una base `qhhatu` (se llamará `TU_USUARIO$qhhatu`). Anota el *Database host*. Abre su consola MySQL y cambia el juego de caracteres (antes de crear las tablas):

```sql
ALTER DATABASE `TU_USUARIO$qhhatu` CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
```

3. **Guardar los datos de la prueba** (si quieren conservar usuarios y avisos). En Bash:

```bash
workon qhhatu
cd ~/QHAATU
python manage.py dumpdata --natural-foreign --natural-primary -e contenttypes -e auth.permission -e sessions -e axes -e admin.logentry --indent 2 > ~/datos-prueba.json
```

4. En el `.env`, cambia la base de datos:

```ini
DB_MOTOR=mysql
DB_NAME=TU_USUARIO$qhhatu
DB_USER=TU_USUARIO
DB_PASSWORD=la-contraseña-de-mysql
DB_HOST=el-database-host
DB_PORT=3306
DB_TEST_NAME=TU_USUARIO$test_qhhatu
```

5. Crear las tablas en MySQL y, si guardaste los datos, cargarlos:

```bash
python manage.py migrate
python manage.py loaddata ~/datos-prueba.json
```

   Si no guardaste datos, en vez de `loaddata` crea el administrador con `python manage.py createsuperuser`.

6. **Tasks**: crea una tarea **diaria** (por ejemplo 08:00 UTC = 03:00 en Perú):

```bash
cd /home/TU_USUARIO/QHAATU && /home/TU_USUARIO/.virtualenvs/qhhatu/bin/python manage.py limpiar_avisos
```

7. **Web** → **Reload**, y repite las pruebas del paso 8.

### Dominio propio (opcional)

1. Compra el dominio. Para `.pe` se compra en https://punto.pe o en un registrador autorizado.
2. En **Web**, agrega la web app para `www.tudominio.pe`. PythonAnywhere te mostrará un **CNAME** del tipo `webapp-XXXX.pythonanywhere.com`.
3. En el panel de tu dominio, crea un registro **CNAME**: `www` → `webapp-XXXX.pythonanywhere.com`.
4. Cuando funcione, en **Web → Security → HTTPS certificate**, elige **Auto-renewed Let's Encrypt certificate**. Es gratis y se renueva solo.
5. En el `.env`:

```ini
ALLOWED_HOSTS=www.tudominio.pe,TU_USUARIO.pythonanywhere.com
CSRF_TRUSTED_ORIGINS=https://www.tudominio.pe,https://TU_USUARIO.pythonanywhere.com
```

6. Agrega el dominio en Cloudflare Turnstile y, en Brevo, verifica el dominio para enviar desde `no-responder@tudominio.pe`.
7. **Reload**.

> El dominio sin `www` (`tudominio.pe`) no puede apuntar por CNAME. Usa la opción de "redirección" de tu registrador hacia `https://www.tudominio.pe`.

Cuando todo funcione con HTTPS por unas semanas, sube `HSTS_SEGUNDOS=31536000` en el `.env`.

### Copias de seguridad con MySQL

Una vez por semana, en Bash:

```bash
mysqldump -u TU_USUARIO -h el-database-host --no-tablespaces 'TU_USUARIO$qhhatu' > ~/copias/qhhatu-$(date +%F).sql
```

Te pedirá la contraseña de MySQL. Descarga el archivo y guárdalo en un lugar seguro. Haz lo mismo con la carpeta `media/` (fotos).
