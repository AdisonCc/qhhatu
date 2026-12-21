# QHHATU: análisis del proyecto y plan para lanzarlo

> **Documento histórico** (14/12/2026): análisis hecho al inicio, cuando existía el prototipo de bolt.new. El prototipo ya no forma parte del proyecto; QHHATU se construyó desde cero en Django siguiendo estas decisiones.

Fecha: 14/12/2026
Revisado: Entregable 01, Entregable 02 y el prototipo de bolt.new (`prototipo/project`).

---

## 1. Resumen

El prototipo es una buena **referencia**. Usa **React + TypeScript + Vite + Tailwind** con **Supabase** como base de datos y sistema de login. Ya tiene funcionando: registro e inicio de sesión, las 4 categorías (Trabajos, Alojamientos, Marketplace, Eventos), formularios, favoritos, perfil, filtro por ciudad, WhatsApp y mapa.

**No conviene empezar de cero.** Lo que falta es:

1. Corregir **contradicciones entre los documentos** y decidir qué entra en la versión 1.
2. Corregir **fallas de seguridad** en la base de datos.
3. Implementar lo que pide el Entregable 02 y aún no existe: **administrador, moderación, reportes y acceso de visitantes**.
4. Agregar lo que toda web pública necesita: **URLs propias, recuperación de contraseña, páginas legales, hosting y dominio**.

---

## 2. Decisiones que debe tomar el equipo (antes de programar)

> ✅ **Aprobado el 14/12/2026:** el equipo acepta las recomendaciones D1–D4, D6 y D7. **D5 cambió:** se usará **Python**, como dice la documentación (ver sección 7).

Los documentos se contradicen en estos puntos:

| # | Tema | Entregable 01 | Entregable 02 / Prototipo | Recomendación |
|---|------|---------------|---------------------------|---------------|
| D1 | **Marketplace** (compraventa) | Fuera del alcance | Incluido | Incluirlo, porque ya está hecho y la gente lo pidió en la elicitación. Actualizar el alcance del E01. |
| D2 | **Revisión antes de publicar** | Los avisos se revisan **antes** de difundirse | Se publican directo y el admin **retira** después | Decidir uno. Recomiendo: publicar directo + reportes + retiro por el admin. Es más simple, y la revisión previa puede activarse después con un campo `estado`. |
| D3 | **¿El visitante puede ver avisos?** | Sí | La sección 2.2 del E02 dice **no**, pero RF05, RN02 y RNF02 dicen **sí** | **Sí puede ver** (RN02). Corregir la sección 2.2 del E02. |
| D4 | **Reportes de publicaciones** | Incluido (alcance 9 y 10) | La Figura 8 dice "pendiente de definición" y no hay RF | Agregar un RF de **Reportar publicación** y un CU. Es clave contra las estafas. |
| D5 | **Tecnología** | Python + MySQL | React + TypeScript + Supabase (PostgreSQL) | **DECIDIDO: Python + Django + MySQL**, como dice el E01. El prototipo queda como referencia visual y funcional. |
| D6 | **Ciudades** | Abancay (y luego Andahuaylas) | Abancay y Andahuaylas desde el inicio | Ambas desde el inicio, porque ya está hecho. |
| D7 | **RF16 Mapa** | — | Validación: "¿Es correcto? No" | Usar un **enlace a Google Maps** (gratis, sin API key) en vez de un mapa incrustado. |

---

## 3. Problemas encontrados en el prototipo

### 🔴 Críticos (seguridad y requisitos)

| # | Problema | Dónde | Solución |
|---|----------|-------|----------|
| P1 | **Los visitantes no pueden ver ningún aviso.** Las políticas de la base de datos solo permiten leer a usuarios con sesión (`TO authenticated`). Incumple RF05, RN02 y RNF02. | `supabase/migrations/001` y `003` | Cambiar las políticas de lectura a `TO anon, authenticated` y mostrar solo avisos activos y no vencidos. |
| P2 | **No existe el rol de administrador** ni pantalla de moderación (RF11, CU16, CU17). | Todo el proyecto | Agregar `role` en `profiles` ('user' / 'admin'), políticas que lo respeten y un panel `/admin`. |
| P3 | **No existen los reportes.** | — | Crear la tabla `reports` y agregar un botón "Reportar" en el detalle del aviso y una bandeja en el panel admin. |
| P4 | **La migración 003 debilitó la seguridad.** Quitó las llaves foráneas y permite insertar avisos con `user_id` vacío (avisos "huérfanos" que nadie puede borrar). | `migrations/003_demo_constraints.sql` | Revertirla: `user_id NOT NULL`, restaurar las llaves foráneas y quitar `OR user_id IS NULL`. |
| P5 | **Las imágenes se guardan como texto Base64 dentro de la base de datos.** Cada foto ocupa cientos de KB por fila, lo que hace lentas las listas y llena rápido el plan gratuito. Incumple RNF01 (≤ 3 s). | `ImageUploader.tsx`, `ProfilePage.tsx`, `storage.ts` | En Django: `ImageField` (archivos en disco o almacenamiento externo), comprimir con Pillow y guardar solo la ruta. |
| P6 | **API key de Google Maps escrita en el código**, y no es de ustedes. | `src/utils/storage.ts` | Borrarla y usar solo el enlace de búsqueda de Google Maps (no necesita key). |
| P7 | **Los avisos vencidos se ocultan solo en el navegador.** Siguen siendo accesibles desde la API. | `JobsPage`, `RoomsPage`, etc. | Filtrar `expiration_date > now()` en la consulta y en la política de la base de datos. |
| P8 | **El perfil se crea desde el navegador después del registro.** Si se activa la confirmación por correo (necesaria al lanzar), no hay sesión y el insert falla: quedan usuarios sin perfil. | `AuthContext.tsx` | Crear el perfil con un **trigger** en la base de datos (`on auth.users insert`). |

### 🟠 Importantes (para que sea una web "de verdad")

| # | Problema | Solución |
|---|----------|----------|
| P9 | **No hay URLs.** La navegación es un `useState`, así que no se puede compartir un aviso por enlace (RN05 y RN08 hablan de "enlace directo"), el botón Atrás del navegador no funciona y Google no puede indexar. | En Django: URLs reales en `urls.py`, como `/`, `/empleos/`, `/empleos/15/`, `/perfil/` y `/admin/`. |
| P10 | **No hay recuperación de contraseña.** | Agregar "¿Olvidaste tu contraseña?" con `resetPasswordForEmail`. |
| P11 | **`ProfilePage.tsx` tiene 1 041 líneas.** Incumple RNF08 (código modular). | Dividirla en componentes: MisPublicaciones, MisFavoritos, EditarPerfil. |
| P12 | **Hay 4 tablas casi iguales** (jobs, rooms, marketplace_items, events) con código repetido. | Aceptable para la v1, pero hay que crear funciones compartidas para listar, borrar y filtrar. |
| P13 | **Faltan validaciones en la base de datos** (largo máximo de textos, formato del número de WhatsApp, precio ≥ 0). | Agregar `CHECK` en las migraciones, además de validar en los formularios. |
| P14 | **Se usa `confirm()` del navegador** para eliminar. | Funciona, pero conviene un modal propio (mejor en celulares). |
| P15 | **`is_featured` ("destacados de pago")** existe, pero los pagos están fuera del alcance. | Dejarlo sin usar o quitarlo. |
| P16 | **Faltan la búsqueda por palabra clave y el filtro por fecha** en algunos módulos (RF06). | Verificarlo módulo por módulo al probar. |
| P17 | **No hay manejo de errores global** (pantalla blanca si algo falla) **ni página 404**. | Agregar un Error Boundary y una ruta 404. |

### 🟡 Menores

- El nombre en `package.json` es `vite-react-typescript-starter`: cambiarlo a `qhhatu`.
- Unificar el nombre: el prototipo dice **"Qhatu"** y los documentos **"QHHATU"**.
- La carpeta `.bolt/` no sirve fuera de bolt.new y se puede borrar.
- No hay README (lo pide RNF08) ni pruebas automáticas.

✅ **Bien hecho:** `.env` ya está en `.gitignore`, RLS está activado en todas las tablas, cada usuario solo puede editar o borrar lo suyo y los favoritos no se duplican.

---

## 4. Lo que necesita una web para lanzarse al público

| Área | Qué falta | Herramienta (gratis para empezar) |
|------|-----------|-----------------------------------|
| Código y versiones | Repositorio, ramas, revisión entre compañeros | **Git + GitHub** |
| Hosting | Publicar la web (Django + MySQL) | **PythonAnywhere**, Railway o un VPS (se decide en la Fase 8) |
| Base de datos | MySQL de producción **separado** del de desarrollo | MySQL 8 (local en desarrollo, en el hosting en producción) |
| Dominio | Ej. `qhhatu.pe` o `qhhatu.com` | NIC.pe (.pe) u otro registrador, con costo anual |
| Correo | Confirmar cuenta y recuperar contraseña | Sistema de correo de Django + un SMTP (ej. Gmail para pruebas, Resend o Brevo en producción) |
| Anti-spam | Evitar registros falsos masivos | Captcha (Cloudflare Turnstile o hCaptcha) en el formulario de registro |
| **Legal (Perú)** | **Política de Privacidad** y **Términos y Condiciones**. La Ley N.° 29733 de Protección de Datos Personales aplica porque guardan nombre, teléfono y correo. | Páginas `/privacidad` y `/terminos` y una casilla "Acepto" en el registro. Consultar con el docente o un asesor si hay que inscribir el banco de datos ante la Autoridad Nacional de Protección de Datos Personales. |
| Aviso de responsabilidad | QHHATU no garantiza que los avisos sean legítimos (E01, fuera del alcance #5) | Texto visible en el detalle de cada aviso y en los Términos |
| SEO y compartir | Título y descripción por página, imagen al compartir en WhatsApp o Facebook, `sitemap.xml`, favicon | Plantillas de Django + etiquetas meta + `django.contrib.sitemaps` |
| Errores en producción | Enterarse cuando algo falla | Sentry (plan gratuito, tiene integración con Django) |
| Respaldos | No perder datos | Exportar la BD periódicamente (`mysqldump`, según lo que ofrezca el hosting) |
| Accesibilidad y móvil | RNF06: 360 px y 1 280 px sin scroll horizontal | Probar con DevTools y en celulares reales |

---

## 5. Plan paso a paso (Python + Django), lo hacemos juntos

Cada fase termina con algo funcionando y subido a GitHub. El prototipo de bolt.new **no se ejecuta**: lo usamos como **modelo** de pantallas, campos y flujos. Los problemas de la sección 3 nos dicen qué **no** repetir.

### Fase 0: Preparación (tú, ~1 hora)
1. Instalar **Python 3.14 estable** desde python.org y marcar **"Add python.exe to PATH"**. Ahora tienes 3.15 *rc*, una versión de prueba que Django todavía puede no soportar.
2. Instalar **MySQL Community Server 8** (dev.mysql.com) y anotar la contraseña de `root` **solo para ti**.
3. En VS Code, instalar las extensiones **Python** (Microsoft) y **Django** (Baptiste Darthenay).
4. Crear cuenta en **GitHub** (cada integrante con la suya).

### Fase 1: Proyecto Django + Git y GitHub
1. Crear la estructura: `QHAATU/` con `qhhatu/` (configuración), `apps/` y `docs/`.
2. Entorno virtual (`venv`), `requirements.txt`, `.gitignore` y `.env.example`.
3. `git init`, primer commit y repo **privado** en GitHub. Agregar a los compañeros.
4. README con instrucciones para ejecutar (RNF08).

### Fase 2: Modelos y base de datos
1. Apps separadas por módulo (RNF08): `cuentas`, `avisos`, `favoritos`, `reportes`, `moderacion`.
2. Modelos con lo aprendido del prototipo: dueño obligatorio (P4), estado activo/retirado (P2), fecha de vencimiento filtrada en el servidor (P7) y validaciones (P13).
3. Imágenes como **archivos** con `ImageField`, nunca Base64 (P5).
4. Conectar MySQL y correr las migraciones.

### Fase 3: Cuentas
1. Registro con nombre, teléfono, ciudad, correo y contraseña (RF02, RN01: correo único).
2. Iniciar y cerrar sesión, y recuperar la contraseña (RF03, RF04, P10).
3. Mi Perfil (RF10).

### Fase 4: Avisos (el núcleo)
1. Listado y detalle **público**, sin login (RF05, P1), con URLs reales como `/empleos/15/` (P9).
2. Búsqueda por palabra y filtros por ciudad, tipo y precio (RF06).
3. Crear, editar y eliminar los propios avisos con confirmación (RF07–RF09, RN04, RN05).
4. Mis publicaciones (RF12), eventos próximos y pasados (RF14), WhatsApp (RF15) y enlace al mapa (RF16).
5. Diseño con **Tailwind CSS** (el mismo estilo del prototipo), adaptable a móviles (RNF06).

### Fase 5: Favoritos, reportes y administración
1. Favoritos (RF13, RN06).
2. Botón "Reportar" (P3).
3. Panel de moderación: revisar, retirar y atender reportes (RF11, CU16, CU17). Django trae un **panel admin** que acelera esta parte.

### Fase 6: Listo para el público
1. Páginas de Privacidad y Términos, y casilla "Acepto" en el registro.
2. Correo real para recuperar la contraseña, y captcha en el registro.
3. Seguridad de Django en producción: `DEBUG=False`, `SECRET_KEY` secreta, HTTPS y `python manage.py check --deploy`.
4. SEO (título y descripción por página, imagen para compartir), página 404 y página 500.

### Fase 7: Pruebas
1. Pruebas automáticas con el sistema de tests de Django, sobre todo de permisos (RNF03).
2. Plan de pruebas según los RNF del E02 y prueba con 5 usuarios (RNF05).

### Fase 8: Lanzamiento
1. Elegir hosting con soporte para Python + MySQL, por ejemplo **PythonAnywhere** (tiene MySQL incluido), Railway o un VPS. Lo comparamos cuando lleguemos.
2. Conectar el dominio, crear el administrador y anunciarlo 🎉

---

## 6. Qué necesito de ti para empezar

1. Completar la **Fase 0** y avisarme. Puedo revisar desde aquí si quedó todo instalado.
2. Tu **usuario de GitHub**.
3. **Nunca** me escribas contraseñas en el chat: van en el archivo `.env`, que no se sube a GitHub.

---

## 7. Tecnología elegida (D5)

| Parte | Herramienta | Por qué |
|-------|-------------|---------|
| Lenguaje | **Python 3.14** | Lo define el E01 (sección 10.3) |
| Framework web | **Django 5.2 LTS** | Trae login, panel de administración, formularios, protección CSRF, migraciones y subida de archivos. Cubre RF02–RF04 y RF11 casi listos. |
| Base de datos | **MySQL 8** | Lo define el E01 |
| Interfaz | Plantillas de Django + **Tailwind CSS** | Se reutiliza el diseño del prototipo, y no hace falta React ni Node.js |
| Editor | **VS Code** | Ya está instalado |
| Versiones | **Git + GitHub** | Ya está instalado |

**Se descarta del prototipo:** React, TypeScript y Supabase. **Se reutiliza:** el diseño, las pantallas, los campos de cada formulario y los flujos.
