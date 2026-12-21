from django.urls import path

from . import views

app_name = "avisos"

urlpatterns = [
    path("", views.listado, name="listado"),
    path("publicar/", views.publicar, name="publicar"),
    path("mis-avisos/", views.mis_avisos, name="mis_avisos"),
    path("favoritos/", views.mis_favoritos, name="mis_favoritos"),
    path("favoritos/limpiar/", views.limpiar_favoritos, name="limpiar_favoritos"),
    path("<int:pk>/favorito/", views.favorito, name="favorito"),
    path("<int:pk>/reportar/", views.reportar, name="reportar"),
    path("<int:pk>/editar/", views.editar, name="editar"),
    path("<int:pk>/<str:accion>/", views.cambiar_estado, name="cambiar_estado"),
    path("ver/<int:pk>/<slug:slug>/", views.detalle, name="detalle"),
    path("<slug:categoria>/", views.listado, name="categoria"),
]
