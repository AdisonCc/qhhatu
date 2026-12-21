from django.conf import settings
from django.conf.urls.static import static
from django.contrib import admin
from django.urls import include, path

admin.site.site_header = "Administración de QHHATU"
admin.site.site_title = "QHHATU"
admin.site.index_title = "Panel de administración"

urlpatterns = [
    path("admin/", admin.site.urls),
    path("cuentas/", include("apps.cuentas.urls")),
    path("avisos/", include("apps.avisos.urls")),
    path("moderacion/", include("apps.avisos.moderacion")),
    path("", include("apps.core.urls")),
]

# En tu PC, Django sirve las fotos subidas. En producción lo hace el servidor web.
if settings.DEBUG:
    urlpatterns += static(settings.MEDIA_URL, document_root=settings.MEDIA_ROOT)
