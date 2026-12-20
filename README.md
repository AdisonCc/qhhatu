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
| `apps/` | Módulos: `cuentas`, `avisos`, `favoritos`, `reportes` |
| `templates/` | Pantallas HTML |
| `static/` | CSS, imágenes y logo |
| `media/` | Fotos subidas por los usuarios (no se versiona) |
| `docs/` | Entregables del curso |

## Equipo

- Arohuillca Ccorisoncco Edison: líder del proyecto
- Arredondo Márquez Brandon Antony
- Tomaylla Huillca Josué
