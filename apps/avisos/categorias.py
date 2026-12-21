"""
Las 4 categorías de QHHATU y lo que cambia en cada una.
Un solo lugar para nombres, íconos, fotos y textos del formulario.
"""

EMPLEOS = "empleos"
ALOJAMIENTOS = "alojamientos"
MARKETPLACE = "marketplace"
EVENTOS = "eventos"

CATEGORIAS = {
    EMPLEOS: {
        "nombre": "Empleos y prácticas",
        "singular": "empleo",
        "icono": "briefcase",
        "imagen": "img/categorias/empleos.webp",
        "texto": "Ofertas de trabajo, prácticas preprofesionales y trabajos por temporada.",
        "etiqueta_tipo": "Tipo de empleo",
        "tipos": [
            ("completo", "Tiempo completo"),
            ("medio", "Medio tiempo"),
            ("practicas", "Prácticas"),
            ("temporal", "Temporal o por obra"),
        ],
        "etiqueta_precio": "Sueldo mensual (S/)",
        "ayuda_precio": "Déjalo vacío si es a tratar.",
        "sin_precio": "Sueldo a tratar",
        "ejemplo_titulo": "Ej. Se busca cajero(a) para minimarket, medio tiempo",
    },
    ALOJAMIENTOS: {
        "nombre": "Alojamientos",
        "singular": "alojamiento",
        "icono": "home",
        "imagen": "img/categorias/alojamientos.webp",
        "texto": "Cuartos, minidepartamentos y casas en alquiler cerca de ti.",
        "etiqueta_tipo": "Tipo de inmueble",
        "tipos": [
            ("cuarto", "Cuarto"),
            ("minidepa", "Minidepartamento"),
            ("departamento", "Departamento"),
            ("casa", "Casa"),
        ],
        "etiqueta_precio": "Alquiler mensual (S/)",
        "ayuda_precio": "Déjalo vacío si es a tratar.",
        "sin_precio": "Precio a tratar",
        "ejemplo_titulo": "Ej. Cuarto amoblado con baño propio cerca a la UNAMBA",
    },
    MARKETPLACE: {
        "nombre": "Marketplace",
        "singular": "producto",
        "icono": "bag",
        "imagen": "img/categorias/marketplace.webp",
        "texto": "Compra y vende entre vecinos: tecnología, ropa, muebles y más.",
        "etiqueta_tipo": "Estado del producto",
        "tipos": [
            ("nuevo", "Nuevo"),
            ("como_nuevo", "Como nuevo"),
            ("usado", "Usado"),
        ],
        "etiqueta_precio": "Precio (S/)",
        "ayuda_precio": "Déjalo vacío si es a tratar.",
        "sin_precio": "Precio a tratar",
        "ejemplo_titulo": "Ej. Laptop Lenovo IdeaPad, 8 GB de RAM, poco uso",
    },
    EVENTOS: {
        "nombre": "Eventos",
        "singular": "evento",
        "icono": "calendar",
        "imagen": "img/categorias/eventos.webp",
        "texto": "Ferias, conciertos, talleres y fiestas costumbristas.",
        "etiqueta_tipo": "Tipo de evento",
        "tipos": [
            ("feria", "Feria"),
            ("concierto", "Concierto o fiesta"),
            ("taller", "Taller o curso"),
            ("costumbrista", "Costumbrista"),
            ("deportivo", "Deportivo"),
            ("otro", "Otro"),
        ],
        "etiqueta_precio": "Entrada (S/)",
        "ayuda_precio": "Déjalo vacío si la entrada es libre.",
        "sin_precio": "Entrada libre",
        "ejemplo_titulo": "Ej. Feria gastronómica por el aniversario de Andahuaylas",
    },
}

OPCIONES = [(slug, datos["nombre"]) for slug, datos in CATEGORIAS.items()]
TODOS_LOS_TIPOS = [t for datos in CATEGORIAS.values() for t in datos["tipos"]]


def lista():
    """Las categorías como lista, para recorrerlas en las plantillas."""
    return [{"slug": slug, **datos} for slug, datos in CATEGORIAS.items()]
