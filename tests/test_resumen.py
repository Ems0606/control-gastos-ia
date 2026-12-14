import httpx
import pytest

from app.servicios import resumen
from tests.conftest import crear_usuario


@pytest.fixture
def cuenta(cliente, auth):
    return cliente.post("/cuentas", json={"nombre": "Débito", "tipo": "debito", "saldo_inicial": 100000}, headers=auth).json()["id"]


def mov(cliente, auth, cuenta, monto, fecha, cat, desc, **extra):
    r = cliente.post("/movimientos", json={"cuenta_id": cuenta, "descripcion": desc, "monto": monto, "fecha": fecha,
                                           "categoria": cat, **extra}, headers=auth)
    assert r.status_code == 201, r.text
    return r.json()


def obtener(cliente, auth, mes="2026-12", **p):
    r = cliente.get("/resumen", params={"mes": mes, **p}, headers=auth)
    assert r.status_code == 200, r.text
    return r.json()


def test_resumen_con_cifras_calculadas(cliente, auth, cuenta):
    mov(cliente, auth, cuenta, 1000, "2026-12-01", "Sueldo", "Sueldo", tipo="ingreso")
    mov(cliente, auth, cuenta, 300, "2026-12-05", "Hogar", "Renta")
    mov(cliente, auth, cuenta, 100, "2026-12-06", "Comida", "Cena")
    d = obtener(cliente, auth)
    assert d["cifras"]["ingresos"] == 100000 and d["cifras"]["gastos_propios"] == 40000 and d["cifras"]["balance"] == 60000
    assert [c["nombre"] for c in d["categorias"]] == ["Hogar", "Comida"]  # AC16.1
    assert d["redaccion"] == "reglas" and "Resumen de 2026-12" in d["texto"]


def test_consejo_de_ahorro_y_de_categoria_dominante(cliente, auth, cuenta):
    mov(cliente, auth, cuenta, 1000, "2026-12-01", "Sueldo", "Sueldo", tipo="ingreso")
    mov(cliente, auth, cuenta, 300, "2026-12-05", "Hogar", "Renta")
    mov(cliente, auth, cuenta, 100, "2026-12-06", "Comida", "Cena")
    c = " ".join(obtener(cliente, auth)["consejos"])
    assert "Ahorraste el 60 %" in c  # AC16.2
    assert "Hogar concentra el 75 %" in c


def test_consejo_cuando_se_gasta_mas_de_lo_que_se_ingresa(cliente, auth, cuenta):
    mov(cliente, auth, cuenta, 100, "2026-12-01", "Sueldo", "Sueldo", tipo="ingreso")
    mov(cliente, auth, cuenta, 150, "2026-12-05", "Comida", "Cena")
    assert any("Gastaste 50.00 USD más de lo que ingresaste" in c for c in obtener(cliente, auth)["consejos"])


def test_consejo_frente_al_mes_anterior(cliente, auth, cuenta):
    mov(cliente, auth, cuenta, 100, "2026-11-05", "Comida", "Cena")
    mov(cliente, auth, cuenta, 150, "2026-12-05", "Comida", "Cena 2")
    assert any("subieron 50 %" in c for c in obtener(cliente, auth)["consejos"])
    mov(cliente, auth, cuenta, 1000, "2026-10-05", "Comida", "Gran compra")
    assert any("bajaron 90 %" in c for c in obtener(cliente, auth, mes="2026-11")["consejos"])


def test_consejos_de_presupuestos_por_cobrar_y_alertas(cliente, auth, cuenta):
    cliente.post("/categorias", json={"nombre": "Comida"}, headers=auth)
    cliente.put("/presupuestos", json={"categoria": "Comida", "mes": "2026-12", "limite": 100}, headers=auth)
    mov(cliente, auth, cuenta, 120, "2026-12-05", "Comida", "Cena")
    mov(cliente, auth, cuenta, 50, "2026-12-06", "Ocio", "Cine", mi_parte_pct=50, reembolsable=True)
    mov(cliente, auth, cuenta, 12, "2026-12-07", "Ocio", "Suscripción")
    mov(cliente, auth, cuenta, 12, "2026-12-07", "Ocio", "Suscripción")  # duplicado
    c = " ".join(obtener(cliente, auth)["consejos"])
    assert "Superaste el presupuesto de Comida (120.0 %)" in c
    assert "25.00 USD por cobrar" in c
    assert "1 alerta(s) sin revisar" in c


def test_mes_sin_movimientos(cliente, auth):
    assert obtener(cliente, auth)["consejos"][0].startswith("Aún no hay movimientos")


def test_mes_invalido_y_sesion(cliente, auth):
    assert cliente.get("/resumen", params={"mes": "x"}, headers=auth).status_code == 400
    assert cliente.get("/resumen").status_code == 401


def test_el_resumen_es_del_usuario(cliente, auth, cuenta):
    mov(cliente, auth, cuenta, 100, "2026-12-05", "Comida", "Cena")
    otro = crear_usuario(cliente, "beto@ejemplo.com")
    assert obtener(cliente, otro)["cifras"]["gastos_propios"] == 0


# ---- redacción opcional con el modelo local (RN-102) ----
def test_la_reescritura_se_acepta_si_no_agrega_cifras():
    base = "Resumen de 2026-12: ingresos 1,000.00 USD, gastos 400.00 USD."
    assert resumen.redaccion_valida(base, "En diciembre ingresaste 1,000.00 USD y gastaste 400.00 USD.")


@pytest.mark.parametrize("nuevo", ["Ingresaste 1,500.00 USD y gastaste 400.00 USD.", "", "   "])
def test_la_reescritura_con_cifras_inventadas_se_descarta(nuevo):
    assert not resumen.redaccion_valida("ingresos 1,000.00 USD, gastos 400.00 USD.", nuevo)


class RedactorFalso:
    def __init__(self, texto):
        self.texto = texto

    def reescribir(self, base):
        return self.texto


def test_generar_usa_la_reescritura_valida_o_cae_a_las_reglas(db):
    db.execute("INSERT INTO usuario (correo, hash_contrasena) VALUES ('a@b.com', 'x')")
    valido = resumen.generar(db, 1, "2026-12", redactor=RedactorFalso("Aún no tienes movimientos este mes."))
    assert valido["redaccion"] == "llm" and valido["texto"] == "Aún no tienes movimientos este mes."
    inventado = resumen.generar(db, 1, "2026-12", redactor=RedactorFalso("Ahorraste 99999 USD"))
    assert inventado["redaccion"] == "reglas" and "99999" not in inventado["texto"]
    caido = resumen.generar(db, 1, "2026-12", redactor=RedactorFalso(None))
    assert caido["redaccion"] == "reglas"


def test_redactor_ollama_con_transporte_simulado():
    def h(req):
        return httpx.Response(200, json={"message": {"content": "Texto reescrito."}})
    r = resumen.RedactorOllama(cliente=httpx.Client(transport=httpx.MockTransport(h)))
    assert r.reescribir("x") == "Texto reescrito."
    caido = resumen.RedactorOllama(cliente=httpx.Client(transport=httpx.MockTransport(lambda q: httpx.Response(500))))
    assert caido.reescribir("x") is None


def test_sin_consejo_de_ahorro_si_ingresos_igual_a_gastos(cliente, auth, cuenta):
    mov(cliente, auth, cuenta, 100, "2026-12-01", "Sueldo", "Sueldo", tipo="ingreso")
    mov(cliente, auth, cuenta, 100, "2026-12-05", "Hogar", "Renta")
    assert not any("Ahorraste" in c for c in obtener(cliente, auth)["consejos"])
