def _mov(db, usuario_id, cuenta_id, tipo, monto, fecha="2026-12-01"):
    db.execute(
        "INSERT INTO movimiento (usuario_id, cuenta_id, fecha, monto, tipo, descripcion) VALUES (?,?,?,?,?,'x')",
        (usuario_id, cuenta_id, fecha, monto, tipo),
    )
    db.commit()


def _crear(cliente, auth, nombre, tipo, saldo=0):
    r = cliente.post("/cuentas", json={"nombre": nombre, "tipo": tipo, "saldo_inicial": saldo}, headers=auth)
    assert r.status_code == 201, r.text
    return r.json()


def test_crear_cuenta_con_tipo_valido(cliente, auth):
    c = _crear(cliente, auth, "Efectivo", "efectivo", "10.50")
    assert c["saldo"] == 1050  # AC02.1
    r = cliente.post("/cuentas", json={"nombre": "X", "tipo": "cripto"}, headers=auth)
    assert r.status_code == 400


def test_nombre_obligatorio_y_unico(cliente, auth):
    assert cliente.post("/cuentas", json={"nombre": "  ", "tipo": "efectivo"}, headers=auth).status_code == 400
    _crear(cliente, auth, "Ahorros", "ahorro")
    assert cliente.post("/cuentas", json={"nombre": "Ahorros", "tipo": "ahorro"}, headers=auth).status_code == 400


def test_saldo_inicial_con_mas_de_dos_decimales_se_rechaza(cliente, auth):
    r = cliente.post("/cuentas", json={"nombre": "X", "tipo": "efectivo", "saldo_inicial": "1.234"}, headers=auth)
    assert r.status_code == 400  # RN-01


def test_saldo_de_cuenta_normal(cliente, auth, db):
    c = _crear(cliente, auth, "Débito", "debito", 100)
    uid = db.execute("SELECT id FROM usuario").fetchone()[0]
    _mov(db, uid, c["id"], "ingreso", 5000)
    _mov(db, uid, c["id"], "gasto", 1200)
    _mov(db, uid, c["id"], "transferencia_salida", 1000)
    _mov(db, uid, c["id"], "transferencia_entrada", 300)
    saldo = cliente.get("/cuentas", headers=auth).json()[0]["saldo"]
    assert saldo == 10000 + 5000 - 1200 - 1000 + 300  # AC02.2, RN-21


def test_movimientos_eliminados_no_cuentan(cliente, auth, db):
    c = _crear(cliente, auth, "Débito", "debito", 0)
    uid = db.execute("SELECT id FROM usuario").fetchone()[0]
    _mov(db, uid, c["id"], "gasto", 700)
    db.execute("UPDATE movimiento SET eliminado = 1")
    db.commit()
    assert cliente.get("/cuentas", headers=auth).json()[0]["saldo"] == 0


def test_tarjeta_de_credito_muestra_deuda(cliente, auth, db):
    t = _crear(cliente, auth, "Visa", "credito", 0)
    d = _crear(cliente, auth, "Débito", "debito", 100)
    uid = db.execute("SELECT id FROM usuario").fetchone()[0]
    _mov(db, uid, t["id"], "gasto", 8000)  # compras con la tarjeta
    _mov(db, uid, t["id"], "transferencia_entrada", 3000)  # pago de tarjeta
    _mov(db, uid, d["id"], "transferencia_salida", 3000)
    cuentas = {c["nombre"]: c for c in cliente.get("/cuentas", headers=auth).json()}
    assert cuentas["Visa"]["deuda"] == 5000  # AC02.3, RN-22
    assert "saldo" not in cuentas["Visa"]
    assert cuentas["Débito"]["saldo"] == 10000 - 3000


def test_editar_cuenta(cliente, auth):
    c = _crear(cliente, auth, "Efectivo", "efectivo", 5)
    r = cliente.patch(f"/cuentas/{c['id']}", json={"nombre": "Cartera", "saldo_inicial": 7}, headers=auth)
    assert r.status_code == 200 and r.json()["nombre"] == "Cartera" and r.json()["saldo"] == 700
    assert cliente.patch("/cuentas/999", json={"nombre": "Z"}, headers=auth).status_code == 404


def test_ingreso_en_tarjeta_baja_la_deuda(cliente, auth, db):
    t = _crear(cliente, auth, "Visa", "credito", 0)
    uid = db.execute("SELECT id FROM usuario").fetchone()[0]
    _mov(db, uid, t["id"], "gasto", 5000)
    _mov(db, uid, t["id"], "ingreso", 2000)  # por ejemplo, una devolución
    assert cliente.get("/cuentas", headers=auth).json()[0]["deuda"] == 3000


def test_no_se_edita_la_cuenta_de_otro_usuario(cliente, auth):
    from tests.conftest import crear_usuario
    c = _crear(cliente, auth, "Efectivo", "efectivo", 5)
    otro = crear_usuario(cliente, "beto@ejemplo.com")
    r = cliente.patch(f"/cuentas/{c['id']}", json={"nombre": "Robada"}, headers=otro)
    assert r.status_code == 404


def test_saldo_inicial_booleano_se_rechaza(cliente, auth):
    r = cliente.post("/cuentas", json={"nombre": "X", "tipo": "efectivo", "saldo_inicial": True}, headers=auth)
    assert r.status_code == 422
