"""
Búsqueda que ignora tildes y mayúsculas en cualquier base de datos.

Cada aviso guarda una copia de su título y descripción "normalizada" (sin tildes y en
minúsculas). Se busca en esa copia, así "telefono" encuentra "Teléfono" tanto en MySQL
como en SQLite.
"""
import unicodedata


def normalizar(texto):
    sin_tildes = unicodedata.normalize("NFKD", texto or "")
    sin_tildes = "".join(c for c in sin_tildes if not unicodedata.combining(c))
    return sin_tildes.casefold()
