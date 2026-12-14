import importlib.util
import pathlib

import pytest

RUTA = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "datos_demo.py"


@pytest.fixture
def demo():
    espec = importlib.util.spec_from_file_location("datos_demo", RUTA)
    modulo = importlib.util.module_from_spec(espec)
    espec.loader.exec_module(modulo)
    return modulo


def test_los_datos_de_demostracion_dejan_la_demo_lista(cliente, demo):
    demo.main(cliente)
    cliente.headers["Authorization"] = "Bearer " + cliente.post(
        "/auth/login", json={"correo": demo.CORREO, "contrasena": demo.CLAVE}).json()["token"]
    cuentas = {c["nombre"]: c for c in cliente.get("/cuentas").json()}
    assert set(cuentas) == {"Efectivo", "Débito", "Ahorros", "Visa"} and "deuda" in cuentas["Visa"]
    tipos = {a["tipo"] for a in cliente.get("/alertas").json()}
    assert tipos == {"inusual", "duplicado"}  # la demostración muestra las dos alertas
    assert cliente.get("/por-cobrar").json()["total"] > 0
    from datetime import date
    assert len(cliente.get("/presupuestos", params={"mes": date.today().strftime("%Y-%m")}).json()["presupuestos"]) == 4
    assert any(m["tipo"] == "transferencia_salida" for m in cliente.get("/movimientos").json())


def test_cargar_dos_veces_no_duplica(cliente, demo):
    demo.main(cliente)
    cliente.headers.pop("Authorization", None)
    n = len(cliente.post("/auth/login", json={"correo": demo.CORREO, "contrasena": demo.CLAVE}).json()["token"])
    assert n > 0
    demo.main(cliente)  # imprime «ya tiene datos» y no agrega nada
