"""HU21: exportar movimientos a CSV (RN-110 a RN-112)."""
import csv
import io

import pytest

from app.servicios import exportador
from tests.conftest import crear_usuario

CABECERA = ["Date", "Account", "Category", "Subcategory", "Note", "Amount", "Income/Expense", "Description"]


def leer(respuesta):
    return list(csv.reader(io.StringIO(respuesta.content.decode("utf-8-sig"))))


def cuenta(cliente, auth, nombre):
    return cliente.post("/cuentas", json={"nombre": nombre, "tipo": "efectivo"}, headers=auth).json()["id"]


def gasto(cliente, auth, cuenta_id, descripcion, monto, fecha, categoria="Comida", subcategoria=None, nota="", tipo="gasto"):
    r = cliente.post("/movimientos", json={"cuenta_id": cuenta_id, "descripcion": descripcion, "monto": monto, "fecha": fecha,
                                           "categoria": categoria, "subcategoria": subcategoria, "nota": nota, "tipo": tipo}, headers=auth)
    assert r.status_code == 201, r.text
    return r.json()["id"]


@pytest.fixture
def datos(cliente, auth):
    efectivo, banco = cuenta(cliente, auth, "Efectivo"), cuenta(cliente, auth, "Banco")
    gasto(cliente, auth, efectivo, "Almuerzo", 8.5, "2026-12-02", "Comida", "Restaurante", nota="con Ana")
    gasto(cliente, auth, banco, "Sueldo", 1000, "2026-12-05", "Salario", tipo="ingreso")
    cliente.post("/transferencias", json={"origen_id": banco, "destino_id": efectivo, "monto": 50, "fecha": "2026-12-06", "nota": "retiro"}, headers=auth)
    return efectivo, banco


# AC21.1
def test_el_csv_tiene_el_encabezado_de_la_importacion_y_las_filas_en_su_formato(cliente, auth, datos):
    r = cliente.get("/movimientos/exportar", headers=auth)
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    assert "attachment" in r.headers["content-disposition"]
    filas = leer(r)
    assert filas[0] == CABECERA
    assert filas[1] == ["12/02/2026", "Efectivo", "Comida", "Restaurante", "con Ana", "8.50", "Expenses", "Almuerzo"]
    assert filas[2][:3] == ["12/05/2026", "Banco", "Salario"] and filas[2][5:7] == ["1000.00", "Income"]
    assert [f[6] for f in filas[3:]] == ["Transfer-Out", "Transfer-In"]  # la salida va justo antes de su entrada
    assert filas[3][1] == "Banco" and filas[4][1] == "Efectivo" and filas[3][5] == filas[4][5] == "50.00"


def test_los_montos_salen_de_centavos_enteros_sin_flotantes():
    assert [exportador.monto_en_dolares(c) for c in (0, 5, 100, 1999, 100000001)] == ["0.00", "0.05", "1.00", "19.99", "1000000.01"]


# AC21.2
def test_solo_incluye_movimientos_del_usuario_y_no_eliminados(cliente, auth, datos):
    efectivo, _ = datos
    borrado = gasto(cliente, auth, efectivo, "Borrado", 3, "2026-12-03")
    assert cliente.delete(f"/movimientos/{borrado}", headers=auth).status_code in (200, 204)
    otro = crear_usuario(cliente, "beto@ejemplo.com")
    c2 = cuenta(cliente, otro, "Ajena")
    gasto(cliente, otro, c2, "Secreto de Beto", 99, "2026-12-04")
    texto = cliente.get("/movimientos/exportar", headers=auth).text
    assert "Borrado" not in texto and "Secreto de Beto" not in texto and "Almuerzo" in texto
    assert "Almuerzo" not in cliente.get("/movimientos/exportar", headers=otro).text


def test_el_rango_incluye_los_extremos(cliente, auth, datos):
    r = cliente.get("/movimientos/exportar?desde=2026-12-05&hasta=2026-12-06", headers=auth)
    assert [f[6] for f in leer(r)[1:]] == ["Income", "Transfer-Out", "Transfer-In"]  # sueldo + par de transferencia
    assert "Almuerzo" not in r.text
    assert len(leer(cliente.get("/movimientos/exportar?desde=2027-01-01", headers=auth))) == 1  # solo el encabezado


# AC21.3
@pytest.mark.parametrize("peligroso", ["=1+1", "+cmd", "-2+3", "@SUMA(A1)"])
def test_los_textos_que_parecen_formula_se_neutralizan(cliente, auth, peligroso):
    c = cuenta(cliente, auth, "Efectivo")
    gasto(cliente, auth, c, peligroso, 4, "2026-12-02", nota=peligroso)
    fila = leer(cliente.get("/movimientos/exportar", headers=auth))[1]
    assert fila[4] == "'" + peligroso and fila[7] == "'" + peligroso and fila[5] == "4.00"


def test_la_neutralizacion_cubre_tabulacion_y_retorno_y_no_toca_el_texto_normal():
    assert exportador.neutralizar("\t=x") == "'\t=x" and exportador.neutralizar("\r=x") == "'\r=x"
    assert exportador.neutralizar("Café 3-1") == "Café 3-1" and exportador.neutralizar(None) == "" and exportador.neutralizar("") == ""


# AC21.4
def test_exportar_e_importar_en_otro_usuario_reproduce_los_movimientos(cliente, auth, datos):
    exportado = cliente.get("/movimientos/exportar", headers=auth).content
    otro = crear_usuario(cliente, "beto@ejemplo.com")
    r = cliente.post("/importar", files={"archivo": ("m.csv", io.BytesIO(exportado))}, headers=otro)
    assert r.status_code == 200 and r.json()["importados"] == 4 and r.json()["invalidos"] == []
    assert leer(cliente.get("/movimientos/exportar", headers=otro)) == leer(cliente.get("/movimientos/exportar", headers=auth))
    de_nuevo = cliente.post("/importar", files={"archivo": ("m.csv", io.BytesIO(exportado))}, headers=otro)
    assert de_nuevo.json()["importados"] == 0 and de_nuevo.json()["duplicados"] == 4  # lo ya importado no se duplica


# AC21.5
@pytest.mark.parametrize("consulta", ["desde=2026-13-01", "hasta=ayer", "desde=12/01/2026", "desde=2026-12-31&hasta=2026-12-01"])
def test_fechas_invalidas_o_rango_invertido_dan_400(cliente, auth, consulta):
    assert cliente.get(f"/movimientos/exportar?{consulta}", headers=auth).status_code == 400


def test_exportar_exige_sesion(cliente):
    assert cliente.get("/movimientos/exportar").status_code == 401


def test_los_nombres_neutralizados_vuelven_a_su_texto_original_al_importar(cliente, auth):
    c = cuenta(cliente, auth, "-Ahorro")
    gasto(cliente, auth, c, "=Pago", 4, "2026-12-02", nota="@nota")
    exportado = cliente.get("/movimientos/exportar", headers=auth)
    assert leer(exportado)[1][1] == "'-Ahorro" and exportado.headers["cache-control"] == "no-store"
    otro = crear_usuario(cliente, "beto@ejemplo.com")
    assert cliente.post("/importar", files={"archivo": ("m.csv", io.BytesIO(exportado.content))}, headers=otro).json()["importados"] == 1
    assert [x["nombre"] for x in cliente.get("/cuentas", headers=otro).json()] == ["-Ahorro"]
    assert leer(cliente.get("/movimientos/exportar", headers=otro)) == leer(exportado)
