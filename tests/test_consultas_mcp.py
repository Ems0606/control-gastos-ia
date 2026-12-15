"""El asistente consulta los datos a través de una herramienta MCP de solo lectura (tool calling con Ollama)."""
import asyncio
import json
import pathlib
from datetime import date

import httpx
import pytest
from mcp import Client

from app.servicios import asistente, consultas_mcp
from tests.conftest import crear_usuario

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FILTRO = {"operacion": "suma", "tipo": "gasto", "categoria": None, "desde": "2026-12-01", "hasta": "2026-12-31"}


@pytest.fixture
def datos(cliente, auth, db):
    cuenta = cliente.post("/cuentas", json={"nombre": "C", "tipo": "efectivo"}, headers=auth).json()["id"]
    for monto, fecha, cat in [(10, "2026-12-02", "Comida"), (30, "2026-12-03", "Transporte"), (5, "2026-11-30", "Comida")]:
        cliente.post("/movimientos", json={"cuenta_id": cuenta, "descripcion": f"g{monto}", "monto": monto, "fecha": fecha, "categoria": cat}, headers=auth)
    return db.execute("SELECT id FROM usuario").fetchone()[0]


def llamar(db, usuario_id, argumentos):
    async def _():
        async with Client(consultas_mcp.crear_servidor(db, usuario_id)) as c:
            r = await c.call_tool("consultar_gastos", argumentos)
            return r.is_error, "\n".join(x.text for x in r.content if hasattr(x, "text"))
    return asyncio.run(_())


# ---- la herramienta MCP ----
def test_el_servidor_expone_una_sola_herramienta_de_consulta():  # AC15.5
    async def _():
        async with Client(consultas_mcp.crear_servidor(None, 0)) as c:
            return (await c.list_tools()).tools
    herramientas = asyncio.run(_())
    assert [t.name for t in herramientas] == ["consultar_gastos"]
    assert set(herramientas[0].input_schema["required"]) == {"operacion", "desde", "hasta"}


def test_la_herramienta_devuelve_la_cifra_de_una_consulta_parametrizada(db, datos):
    error, texto = llamar(db, datos, {"operacion": "suma", "desde": "2026-12-01", "hasta": "2026-12-31"})
    assert not error and json.loads(texto)["resultado"] == 4000
    error, texto = llamar(db, datos, {"operacion": "conteo", "categoria": "Comida", "desde": "2026-11-01", "hasta": "2026-12-31"})
    assert not error and json.loads(texto)["resultado"] == 2


@pytest.mark.parametrize("argumentos", [
    {"operacion": "borrar", "desde": "2026-12-01", "hasta": "2026-12-31"},
    {"operacion": "suma", "desde": "2026-13-01", "hasta": "2026-12-31"},
    {"operacion": "suma", "desde": "2026-12-31", "hasta": "2026-12-01"},
    {"operacion": "suma", "categoria": "NoExiste", "desde": "2026-12-01", "hasta": "2026-12-31"},
    {"operacion": "suma", "tipo": "otro", "desde": "2026-12-01", "hasta": "2026-12-31"},
    {"operacion": "suma", "categoria": "x'; DROP TABLE movimiento;--", "desde": "2026-12-01", "hasta": "2026-12-31"},
])
def test_la_herramienta_rechaza_filtros_invalidos_por_su_cuenta(db, datos, argumentos):
    error, _ = llamar(db, datos, argumentos)
    assert error
    assert db.execute("SELECT COUNT(*) FROM movimiento").fetchone()[0] == 3  # nada cambió


def test_la_herramienta_solo_ve_los_datos_del_usuario_para_el_que_se_creo(cliente, db, datos):  # AC15.5
    otro = crear_usuario(cliente, "beto@ejemplo.com")
    otro_id = db.execute("SELECT id FROM usuario WHERE correo = 'beto@ejemplo.com'").fetchone()[0]
    error, texto = llamar(db, otro_id, {"operacion": "suma", "desde": "2026-01-01", "hasta": "2026-12-31"})
    assert not error and json.loads(texto)["resultado"] == 0
    error, _ = llamar(db, otro_id, {"operacion": "suma", "categoria": "Comida", "desde": "2026-01-01", "hasta": "2026-12-31"})
    assert error  # la categoría de otro usuario ni siquiera existe para este
    assert otro and datos != otro_id


def test_el_modulo_de_consultas_es_de_solo_lectura():
    fuente = (RAIZ / "app" / "servicios" / "consultas_mcp.py").read_text(encoding="utf-8")
    for prohibido in ("INSERT", "UPDATE", "DELETE", "DROP", "commit(", "write_text", "subprocess", "eval(", "exec("):
        assert prohibido not in fuente, prohibido


# ---- el asistente pasa por MCP ----
def test_preguntar_ejecuta_la_consulta_a_traves_de_la_herramienta_mcp(db, datos, monkeypatch):  # AC15.5
    creados = []
    original = consultas_mcp.crear_servidor

    def espia(db_, usuario_id):
        creados.append(usuario_id)
        return original(db_, usuario_id)

    monkeypatch.setattr(consultas_mcp, "crear_servidor", espia)
    r = asistente.preguntar(db, datos, "cuánto gasté este mes", date(2026, 12, 15))
    assert r["resultado"] == 4000 and creados == [datos]


def test_un_filtro_rechazado_por_la_herramienta_se_informa_como_fuera_de_alcance(db, datos, monkeypatch):
    def rechaza(db_, usuario_id, filtro):
        raise consultas_mcp.ErrorDeConsulta("La herramienta dijo que no")
    monkeypatch.setattr(consultas_mcp, "consultar", rechaza)
    with pytest.raises(asistente.PreguntaFueraDeAlcance, match="dijo que no"):
        asistente.preguntar(db, datos, "cuánto gasté este mes", date(2026, 12, 15))


def test_la_api_del_asistente_sigue_funcionando_de_punta_a_punta(cliente, auth, datos):
    r = cliente.post("/asistente/preguntar", json={"pregunta": "cuánto gasté en comida", "fecha": "2026-12-15"}, headers=auth)
    assert r.status_code == 200 and r.json()["resultado"] == 1000 and "10.00" in r.json()["respuesta"]


# ---- tool calling con Ollama ----
def ollama_responde(mensaje):
    def h(req):
        cuerpo = json.loads(req.content)
        assert cuerpo["tools"] == consultas_mcp.definicion_para_ollama()  # la definición sale del servidor MCP
        assert "pregunta" in cuerpo["messages"][1]["content"] and cuerpo["stream"] is False
        return httpx.Response(200, json={"message": mensaje})
    return asistente.InterpreteOllama(cliente=httpx.Client(transport=httpx.MockTransport(h)))


def test_la_definicion_de_la_herramienta_se_entrega_al_modelo():
    definicion = consultas_mcp.definicion_para_ollama()
    assert len(definicion) == 1 and definicion[0]["type"] == "function"
    f = definicion[0]["function"]
    assert f["name"] == "consultar_gastos" and "solo lectura" in f["description"].lower()
    assert {"operacion", "desde", "hasta", "tipo", "categoria"} <= set(f["parameters"]["properties"])


def test_el_modelo_llama_a_la_herramienta_y_se_extraen_los_argumentos():
    args = {"operacion": "suma", "tipo": "gasto", "categoria": "Comida", "desde": "2026-11-01", "hasta": "2026-11-30"}
    llm = ollama_responde({"role": "assistant", "content": "", "tool_calls": [{"function": {"name": "consultar_gastos", "arguments": args}}]})
    assert llm.interpretar("pregunta", ["Comida"], date(2026, 12, 15)) == args


@pytest.mark.parametrize("mensaje,esperado", [
    ({"content": "fuera de alcance"}, None),
    ({"content": "", "tool_calls": [{"function": {"name": "borrar_todo", "arguments": {"x": 1}}}]}, None),
    ({"content": "", "tool_calls": [{"function": {"name": "consultar_gastos", "arguments": "no es un diccionario"}}]}, None),
    ({"content": "", "tool_calls": [{"function": {"name": "consultar_gastos", "arguments": ["lista"]}}]}, None),
    ({"content": "", "tool_calls": [{"function": {"name": "consultar_gastos", "arguments": '{"operacion": "suma"}'}}]}, {"operacion": "suma"}),
    ({"content": '{"operacion": "conteo"}'}, {"operacion": "conteo"}),  # respaldo: JSON en el texto
])
def test_respuestas_del_modelo_con_o_sin_llamada_a_la_herramienta(mensaje, esperado):
    assert ollama_responde(mensaje).interpretar("pregunta", [], date(2026, 12, 15)) == esperado


def test_lo_que_pide_el_modelo_se_valida_antes_de_ejecutarse(db, datos):
    class Malo:
        def interpretar(self, pregunta, categorias, hoy):
            return {"operacion": "suma", "categoria": "x'; DROP TABLE movimiento;--", "desde": "2026-01-01", "hasta": "2026-12-31"}

    with pytest.raises(asistente.PreguntaFueraDeAlcance):
        asistente.preguntar(db, datos, "háblame del clima", date(2026, 12, 15), interprete=Malo())
    assert db.execute("SELECT COUNT(*) FROM movimiento").fetchone()[0] == 3


def test_un_fallo_inesperado_de_la_herramienta_se_informa_con_un_error_claro(db, datos, monkeypatch):
    def revienta(db_, usuario_id, filtro):
        raise RuntimeError("fallo interno")
    monkeypatch.setattr(asistente, "ejecutar", revienta)
    with pytest.raises(consultas_mcp.ErrorDeConsulta, match="no se pudo ejecutar"):
        consultas_mcp.consultar(db, datos, FILTRO)
    with pytest.raises(asistente.PreguntaFueraDeAlcance, match="no se pudo ejecutar"):
        asistente.preguntar(db, datos, "cuánto gasté este mes", date(2026, 12, 15))


def test_la_definicion_de_la_herramienta_se_calcula_una_sola_vez(monkeypatch):
    consultas_mcp._definicion_en_cache.cache_clear()
    llamadas = []
    original = consultas_mcp._definicion_async

    async def contada():
        llamadas.append(1)
        return await original()

    monkeypatch.setattr(consultas_mcp, "_definicion_async", contada)
    a, b = consultas_mcp.definicion_para_ollama(), consultas_mcp.definicion_para_ollama()
    assert a == b and len(llamadas) == 1
    a.append("modificada")  # cambiar la copia no afecta a la siguiente consulta
    assert len(consultas_mcp.definicion_para_ollama()) == 1
