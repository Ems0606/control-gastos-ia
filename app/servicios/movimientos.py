"""Lógica compartida de movimientos: categorías, gasto propio y reembolsos (RN-60 a RN-64)."""
import re
from datetime import date

from fastapi import HTTPException


def validar_fecha(texto: str | None) -> str:
    if texto is None or texto == "":
        return date.today().isoformat()
    if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", texto):
        raise HTTPException(400, "La fecha debe tener el formato AAAA-MM-DD")
    try:
        date.fromisoformat(texto)
    except ValueError:
        raise HTTPException(400, "Fecha inválida") from None
    return texto


def propio(monto: int, mi_parte_pct: int) -> int:
    """Gasto propio redondeado al centavo (mitad hacia arriba). RN-60."""
    return (monto * mi_parte_pct + 50) // 100


def obtener_o_crear_categoria(db, usuario_id: int, nombre: str, padre: str | None = None, tipo: str = "gasto") -> int:
    nombre = nombre.strip()
    if not nombre:
        raise HTTPException(400, "La categoría no puede estar vacía")
    padre_id = None
    if padre and padre.strip():
        padre_id = obtener_o_crear_categoria(db, usuario_id, padre, None, tipo)
    fila = db.execute(
        "SELECT id FROM categoria WHERE usuario_id = ? AND nombre = ? AND COALESCE(padre_id, 0) = COALESCE(?, 0)",
        (usuario_id, nombre, padre_id),
    ).fetchone()
    if fila:
        return fila["id"]
    cur = db.execute(
        "INSERT INTO categoria (usuario_id, nombre, padre_id, tipo) VALUES (?, ?, ?, ?)",
        (usuario_id, nombre, padre_id, tipo),
    )
    return cur.lastrowid


def recibido(db, movimiento_id: int) -> int:
    return db.execute(
        "SELECT COALESCE(SUM(monto), 0) AS t FROM reembolso WHERE movimiento_id = ?", (movimiento_id,)
    ).fetchone()["t"]


def por_cobrar(db, fila) -> int:
    """RN-62: parte de los demás menos lo recibido, solo si el gasto es reembolsable."""
    if not fila["reembolsable"] or fila["tipo"] != "gasto":
        return 0
    otros = fila["monto"] - propio(fila["monto"], fila["mi_parte_pct"])
    return max(otros - recibido(db, fila["id"]), 0)


def estado_reembolso(db, fila) -> str:
    """RN-64."""
    if not fila["reembolsable"] or fila["tipo"] != "gasto":
        return "ninguno"
    pendiente = por_cobrar(db, fila)
    if pendiente == 0:
        return "recuperado"
    return "parcial" if recibido(db, fila["id"]) > 0 else "pendiente"


def nombre_categoria(db, categoria_id):
    if categoria_id is None:
        return None, None
    c = db.execute("SELECT nombre, padre_id FROM categoria WHERE id = ?", (categoria_id,)).fetchone()
    if c is None:
        return None, None
    if c["padre_id"]:
        p = db.execute("SELECT nombre FROM categoria WHERE id = ?", (c["padre_id"],)).fetchone()
        return p["nombre"], c["nombre"]
    return c["nombre"], None


def salida(db, fila) -> dict:
    cat, sub = nombre_categoria(db, fila["categoria_id"])
    es_gasto = fila["tipo"] == "gasto"
    return {
        "id": fila["id"],
        "cuenta_id": fila["cuenta_id"],
        "fecha": fila["fecha"],
        "monto": fila["monto"],
        "tipo": fila["tipo"],
        "descripcion": fila["descripcion"],
        "nota": fila["nota"],
        "categoria": cat,
        "subcategoria": sub,
        "origen_categoria": fila["origen_categoria"],
        "confianza": fila["confianza"],
        "requiere_revision": bool(fila["requiere_revision"]),
        "mi_parte_pct": fila["mi_parte_pct"],
        "reembolsable": bool(fila["reembolsable"]),
        "propio": propio(fila["monto"], fila["mi_parte_pct"]) if es_gasto else None,
        "por_cobrar": por_cobrar(db, fila),
        "estado_reembolso": estado_reembolso(db, fila),
        "grupo_transferencia": fila["grupo_transferencia"],
    }


def cuenta_del_usuario(db, usuario_id: int, cuenta_id: int):
    c = db.execute("SELECT id, nombre FROM cuenta WHERE id = ? AND usuario_id = ?", (cuenta_id, usuario_id)).fetchone()
    if c is None:
        raise HTTPException(404, "Cuenta no encontrada")
    return c


def movimiento_del_usuario(db, usuario_id: int, movimiento_id: int):
    m = db.execute(
        "SELECT * FROM movimiento WHERE id = ? AND usuario_id = ? AND eliminado = 0", (movimiento_id, usuario_id)
    ).fetchone()
    if m is None:
        raise HTTPException(404, "Movimiento no encontrado")
    return m
