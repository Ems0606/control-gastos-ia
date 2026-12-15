"""Cálculos del panel y de los presupuestos. Usan siempre el gasto propio (RN-61).

Gasto propio = monto * mi_parte_pct / 100 redondeado (RN-60). Las transferencias no
cuentan (RN-72) y los reembolsos no son ingresos (RN-63).
"""
PROPIO_SQL = "((m.monto * m.mi_parte_pct + 50) / 100)"
SIN_CATEGORIA = "Sin categoría"

# Nota de seguridad (bandit B608): en las consultas de este archivo solo se interpolan dos constantes del
# propio módulo (PROPIO_SQL y la condición que devuelve _base). Ningún dato del usuario entra en el texto
# SQL: todos los valores (usuario, fechas, categoría) viajan como parámetros `?`. Por eso cada f-string
# lleva la marca de exclusión de bandit para B608, con esta justificación.


def _base(desde: str, hasta: str) -> tuple[str, list]:
    return ("m.usuario_id = ? AND m.eliminado = 0 AND m.fecha BETWEEN ? AND ?", [desde, hasta])


def totales(db, usuario_id: int, desde: str, hasta: str) -> dict:
    cond, args = _base(desde, hasta)
    fila = db.execute(
        f"SELECT COALESCE(SUM(CASE WHEN m.tipo='gasto' THEN {PROPIO_SQL} END), 0) AS propio, "  # nosec B608
        f"COALESCE(SUM(CASE WHEN m.tipo='gasto' THEN m.monto END), 0) AS bruto, "
        f"COALESCE(SUM(CASE WHEN m.tipo='ingreso' THEN m.monto END), 0) AS ingresos "
        f"FROM movimiento m WHERE {cond}", [usuario_id, *args]).fetchone()
    return {"gastos_propios": fila["propio"], "gastos_brutos": fila["bruto"], "ingresos": fila["ingresos"],
            "balance": fila["ingresos"] - fila["propio"]}


def por_categoria(db, usuario_id: int, desde: str, hasta: str) -> list[dict]:
    """Gasto propio por categoría de primer nivel (las subcategorías suman en su padre)."""
    cond, args = _base(desde, hasta)
    filas = db.execute(
        f"SELECT COALESCE(p.nombre, c.nombre, ?) AS nombre, SUM({PROPIO_SQL}) AS total, COUNT(*) AS movimientos "  # nosec B608
        f"FROM movimiento m LEFT JOIN categoria c ON c.id = m.categoria_id "
        f"LEFT JOIN categoria p ON p.id = c.padre_id WHERE {cond} AND m.tipo = 'gasto' "
        f"GROUP BY 1 ORDER BY total DESC, nombre", [SIN_CATEGORIA, usuario_id, *args]).fetchall()
    return [dict(f) for f in filas]


def por_dia(db, usuario_id: int, desde: str, hasta: str) -> list[dict]:
    cond, args = _base(desde, hasta)
    filas = db.execute(
        f"SELECT m.fecha, SUM({PROPIO_SQL}) AS total FROM movimiento m WHERE {cond} AND m.tipo = 'gasto' "  # nosec B608
        f"GROUP BY m.fecha ORDER BY m.fecha", [usuario_id, *args]).fetchall()
    return [dict(f) for f in filas]


def gasto_de_categoria(db, usuario_id: int, categoria_id: int, desde: str, hasta: str) -> int:
    """Gasto propio de una categoría y de sus subcategorías."""
    cond, args = _base(desde, hasta)
    return db.execute(
        f"SELECT COALESCE(SUM({PROPIO_SQL}), 0) AS t FROM movimiento m JOIN categoria c ON c.id = m.categoria_id "  # nosec B608
        f"WHERE {cond} AND m.tipo = 'gasto' AND (c.id = ? OR c.padre_id = ?)",
        [usuario_id, *args, categoria_id, categoria_id]).fetchone()["t"]


def estado_presupuesto(gastado: int, limite: int) -> tuple[float, str]:
    """RN-71: aviso desde 80 % y superado desde 100 %."""
    pct = round(gastado * 100 / limite, 1)
    if gastado >= limite:
        return pct, "superado"
    if gastado * 100 >= limite * 80:
        return pct, "cerca"
    return pct, "ok"
