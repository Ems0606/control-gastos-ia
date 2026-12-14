"""Categorización de movimientos (RN-50 a RN-54).

En este bloque solo hay reglas del usuario; el bloque de categorización
añade las reglas generales y la IA, sin cambiar esta interfaz.
"""
import re

from app.servicios.movimientos import obtener_o_crear_categoria

CATEGORIA_POR_DEFECTO = "Otros"


def normalizar(texto: str) -> str:
    return " ".join(texto.lower().split())


def categorizar(db, usuario_id: int, descripcion: str):
    """Devuelve (categoria_id, origen, confianza, requiere_revision)."""
    d = normalizar(descripcion)
    reglas = db.execute(
        "SELECT palabra_clave, categoria_id FROM regla WHERE usuario_id = ? "
        "ORDER BY LENGTH(palabra_clave) DESC",
        (usuario_id,),
    ).fetchall()
    for r in reglas:
        if re.search(r"(?<!\w)" + re.escape(r["palabra_clave"]) + r"(?!\w)", d):
            return r["categoria_id"], "regla", 1.0, False
    categoria_id = obtener_o_crear_categoria(db, usuario_id, CATEGORIA_POR_DEFECTO)
    return categoria_id, "regla", None, True
