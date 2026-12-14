"""Categorización de movimientos (RN-50 a RN-54).

Orden: 1) reglas del usuario (incluye correcciones), 2) reglas generales,
3) IA (Jev) solo si nada coincide. Con confianza baja o sin IA queda en
`Otros` pidiendo revisión.
"""
import re

from app.servicios import ia
from app.servicios.movimientos import obtener_o_crear_categoria

CATEGORIA_POR_DEFECTO = "Otros"
CATEGORIA_INGRESOS = "Ingresos"
UMBRAL_CONFIANZA = 0.70

# Reglas generales (RN-50 paso 3): palabra clave -> (categoría, subcategoría)
REGLAS_GENERALES = {
    "supermercado": ("Supermercado", None),
    "farmacia": ("Salud", None),
    "clinica": ("Salud", None),
    "clínica": ("Salud", None),
    "hospital": ("Salud", None),
    "netflix": ("Suscripciones", "Netflix"),
    "spotify": ("Suscripciones", "Spotify"),
    "uber": ("Transporte", "Uber"),
    "taxi": ("Transporte", "Taxi"),
    "metro": ("Transporte", "Metro"),
    "cine": ("Entretenimiento", "Cine"),
    "amazon": ("Compras en línea", "Amazon"),
    "restaurante": ("Comida", None),
    "cafe": ("Comida", None),
    "café": ("Comida", None),
    "almuerzo": ("Comida", None),
    "cena": ("Comida", None),
    "desayuno": ("Comida", None),
}


def normalizar(texto: str) -> str:
    return " ".join(texto.lower().split())


def _contiene(clave: str, texto: str) -> bool:
    return re.search(r"(?<!\w)" + re.escape(clave) + r"(?!\w)", texto) is not None


def catalogo_del_usuario(db, usuario_id: int) -> dict[str, str]:
    """Categorías de gasto de primer nivel del usuario, más el catálogo por defecto."""
    catalogo = dict(ia.CATALOGO_POR_DEFECTO)
    filas = db.execute(
        "SELECT nombre FROM categoria WHERE usuario_id = ? AND padre_id IS NULL AND tipo = 'gasto'",
        (usuario_id,),
    ).fetchall()
    for f in filas:
        catalogo.setdefault(f["nombre"], f["nombre"])
    return catalogo


def categorizar(db, usuario_id: int, descripcion: str, clasificador=None, tipo: str = "gasto"):
    """Devuelve (categoria_id, origen, confianza, requiere_revision).

    `clasificador` es opcional: sin él (o si falla) se sigue solo con reglas (RN-54).
    """
    if tipo == "ingreso":
        # Los ingresos no usan las reglas ni la IA de gastos: van a la categoría "Ingresos".
        return obtener_o_crear_categoria(db, usuario_id, CATEGORIA_INGRESOS, None, "ingreso"), "regla", 1.0, False
    d = normalizar(descripcion)
    reglas = db.execute(
        "SELECT palabra_clave, categoria_id FROM regla WHERE usuario_id = ? ORDER BY LENGTH(palabra_clave) DESC",
        (usuario_id,),
    ).fetchall()
    for r in reglas:
        if _contiene(r["palabra_clave"], d):
            return r["categoria_id"], "regla", 1.0, False
    for clave, (categoria, sub) in REGLAS_GENERALES.items():
        if _contiene(clave, d):
            cid = obtener_o_crear_categoria(db, usuario_id, sub, categoria) if sub else \
                obtener_o_crear_categoria(db, usuario_id, categoria)
            return cid, "regla", 1.0, False
    if clasificador is not None:
        resultado = clasificador.clasificar(descripcion, catalogo_del_usuario(db, usuario_id))
        if resultado is not None:
            categoria, confianza = resultado
            if confianza >= UMBRAL_CONFIANZA and categoria != CATEGORIA_POR_DEFECTO:
                return obtener_o_crear_categoria(db, usuario_id, categoria), "ia", confianza, False
            return obtener_o_crear_categoria(db, usuario_id, CATEGORIA_POR_DEFECTO), "ia", confianza, True
    return obtener_o_crear_categoria(db, usuario_id, CATEGORIA_POR_DEFECTO), "regla", None, True
