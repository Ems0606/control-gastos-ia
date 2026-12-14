import asyncio
import pathlib
import re

import pytest

pytest.importorskip("mcp")

from mcp import Client  # noqa: E402
from mcp.types import TextContent  # noqa: E402

from herramientas.mcp_requisitos import mcp  # noqa: E402


def llamar(nombre, argumentos=None):
    async def _():
        async with Client(mcp) as c:
            r = await c.call_tool(nombre, argumentos or {})
            return r.is_error, "\n".join(x.text for x in r.content if isinstance(x, TextContent))
    return asyncio.run(_())


def test_el_servidor_solo_expone_herramientas_de_lectura():
    async def _():
        async with Client(mcp) as c:
            return {t.name for t in (await c.list_tools()).tools}
    assert asyncio.run(_()) == {"listar_historias", "requisito_historia", "regla_de_negocio"}


def test_listar_historias():
    error, texto = llamar("listar_historias")
    assert not error and len(texto.splitlines()) == 22 and "HU07" in texto and "HP01" in texto


def test_requisito_de_una_historia_incluye_criterios_y_reglas():
    error, texto = llamar("requisito_historia", {"historia": "HU07"})
    assert not error and "AC07.2" in texto and "RN-40 a RN-44" in texto  # requisito autorizado leído por MCP


def test_regla_de_negocio():
    error, texto = llamar("regla_de_negocio", {"regla": "RN-42"})
    assert not error and "huella" in texto


@pytest.mark.parametrize("nombre,args", [
    ("requisito_historia", {"historia": "../../etc/passwd"}),
    ("requisito_historia", {"historia": "HU99"}),
    ("requisito_historia", {"historia": "HU1"}),
    ("requisito_historia", {"historia": "HU07; rm -rf /"}),
    ("regla_de_negocio", {"regla": "../README.md"}),
    ("regla_de_negocio", {"regla": "RN-999"}),
])
def test_identificadores_invalidos_se_rechazan(nombre, args):
    error, _ = llamar(nombre, args)
    assert error


def test_el_servidor_no_escribe_ni_ejecuta_nada():
    fuente = (pathlib.Path(__file__).resolve().parent.parent / "herramientas" / "mcp_requisitos.py").read_text(encoding="utf-8")
    codigo = re.sub(r'""".*?"""', "", fuente, flags=re.S)
    for prohibido in ("write_text", "write_bytes", "open(", "subprocess", "os.system", "unlink", "rmdir", "shutil", "eval(", "exec("):
        assert prohibido not in codigo, prohibido


def test_los_identificadores_con_salto_de_linea_se_rechazan():
    error, _ = llamar("requisito_historia", {"historia": "HU07\n"})
    assert error


def test_la_verificacion_expande_los_rangos_de_reglas():
    import importlib.util
    ruta = pathlib.Path(__file__).resolve().parent.parent / "scripts" / "verificar_requisitos_mcp.py"
    espec = importlib.util.spec_from_file_location("verificar", ruta)
    mod = importlib.util.module_from_spec(espec)
    espec.loader.exec_module(mod)
    assert mod.reglas_citadas("Reglas citadas: RN-40 a RN-44, RN-60") == ["RN-40", "RN-41", "RN-42", "RN-43", "RN-44", "RN-60"]
