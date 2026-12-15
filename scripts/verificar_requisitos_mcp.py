"""Rol Planificador: lee cada requisito por MCP (transporte en memoria) y comprueba que tenga criterios
de aceptación y que cada regla citada exista. Termina con código distinto de cero si algo falta.

Uso: python scripts/verificar_requisitos_mcp.py
"""
import asyncio
import pathlib
import re
import sys

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent.parent))

from mcp import Client
from mcp.types import TextContent

from herramientas.mcp_requisitos import mcp


def texto(resultado) -> str:
    if resultado.is_error:
        raise RuntimeError("Falló la herramienta MCP")
    return "\n".join(x.text for x in resultado.content if isinstance(x, TextContent))


def reglas_citadas(texto: str) -> list[str]:
    """Reglas nombradas en el texto, expandiendo rangos como «RN-40 a RN-44»."""
    ids = set(re.findall(r"RN-\d{2,3}", texto))
    for a, b in re.findall(r"RN-(\d{2,3}) a RN-(\d{2,3})", texto):
        ids.update(f"RN-{n:02d}" for n in range(int(a), int(b) + 1))
    return sorted(ids)


async def main() -> int:
    problemas = 0
    async with Client(mcp) as c:
        lista = texto(await c.call_tool("listar_historias", {}))
        ids = [linea.split(" ")[0] for linea in lista.splitlines()]
        print(f"Historias leídas por MCP: {len(ids)}")
        for id_ in ids:
            req = texto(await c.call_tool("requisito_historia", {"historia": id_}))
            criterios = re.findall(r"AC\d+\.\d+|Criterios:", req)
            if not criterios:
                print(f"  {id_}: sin criterios")
                problemas += 1
            for regla in reglas_citadas(req):
                r = await c.call_tool("regla_de_negocio", {"regla": regla})
                if r.is_error:
                    print(f"  {id_}: la regla {regla} no existe")
                    problemas += 1
            print(f"  {id_}: OK ({len(criterios)} criterios)")
    print("Sin problemas" if not problemas else f"{problemas} problema(s)")
    return 1 if problemas else 0


if __name__ == "__main__":
    sys.exit(asyncio.run(main()))
