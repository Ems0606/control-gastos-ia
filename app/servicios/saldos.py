"""Saldo de una cuenta (RN-21, RN-22). Los montos van en centavos."""


def saldo_cuenta(db, usuario_id: int, cuenta_id: int, tipo: str, saldo_inicial: int) -> int:
    """Cuentas normales: saldo disponible. Tarjetas de crédito: deuda."""
    filas = db.execute(
        "SELECT tipo, SUM(monto) AS total FROM movimiento "
        "WHERE usuario_id = ? AND cuenta_id = ? AND eliminado = 0 GROUP BY tipo",
        (usuario_id, cuenta_id),
    ).fetchall()
    t = {f["tipo"]: f["total"] for f in filas}
    reembolsos = db.execute(
        "SELECT COALESCE(SUM(r.monto), 0) AS total FROM reembolso r "
        "JOIN movimiento m ON m.id = r.movimiento_id "
        "WHERE r.cuenta_id = ? AND m.usuario_id = ? AND m.eliminado = 0",
        (cuenta_id, usuario_id),
    ).fetchone()["total"]
    gastos = t.get("gasto", 0)
    ingresos = t.get("ingreso", 0)
    entradas = t.get("transferencia_entrada", 0)
    salidas = t.get("transferencia_salida", 0)
    if tipo == "credito":
        # deuda = deuda inicial + compras - pagos/ingresos recibidos - reembolsos + adelantos
        return saldo_inicial + gastos - entradas - ingresos - reembolsos + salidas
    return saldo_inicial + ingresos + entradas + reembolsos - gastos - salidas
