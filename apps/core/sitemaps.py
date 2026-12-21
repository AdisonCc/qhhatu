"""Mapa del sitio para Google (sitemap.xml)."""
from django.contrib.sitemaps import Sitemap
from django.urls import reverse

from apps.avisos import categorias
from apps.avisos.models import Aviso


class PaginasSitemap(Sitemap):
    changefreq = "daily"

    def items(self):
        return ["core:inicio", "avisos:listado"] + [("avisos:categoria", c) for c in categorias.CATEGORIAS] + [
            "core:terminos", "core:privacidad",
        ]

    def location(self, item):
        return reverse(item[0], args=[item[1]]) if isinstance(item, tuple) else reverse(item)


class AvisosSitemap(Sitemap):
    changefreq = "weekly"
    limit = 5000

    def items(self):
        return Aviso.objects.publicos().order_by("-actualizado")

    def lastmod(self, aviso):
        return aviso.actualizado
