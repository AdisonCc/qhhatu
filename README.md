# QHHATU

Plataforma web para centralizar avisos locales de **empleo y prácticas, alojamientos, Marketplace y eventos** en Abancay y Andahuaylas (Apurímac, Perú).

Proyecto del curso Ingeniería de Software I, Universidad Nacional Micaela Bastidas de Apurímac.

## Tecnología

- Python 3.14
- Django 5.2 LTS
- MySQL 8
- Tailwind CSS

## Cómo ejecutarlo en tu PC

1. **Clonar el repositorio** y entrar a la carpeta.
2. **Crear y activar el entorno virtual:**
   ```powershell
   py -3.14 -m venv .venv
   .\.venv\Scripts\Activate.ps1
   pip install -r requirements.txt
   ```
3. **Crear la base de datos en MySQL:**
   ```sql
   CREATE DATABASE qhhatu CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;
   CREATE USER 'qhhatu_user'@'localhost' IDENTIFIED BY 'tu_clave';
   GRANT ALL PRIVILEGES ON qhhatu.* TO 'qhhatu_user'@'localhost';
   GRANT ALL PRIVILEGES ON test_qhhatu.* TO 'qhhatu_user'@'localhost';
   ```
4. **Configurar los secretos:** copiar `.env.example` como `.env` y completar los valores.
5. **Crear las tablas y un administrador:**
   ```powershell
   python manage.py migrate
   python manage.py createsuperuser
   ```
6. **Encender el servidor:**
   ```powershell
   python manage.py runserver
   ```
   Abrir http://127.0.0.1:8000/

## Estructura

| Carpeta | Contenido |
|---|---|
| `qhhatu/` | Configuración del proyecto |
| `apps/` | Módulos: `core` (portada y páginas legales), `cuentas` (registro y perfil), `avisos` (avisos, favoritos, reportes y moderación) |
| `templates/` | Pantallas HTML |
| `static/` | CSS compilado, JavaScript, fuente, imágenes y logo |
| `tailwind/` | CSS fuente (se compila con `npm run css`) |
| `media/` | Fotos subidas por los usuarios (no se versiona) |
| `docs/` | Entregables del curso, análisis inicial y logo en alta resolución |

## Equipo

- Arohuillca Ccorisoncco Edison: líder del proyecto
- Arredondo Márquez Brandon Antony
- Tomaylla Huillca Josué

## Estilos (CSS)

El diseño usa Tailwind CSS compilado a `static/css/qhhatu.css` (ese archivo sí se sube a GitHub, así el servidor no necesita Node.js).
Si cambias clases en las plantillas, vuelve a compilarlo (necesitas Node.js):

```powershell
npm install
npm run css
```

Mientras editas, `npm run css:vigilar` lo recompila solo cada vez que guardas.

## Antes de publicar (producción)

**Guía completa paso a paso para PythonAnywhere: [docs/PUBLICAR-PYTHONANYWHERE.md](docs/PUBLICAR-PYTHONANYWHERE.md).**

Resumen. En el `.env` del servidor (ver `.env.example`):

- `DEBUG=False` y `ENTORNO=produccion` (HTTPS obligatorio y cookies seguras).
- `ALLOWED_HOSTS` y `CSRF_TRUSTED_ORIGINS` con tu dominio.
- `ADMIN_URL` con una dirección difícil de adivinar.
- `EMAIL_BACKEND=apps.core.correo.BrevoBackend` y `BREVO_API_KEY` para enviar correos de verdad.
- `DB_MOTOR`: `mysql` (por defecto) o `sqlite` (solo para la prueba gratis en PythonAnywhere).
- `IP_CABECERA=HTTP_X_REAL_IP` en PythonAnywhere.
- `TURNSTILE_SITE_KEY` y `TURNSTILE_SECRET_KEY` (Cloudflare Turnstile) para la protección anti-bots.
- `CORREO_CONTACTO` (aparece en Términos y Privacidad).

Luego:

```powershell
python manage.py migrate
python manage.py collectstatic
python manage.py check --deploy
```

## Moderación

Los superusuarios y las personas del grupo **Moderadores** ven el panel en `/moderacion/`.

## Limpieza automática de fotos

Las fotos de avisos eliminados o vencidos hace más de 90 días se borran con:

```
python manage.py limpiar_avisos --simular   # solo muestra lo que borraría
python manage.py limpiar_avisos
```

En el servidor se programa para que corra una vez al día (ver la guía de publicación, paso 9).
Al borrar avisos o usuarios (desde la web o desde el panel de administración) sus fotos se borran solas.
