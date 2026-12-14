"""Detección de anomalías (RN-90 a RN-92). Decide el código; la IA no crea ni borra alertas."""
from math import sqrt

from app.servicios.categorizacion import normalizar
from app.servicios.movimientos import propio

MIN_HISTORIAL = 5
DESVIACIONES = 3


def _inusual(db, usuario_id: int, m) -> tuple[str, float] | None:
    """RN-90: gasto propio > media + 3 desviaciones, con al menos 5 gastos previos en la categoría."""
    if m["categoria_id"] is None:
        return None
    previos = db.execute(
        "SELECT monto, mi_parte_pct FROM movimiento WHERE usuario_id = ? AND categoria_id = ? AND tipo = 'gasto' "
        "AND eliminado = 0 AND (fecha < ? OR (fecha = ? AND id < ?))",
        (usuario_id, m["categoria_id"], m["fecha"], m["fecha"], m["id"])).fetchall()
    if len(previos) < MIN_HISTORIAL:
        return None
    valores = [propio(p["monto"], p["mi_parte_pct"]) for p in previos]
    media = sum(valores) / len(valores)
    sigma = sqrt(sum((v - media) ** 2 for v in valores) / len(valores))
    actual = propio(m["monto"], m["mi_parte_pct"])
    umbral = media + DESVIACIONES * sigma
    if actual > umbral and actual > media:
        puntaje = (actual - media) / sigma if sigma else None  # sin variación previa no hay puntaje
        motivo = (f"Gasto de {actual / 100:.2f} en una categoría donde lo habitual es {media / 100:.2f} "
                  f"(límite esperado {umbral / 100:.2f}, según {len(valores)} gastos previos).")
        return motivo, (round(puntaje, 2) if puntaje is not None else None)
    return None


def _duplicado(db, usuario_id: int, m) -> tuple[str, None] | None:
    """RN-91: misma cuenta, monto, descripción y fecha que otro gasto (las fechas no traen hora)."""
    otros = db.execute(
        "SELECT id, descripcion FROM movimiento WHERE usuario_id = ? AND cuenta_id = ? AND monto = ? AND fecha = ? "
        "AND tipo = 'gasto' AND eliminado = 0 AND id < ?",
        (usuario_id, m["cuenta_id"], m["monto"], m["fecha"], m["id"])).fetchall()
    for o in otros:
        if normalizar(o["descripcion"]) == normalizar(m["descripcion"]):
            return (f"Mismo monto, cuenta, descripción y fecha que el movimiento #{o['id']}; podría ser un cobro duplicado.", None)
    return None


def reevaluar(db, usuario_id: int, movimiento_id: int) -> list[str]:
    """Tras editar un movimiento: quita sus alertas todavía 'nueva' y vuelve a evaluar."""
    db.execute("DELETE FROM alerta WHERE usuario_id = ? AND movimiento_id = ? AND estado = 'nueva'",
               (usuario_id, movimiento_id))
    return evaluar(db, usuario_id, movimiento_id)


def priorizar(db, usuario_id: int, movimiento_id: int, tipos: list[str], priorizador) -> None:
    """Pide a Jev la prioridad DESPUÉS de confirmar las alertas, para no llamar a la red con la base bloqueada.

    El texto del movimiento viaja solo como dato (RN-80) y la IA solo ordena (RN-93).
    """
    if priorizador is None or not tipos:
        return
    m = db.execute("SELECT descripcion, monto FROM movimiento WHERE id = ? AND usuario_id = ?",
                   (movimiento_id, usuario_id)).fetchone()
    for tipo in tipos:
        a = db.execute("SELECT motivo FROM alerta WHERE movimiento_id = ? AND tipo = ?", (movimiento_id, tipo)).fetchone()
        if m is None or a is None:
            continue
        p = priorizador.prioridad(f"{tipo}: {m['descripcion']} | monto {m['monto'] / 100:.2f} | {a['motivo']}")
        if p is not None:
            db.execute("UPDATE alerta SET prioridad = ? WHERE movimiento_id = ? AND tipo = ?", (p, movimiento_id, tipo))
            db.commit()


def evaluar(db, usuario_id: int, movimiento_id: int) -> list[str]:
    """Crea las alertas que correspondan a un gasto y devuelve sus tipos."""
    m = db.execute("SELECT * FROM movimiento WHERE id = ? AND usuario_id = ?", (movimiento_id, usuario_id)).fetchone()
    if m is None or m["tipo"] != "gasto" or m["eliminado"]:
        return []
    creadas = []
    for tipo, detector in (("inusual", _inusual), ("duplicado", _duplicado)):
        r = detector(db, usuario_id, m)
        if r:
            motivo, puntaje = r
            cur = db.execute(
                "INSERT OR IGNORE INTO alerta (usuario_id, movimiento_id, tipo, motivo, puntaje) VALUES (?,?,?,?,?)",
                (usuario_id, movimiento_id, tipo, motivo, puntaje))
            if cur.rowcount:
                creadas.append(tipo)
    return creadas
