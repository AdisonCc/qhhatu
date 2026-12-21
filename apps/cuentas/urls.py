from django.urls import path

from . import views

app_name = "cuentas"

urlpatterns = [
    path("registro/", views.registro, name="registro"),
    path("ingresar/", views.IniciarSesionView.as_view(), name="login"),
    path("salir/", views.CerrarSesionView.as_view(), name="logout"),
    path("perfil/", views.perfil, name="perfil"),
    path("perfil/foto/", views.cambiar_foto, name="cambiar_foto"),
    path("perfil/foto/quitar/", views.quitar_foto, name="quitar_foto"),
    path("eliminar/", views.eliminar_cuenta, name="eliminar_cuenta"),
    path("clave/cambiar/", views.CambiarClaveView.as_view(), name="cambiar_clave"),
    path("clave/recuperar/", views.RecuperarClaveView.as_view(), name="recuperar"),
    path("clave/recuperar/enviado/", views.RecuperarEnviadoView.as_view(), name="recuperar_enviado"),
    path("clave/nueva/<uidb64>/<token>/", views.NuevaClaveView.as_view(), name="nueva_clave"),
    path("clave/recuperar/listo/", views.RecuperarListoView.as_view(), name="recuperar_listo"),
]
