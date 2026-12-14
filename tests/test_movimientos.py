import pytest

from tests.conftest import crear_usuario


@pytest.fixture
def cuenta(cliente, auth):
    r = cliente.post("/cuentas", json={"nombre": "Débito", "tipo": "debito", "saldo_inicial": 100}, headers=auth)
    return r.json()["id"]


def gasto(cliente, auth, cuenta, desc="Almuerzo", monto=8.5, **extra):
    r = cliente.post("/movimientos", json={"cuenta_id": cuenta, "descripcion": desc, "monto": monto, **extra}, headers=auth)
    return r


def saldo(cliente, auth, nombre="Débito"):
    c = {x["nombre"]: x for x in cliente.get("/cuentas", headers=auth).json()}[nombre]
    return c.get("saldo", c.get("deuda"))


# ---- HU03: formulario ----
def test_crear_gasto_en_la_cuenta_elegida(cliente, auth, cuenta):
    r = gasto(cliente, auth, cuenta, monto="8.50")
    assert r.status_code == 201
    assert r.json()["monto"] == 850 and r.json()["cuenta_id"] == cuenta  # AC03.3
    assert saldo(cliente, auth) == 10000 - 850


@pytest.mark.parametrize("monto", [0, -5, "1.234", "abc", True])
def test_monto_invalido(cliente, auth, cuenta, monto):
    assert gasto(cliente, auth, cuenta, monto=monto).status_code in (400, 422)  # AC03.1


def test_descripcion_obligatoria(cliente, auth, cuenta):
    assert gasto(cliente, auth, cuenta, desc="   ").status_code == 400  # AC03.2


def test_fecha_invalida(cliente, auth, cuenta):
    assert gasto(cliente, auth, cuenta, fecha="2026-02-30").status_code == 400
    assert gasto(cliente, auth, cuenta, fecha="01/02/2026").status_code == 400


def test_ingreso_suma_al_saldo(cliente, auth, cuenta):
    r = gasto(cliente, auth, cuenta, desc="Sueldo", monto=500, tipo="ingreso")
    assert r.status_code == 201
    assert saldo(cliente, auth) == 10000 + 50000


def test_cuenta_ajena_da_404(cliente, auth, cuenta):
    otro = crear_usuario(cliente, "beto@ejemplo.com")
    assert gasto(cliente, otro, cuenta).status_code == 404


# ---- HU04: frase ----
def test_frase_crea_descripcion_y_monto(cliente, auth, cuenta):
    r = cliente.post("/movimientos/frase", json={"frase": "almuerzo 8.50", "cuenta_id": cuenta}, headers=auth)
    assert r.status_code == 201
    assert r.json()["descripcion"] == "almuerzo" and r.json()["monto"] == 850  # AC04.1
    assert r.json()["categoria"] == "Comida" and r.json()["requiere_revision"] is False  # regla general


def test_frase_sin_monto_se_rechaza(cliente, auth, cuenta):
    r = cliente.post("/movimientos/frase", json={"frase": "almuerzo", "cuenta_id": cuenta}, headers=auth)
    assert r.status_code == 400 and "monto" in r.json()["detalle"]  # AC04.2


def test_frase_con_coma_decimal(cliente, auth, cuenta):
    r = cliente.post("/movimientos/frase", json={"frase": "taxi al centro 3,25", "cuenta_id": cuenta}, headers=auth)
    assert r.json()["monto"] == 325 and r.json()["descripcion"] == "taxi al centro"  # AC04.3


def test_frase_con_numero_en_la_descripcion(cliente, auth, cuenta):
    r = cliente.post("/movimientos/frase", json={"frase": "cena 2 personas 20", "cuenta_id": cuenta}, headers=auth)
    assert r.json()["monto"] == 2000 and r.json()["descripcion"] == "cena 2 personas"


def test_frase_de_ingreso(cliente, auth, cuenta):
    r = cliente.post("/movimientos/frase", json={"frase": "cobré freelance 120", "cuenta_id": cuenta}, headers=auth)
    assert r.json()["tipo"] == "ingreso" and r.json()["descripcion"] == "freelance"


def test_frase_sin_descripcion(cliente, auth, cuenta):
    r = cliente.post("/movimientos/frase", json={"frase": "8.50", "cuenta_id": cuenta}, headers=auth)
    assert r.status_code == 400


# ---- HU05: editar, eliminar, buscar ----
def test_editar_cambia_los_campos_permitidos(cliente, auth, cuenta):
    m = gasto(cliente, auth, cuenta).json()
    r = cliente.patch(f"/movimientos/{m['id']}", json={"monto": 12, "descripcion": "Cena", "nota": "con Ana"}, headers=auth)
    assert r.status_code == 200
    assert (r.json()["monto"], r.json()["descripcion"], r.json()["nota"]) == (1200, "Cena", "con Ana")  # AC05.1
    assert saldo(cliente, auth) == 10000 - 1200


def test_editar_rechaza_datos_invalidos(cliente, auth, cuenta):
    m = gasto(cliente, auth, cuenta).json()
    assert cliente.patch(f"/movimientos/{m['id']}", json={"monto": -1}, headers=auth).status_code == 400
    assert cliente.patch(f"/movimientos/{m['id']}", json={"descripcion": " "}, headers=auth).status_code == 400
    assert cliente.patch("/movimientos/999", json={"nota": "x"}, headers=auth).status_code == 404


def test_eliminar_excluye_de_saldos_y_busquedas(cliente, auth, cuenta):
    m = gasto(cliente, auth, cuenta, monto=20).json()
    assert saldo(cliente, auth) == 10000 - 2000
    assert cliente.delete(f"/movimientos/{m['id']}", headers=auth).status_code == 200
    assert saldo(cliente, auth) == 10000  # AC05.2
    assert cliente.get("/movimientos", headers=auth).json() == []
    assert cliente.delete(f"/movimientos/{m['id']}", headers=auth).status_code == 404


def test_buscar_por_texto_fechas_categoria_y_cuenta(cliente, auth, cuenta):
    gasto(cliente, auth, cuenta, desc="Café Duran", monto=3, fecha="2026-12-01", categoria="Comida")
    gasto(cliente, auth, cuenta, desc="Metro", monto=1, fecha="2026-12-05", categoria="Transporte", subcategoria="Metro")
    gasto(cliente, auth, cuenta, desc="Cine", monto=7, fecha="2026-12-10", categoria="Entretenimiento")
    q = lambda **p: [m["descripcion"] for m in cliente.get("/movimientos", params=p, headers=auth).json()]  # noqa: E731
    assert q(q="duran") == ["Café Duran"]  # AC05.3
    assert q(desde="2026-12-05", hasta="2026-12-10") == ["Cine", "Metro"]
    assert q(categoria="Transporte") == ["Metro"]  # incluye subcategorías
    assert q(cuenta=cuenta, tipo="gasto") == ["Cine", "Metro", "Café Duran"]
    assert q(cuenta=9999) == []


def test_el_usuario_solo_busca_lo_suyo(cliente, auth, cuenta):
    gasto(cliente, auth, cuenta)
    otro = crear_usuario(cliente, "beto@ejemplo.com")
    assert cliente.get("/movimientos", headers=otro).json() == []
    m = cliente.get("/movimientos", headers=auth).json()[0]
    assert cliente.patch(f"/movimientos/{m['id']}", json={"nota": "x"}, headers=otro).status_code == 404
    assert cliente.delete(f"/movimientos/{m['id']}", headers=otro).status_code == 404


# AC09.4
def test_corregir_categoria_se_recuerda_para_ese_comercio(cliente, auth, cuenta):
    m = gasto(cliente, auth, cuenta, desc="Duran Coffee").json()
    assert m["categoria"] == "Otros" and m["requiere_revision"]
    r = cliente.patch(f"/movimientos/{m['id']}", json={"categoria": "Comida"}, headers=auth)
    assert r.json()["categoria"] == "Comida" and r.json()["requiere_revision"] is False
    siguiente = gasto(cliente, auth, cuenta, desc="duran coffee").json()  # RN-53
    assert siguiente["categoria"] == "Comida" and siguiente["origen_categoria"] == "regla"


# ---- HU06: transferencias ----
@pytest.fixture
def dos_cuentas(cliente, auth):
    a = cliente.post("/cuentas", json={"nombre": "Débito", "tipo": "debito", "saldo_inicial": 200}, headers=auth).json()["id"]
    t = cliente.post("/cuentas", json={"nombre": "Visa", "tipo": "credito"}, headers=auth).json()["id"]
    return a, t


def test_transferencia_crea_dos_movimientos_ligados(cliente, auth, dos_cuentas):
    a, t = dos_cuentas
    r = cliente.post("/transferencias", json={"origen_id": a, "destino_id": t, "monto": 50}, headers=auth)
    assert r.status_code == 201
    s, e = r.json()["salida"], r.json()["entrada"]
    assert s["monto"] == e["monto"] == 5000 and s["grupo_transferencia"] == e["grupo_transferencia"]  # AC06.1
    assert (s["tipo"], e["tipo"]) == ("transferencia_salida", "transferencia_entrada")


def test_no_se_transfiere_a_la_misma_cuenta(cliente, auth, dos_cuentas):
    a, _ = dos_cuentas
    r = cliente.post("/transferencias", json={"origen_id": a, "destino_id": a, "monto": 5}, headers=auth)
    assert r.status_code == 400  # AC06.2


def test_eliminar_una_transferencia_elimina_el_par(cliente, auth, dos_cuentas):
    a, t = dos_cuentas
    r = cliente.post("/transferencias", json={"origen_id": a, "destino_id": t, "monto": 50}, headers=auth).json()
    cliente.delete(f"/movimientos/{r['entrada']['id']}", headers=auth)
    assert cliente.get("/movimientos", headers=auth).json() == []  # AC06.3
    assert saldo(cliente, auth, "Débito") == 20000


def test_pagar_la_tarjeta_baja_la_deuda(cliente, auth, dos_cuentas):
    a, t = dos_cuentas
    gasto(cliente, auth, t, desc="Supermercado", monto=80)
    assert saldo(cliente, auth, "Visa") == 8000
    cliente.post("/transferencias", json={"origen_id": a, "destino_id": t, "monto": 30}, headers=auth)
    assert saldo(cliente, auth, "Visa") == 5000  # AC06.4
    assert saldo(cliente, auth, "Débito") == 20000 - 3000


def test_transferencias_no_se_editan(cliente, auth, dos_cuentas):
    a, t = dos_cuentas
    r = cliente.post("/transferencias", json={"origen_id": a, "destino_id": t, "monto": 5}, headers=auth).json()
    assert cliente.patch(f"/movimientos/{r['salida']['id']}", json={"nota": "x"}, headers=auth).status_code == 400


# ---- HU10: compartidos ----
def test_gasto_propio_con_mi_parte(cliente, auth, cuenta):
    m = gasto(cliente, auth, cuenta, desc="Cena", monto=40, mi_parte_pct=50).json()
    assert m["propio"] == 2000 and m["monto"] == 4000  # AC10.1


def test_redondeo_del_gasto_propio(cliente, auth, cuenta):
    m = gasto(cliente, auth, cuenta, desc="Pizza", monto="0.05", mi_parte_pct=50).json()
    assert m["propio"] == 3  # 2.5 centavos redondea hacia arriba


@pytest.mark.parametrize("pct", [-1, 101])
def test_mi_parte_fuera_de_rango(cliente, auth, cuenta, pct):
    assert gasto(cliente, auth, cuenta, mi_parte_pct=pct).status_code == 400  # AC10.3


def test_ingresos_no_se_comparten(cliente, auth, cuenta):
    r = gasto(cliente, auth, cuenta, tipo="ingreso", mi_parte_pct=50)
    assert r.status_code == 400


# ---- HU11: reembolsos ----
@pytest.fixture
def compartido(cliente, auth, cuenta):
    return gasto(cliente, auth, cuenta, desc="Cena grupo", monto=100, mi_parte_pct=40, reembolsable=True).json()


def test_gasto_reembolsable_muestra_por_cobrar(cliente, auth, compartido):
    assert compartido["por_cobrar"] == 6000 and compartido["estado_reembolso"] == "pendiente"  # AC11.1
    lista = cliente.get("/por-cobrar", headers=auth).json()
    assert lista["total"] == 6000 and len(lista["movimientos"]) == 1


def test_reembolsable_exige_mi_parte_menor_a_100(cliente, auth, cuenta):
    assert gasto(cliente, auth, cuenta, reembolsable=True).status_code == 400


def test_registrar_reembolso_baja_lo_por_cobrar(cliente, auth, cuenta, compartido):
    r = cliente.post(f"/movimientos/{compartido['id']}/reembolsos", json={"cuenta_id": cuenta, "monto": 25}, headers=auth)
    assert r.status_code == 201
    assert r.json()["por_cobrar"] == 3500 and r.json()["estado_reembolso"] == "parcial"  # AC11.2, AC11.5
    r = cliente.post(f"/movimientos/{compartido['id']}/reembolsos", json={"cuenta_id": cuenta, "monto": 35}, headers=auth)
    assert r.json()["por_cobrar"] == 0 and r.json()["estado_reembolso"] == "recuperado"
    assert cliente.get("/por-cobrar", headers=auth).json()["total"] == 0


def test_no_se_recupera_mas_de_lo_pendiente(cliente, auth, cuenta, compartido):
    r = cliente.post(f"/movimientos/{compartido['id']}/reembolsos", json={"cuenta_id": cuenta, "monto": 60.01}, headers=auth)
    assert r.status_code == 400  # AC11.3


def test_el_reembolso_entra_al_saldo_pero_no_es_ingreso(cliente, auth, cuenta, compartido):
    antes = saldo(cliente, auth)
    cliente.post(f"/movimientos/{compartido['id']}/reembolsos", json={"cuenta_id": cuenta, "monto": 20}, headers=auth)
    assert saldo(cliente, auth) == antes + 2000
    tipos = {m["tipo"] for m in cliente.get("/movimientos", headers=auth).json()}
    assert "ingreso" not in tipos  # AC11.4: no aparece como ingreso


def test_reembolso_de_gasto_no_reembolsable(cliente, auth, cuenta):
    m = gasto(cliente, auth, cuenta).json()
    r = cliente.post(f"/movimientos/{m['id']}/reembolsos", json={"cuenta_id": cuenta, "monto": 1}, headers=auth)
    assert r.status_code == 400


def test_no_se_reduce_lo_por_cobrar_por_debajo_de_lo_recibido(cliente, auth, cuenta, compartido):
    cliente.post(f"/movimientos/{compartido['id']}/reembolsos", json={"cuenta_id": cuenta, "monto": 50}, headers=auth)
    r = cliente.patch(f"/movimientos/{compartido['id']}", json={"mi_parte_pct": 70}, headers=auth)  # otros = 30 < 50
    assert r.status_code == 400


# ---- correcciones de la revisión ----
def test_regla_por_correccion_solo_coincide_con_palabras_completas(cliente, auth, cuenta):
    m = gasto(cliente, auth, cuenta, desc="Pan").json()
    cliente.patch(f"/movimientos/{m['id']}", json={"categoria": "Comida"}, headers=auth)
    assert gasto(cliente, auth, cuenta, desc="Pan dulce").json()["categoria"] == "Comida"
    assert gasto(cliente, auth, cuenta, desc="Panama Pass").json()["categoria"] == "Otros"


def test_no_se_quita_reembolsable_si_hay_reembolsos(cliente, auth, cuenta, compartido):
    cliente.post(f"/movimientos/{compartido['id']}/reembolsos", json={"cuenta_id": cuenta, "monto": 10}, headers=auth)
    r = cliente.patch(f"/movimientos/{compartido['id']}", json={"reembolsable": False}, headers=auth)
    assert r.status_code == 400


def test_no_se_elimina_un_gasto_con_reembolsos(cliente, auth, cuenta, compartido):
    cliente.post(f"/movimientos/{compartido['id']}/reembolsos", json={"cuenta_id": cuenta, "monto": 10}, headers=auth)
    assert cliente.delete(f"/movimientos/{compartido['id']}", headers=auth).status_code == 400


def test_frase_con_miles_se_rechaza_en_vez_de_adivinar(cliente, auth, cuenta):
    r = cliente.post("/movimientos/frase", json={"frase": "vuelo 1,234.50", "cuenta_id": cuenta}, headers=auth)
    assert r.status_code == 400


def test_busqueda_no_trata_el_porcentaje_como_comodin(cliente, auth, cuenta):
    gasto(cliente, auth, cuenta, desc="Cafe")
    assert cliente.get("/movimientos", params={"q": "%"}, headers=auth).json() == []
    assert cliente.get("/movimientos", params={"q": "_"}, headers=auth).json() == []


def test_mi_parte_y_reembolsable_estrictos(cliente, auth, cuenta):
    assert gasto(cliente, auth, cuenta, mi_parte_pct=True).status_code == 422
    assert gasto(cliente, auth, cuenta, reembolsable="si").status_code == 422
