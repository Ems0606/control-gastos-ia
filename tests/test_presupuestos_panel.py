import pytest

from tests.conftest import crear_usuario


@pytest.fixture
def cuenta(cliente, auth):
    return cliente.post("/cuentas", json={"nombre": "Débito", "tipo": "debito", "saldo_inicial": 1000}, headers=auth).json()["id"]


def gasto(cliente, auth, cuenta, monto, fecha, cat="Comida", sub=None, desc=None, **extra):
    body = {"cuenta_id": cuenta, "descripcion": desc or f"g{monto}-{fecha}", "monto": monto, "fecha": fecha,
            "categoria": cat, **extra}
    if sub:
        body["subcategoria"] = sub
    r = cliente.post("/movimientos", json=body, headers=auth)
    assert r.status_code == 201, r.text
    return r.json()


def presupuesto(cliente, auth, cat, limite, mes="2026-12"):
    cliente.post("/categorias", json={"nombre": cat}, headers=auth)
    r = cliente.put("/presupuestos", json={"categoria": cat, "mes": mes, "limite": limite}, headers=auth)
    assert r.status_code == 200, r.text


def progreso(cliente, auth, mes="2026-12"):
    return {p["categoria"]: p for p in cliente.get("/presupuestos", params={"mes": mes}, headers=auth).json()["presupuestos"]}


# ---- HU12 presupuestos ----
def test_un_presupuesto_por_categoria_y_mes(cliente, auth, db):
    presupuesto(cliente, auth, "Comida", 100)
    presupuesto(cliente, auth, "Comida", 150)  # AC12.1: se actualiza, no se duplica
    assert db.execute("SELECT COUNT(*) FROM presupuesto").fetchone()[0] == 1
    assert progreso(cliente, auth)["Comida"]["limite"] == 15000
    presupuesto(cliente, auth, "Comida", 80, mes="2027-01")
    assert db.execute("SELECT COUNT(*) FROM presupuesto").fetchone()[0] == 2


@pytest.mark.parametrize("gastado,estado", [(79, "ok"), (80, "cerca"), (99.99, "cerca"), (100, "superado"), (130, "superado")])
def test_avisos_desde_80_y_100_por_ciento(cliente, auth, cuenta, gastado, estado):
    presupuesto(cliente, auth, "Comida", 100)
    gasto(cliente, auth, cuenta, gastado, "2026-12-05")
    p = progreso(cliente, auth)["Comida"]
    assert p["estado"] == estado  # AC12.2
    assert p["gastado"] == round(gastado * 100)


def test_el_presupuesto_cuenta_solo_el_gasto_propio(cliente, auth, cuenta):
    presupuesto(cliente, auth, "Comida", 100)
    gasto(cliente, auth, cuenta, 60, "2026-12-05", mi_parte_pct=50)
    assert progreso(cliente, auth)["Comida"]["gastado"] == 3000  # AC12.3, AC10.2 (el presupuesto usa el gasto propio)


def test_las_transferencias_no_cuentan_en_el_presupuesto(cliente, auth, cuenta):
    otra = cliente.post("/cuentas", json={"nombre": "Visa", "tipo": "credito"}, headers=auth).json()["id"]
    presupuesto(cliente, auth, "Comida", 100)
    cliente.post("/transferencias", json={"origen_id": cuenta, "destino_id": otra, "monto": 50, "fecha": "2026-12-05"}, headers=auth)
    assert progreso(cliente, auth)["Comida"]["gastado"] == 0  # AC12.3, RN-72


def test_las_subcategorias_suman_a_su_categoria(cliente, auth, cuenta):
    presupuesto(cliente, auth, "Transporte", 50)
    gasto(cliente, auth, cuenta, 10, "2026-12-02", cat="Transporte", sub="Metro")
    gasto(cliente, auth, cuenta, 5, "2026-12-03", cat="Transporte")
    assert progreso(cliente, auth)["Transporte"]["gastado"] == 1500


def test_solo_cuenta_el_mes_pedido_y_los_eliminados_no(cliente, auth, cuenta):
    presupuesto(cliente, auth, "Comida", 100)
    gasto(cliente, auth, cuenta, 10, "2026-11-30")
    gasto(cliente, auth, cuenta, 10, "2027-01-01")
    m = gasto(cliente, auth, cuenta, 10, "2026-12-31")
    gasto(cliente, auth, cuenta, 5, "2026-12-01")
    cliente.delete(f"/movimientos/{m['id']}", headers=auth)
    assert progreso(cliente, auth)["Comida"]["gastado"] == 500


def test_presupuesto_datos_invalidos(cliente, auth):
    assert cliente.put("/presupuestos", json={"categoria": "Comida", "mes": "2026-13", "limite": 10}, headers=auth).status_code == 400
    assert cliente.put("/presupuestos", json={"categoria": "Comida", "mes": "2026-12", "limite": 0}, headers=auth).status_code == 400
    assert cliente.put("/presupuestos", json={"categoria": " ", "mes": "2026-12", "limite": 10}, headers=auth).status_code == 400
    assert cliente.get("/presupuestos", params={"mes": "diciembre"}, headers=auth).status_code == 400


def test_cada_usuario_ve_sus_presupuestos(cliente, auth):
    presupuesto(cliente, auth, "Comida", 100)
    otro = crear_usuario(cliente, "beto@ejemplo.com")
    assert cliente.get("/presupuestos", params={"mes": "2026-12"}, headers=otro).json()["presupuestos"] == []


# ---- HU13 panel ----
def test_resumen_mensual(cliente, auth, cuenta):
    gasto(cliente, auth, cuenta, 40, "2026-12-02", cat="Comida")
    gasto(cliente, auth, cuenta, 60, "2026-12-10", cat="Comida", sub="Cafés", mi_parte_pct=50)
    gasto(cliente, auth, cuenta, 20, "2026-12-15", cat="Ocio")
    gasto(cliente, auth, cuenta, 500, "2026-12-01", cat="Sueldo", tipo="ingreso", desc="Sueldo")
    gasto(cliente, auth, cuenta, 99, "2026-11-30", cat="Comida")  # otro mes
    r = cliente.get("/panel/resumen", params={"periodo": "mes", "fecha": "2026-12-15"}, headers=auth).json()
    assert (r["desde"], r["hasta"]) == ("2026-12-01", "2026-12-31")
    assert r["gastos_propios"] == 4000 + 3000 + 2000 and r["gastos_brutos"] == 4000 + 6000 + 2000  # AC13.1, AC10.2 (el panel usa el gasto propio)
    assert r["ingresos"] == 50000 and r["balance"] == 50000 - 9000  # AC13.3
    cats = {c["nombre"]: c["total"] for c in r["por_categoria"]}
    assert cats == {"Comida": 7000, "Ocio": 2000}  # AC13.2: la subcategoría suma en su padre
    assert [d["fecha"] for d in r["por_dia"]] == ["2026-12-02", "2026-12-10", "2026-12-15"]


def test_el_reembolso_no_cuenta_como_ingreso(cliente, auth, cuenta):
    m = gasto(cliente, auth, cuenta, 100, "2026-12-03", mi_parte_pct=40, reembolsable=True)
    cliente.post(f"/movimientos/{m['id']}/reembolsos", json={"cuenta_id": cuenta, "monto": 20, "fecha": "2026-12-04"}, headers=auth)
    r = cliente.get("/panel/resumen", params={"periodo": "mes", "fecha": "2026-12-15"}, headers=auth).json()
    assert r["ingresos"] == 0 and r["gastos_propios"] == 4000


def test_resumen_semanal_de_lunes_a_domingo(cliente, auth, cuenta):
    # 2026-12-14 es lunes y 2026-12-20 domingo
    for f, monto in [("2026-12-13", 1), ("2026-12-14", 2), ("2026-12-20", 4), ("2026-12-21", 8)]:
        gasto(cliente, auth, cuenta, monto, f)
    r = cliente.get("/panel/resumen", params={"periodo": "semana", "fecha": "2026-12-17"}, headers=auth).json()
    assert (r["desde"], r["hasta"]) == ("2026-12-14", "2026-12-20")  # AC13.1, RN-03
    assert r["gastos_propios"] == 600
    assert "ritmo" not in r


def test_ritmo_contra_el_presupuesto(cliente, auth, cuenta):
    presupuesto(cliente, auth, "Comida", 300)
    gasto(cliente, auth, cuenta, 100, "2026-12-05")
    r = cliente.get("/panel/resumen", params={"periodo": "mes", "fecha": "2026-12-10"}, headers=auth).json()["ritmo"]
    assert r["dias_transcurridos"] == 10 and r["dias_del_mes"] == 31
    assert r["proyeccion"] == 10000 * 31 // 10 and r["estado"] == "se_pasaria"  # AC13.4
    assert r["limite_total"] == 30000


def test_ritmo_en_orden_y_sin_presupuesto(cliente, auth, cuenta):
    gasto(cliente, auth, cuenta, 10, "2026-12-05")
    r = cliente.get("/panel/resumen", params={"periodo": "mes", "fecha": "2026-12-10"}, headers=auth).json()["ritmo"]
    assert r["estado"] == "sin_presupuesto"
    presupuesto(cliente, auth, "Comida", 500)
    r = cliente.get("/panel/resumen", params={"periodo": "mes", "fecha": "2026-12-10"}, headers=auth).json()["ritmo"]
    assert r["estado"] == "en_ritmo"


def test_categorias_y_evolucion(cliente, auth, cuenta):
    gasto(cliente, auth, cuenta, 10, "2026-10-05")
    gasto(cliente, auth, cuenta, 20, "2026-11-05", cat="Ocio")
    gasto(cliente, auth, cuenta, 30, "2026-12-05")
    gasto(cliente, auth, cuenta, 300, "2026-12-01", cat="Sueldo", tipo="ingreso", desc="Sueldo")
    ev = cliente.get("/panel/evolucion", params={"meses": 3, "hasta": "2026-12"}, headers=auth).json()
    assert [m["mes"] for m in ev] == ["2026-10", "2026-11", "2026-12"]
    assert [m["gastos_propios"] for m in ev] == [1000, 2000, 3000] and ev[2]["balance"] == 30000 - 3000
    cats = cliente.get("/panel/categorias", params={"mes": "2026-11"}, headers=auth).json()
    assert [(c["nombre"], c["total"]) for c in cats] == [("Ocio", 2000)]


def test_panel_parametros_invalidos(cliente, auth):
    assert cliente.get("/panel/resumen", params={"periodo": "año"}, headers=auth).status_code == 400
    assert cliente.get("/panel/resumen", params={"fecha": "ayer"}, headers=auth).status_code == 400
    assert cliente.get("/panel/evolucion", params={"meses": 0}, headers=auth).status_code == 400
    assert cliente.get("/panel/evolucion", params={"hasta": "x"}, headers=auth).status_code == 400
    assert cliente.get("/panel/resumen").status_code == 401


def test_el_panel_solo_cuenta_lo_del_usuario(cliente, auth, cuenta):
    gasto(cliente, auth, cuenta, 10, "2026-12-05")
    otro = crear_usuario(cliente, "beto@ejemplo.com")
    r = cliente.get("/panel/resumen", params={"periodo": "mes", "fecha": "2026-12-15"}, headers=otro).json()
    assert r["gastos_propios"] == 0 and r["por_categoria"] == []


def test_el_presupuesto_no_crea_categorias_por_un_error_de_tipeo(cliente, auth):
    r = cliente.put("/presupuestos", json={"categoria": "Comdia", "mes": "2026-12", "limite": 10}, headers=auth)
    assert r.status_code == 400
    assert cliente.get("/categorias", headers=auth).json() == []
