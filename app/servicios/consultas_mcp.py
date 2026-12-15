"""Herramienta MCP de consulta de gastos, de SOLO LECTURA (RN-100, RN-101).

El asistente no toca la base de datos directamente: el modelo propone un filtro y la consulta pasa por una herramienta
MCP. El servidor se crea para UN usuario autenticado (su `usuario_id` queda fijo en la función), así que la herramienta
no puede devolver datos de otra persona aunque el filtro lo pida. La herramienta valida el filtro por su cuenta
(operación permitida, categoría existente, fechas reales) y ejecuta una consulta parametrizada.
"""
import asyncio
import functools
import json

from mcp import Client
from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError
from mcp.types import TextContent

NOMBRE_HERRAMIENTA = "consultar_gastos"


def crear_servidor(db, usuario_id: int) -> MCPServer:
    from app.servicios import asistente  # importación diferida: asistente usa este módulo

    servidor = MCPServer("ConsultasGastos")

    @servidor.tool(name=NOMBRE_HERRAMIENTA)
    def consultar_gastos(operacion: str, desde: str, hasta: str, tipo: str = "gasto", categoria: str | None = None) -> str:
        """Consulta de solo lectura de los gastos o ingresos del usuario autenticado.

        operacion: suma, conteo, promedio o lista. tipo: gasto o ingreso. categoria: nombre de una categoría
        existente o nulo para todas. desde y hasta: fechas AAAA-MM-DD (ambas incluidas).
        """
        try:
            filtro = asistente.validar_filtro(
                db, usuario_id, {"operacion": operacion, "tipo": tipo, "categoria": categoria, "desde": desde, "hasta": hasta})
            return json.dumps(asistente.ejecutar(db, usuario_id, filtro), ensure_ascii=False)
        except asistente.PreguntaFueraDeAlcance as e:
            raise ToolError(str(e)) from e

    return servidor


def _texto(resultado) -> str:
    return "\n".join(x.text for x in resultado.content if isinstance(x, TextContent))


async def _consultar_async(db, usuario_id: int, filtro: dict) -> dict:
    async with Client(crear_servidor(db, usuario_id)) as cliente:
        r = await cliente.call_tool(NOMBRE_HERRAMIENTA, {k: filtro[k] for k in ("operacion", "tipo", "categoria", "desde", "hasta")})
        if r.is_error:
            mensaje = _texto(r)
            if not mensaje or mensaje.startswith("Error executing tool"):  # fallo interno: no se muestra el detalle
                mensaje = "La consulta no se pudo ejecutar"
            raise ErrorDeConsulta(mensaje)
        return json.loads(_texto(r))


class ErrorDeConsulta(Exception):
    pass


def consultar(db, usuario_id: int, filtro: dict) -> dict:
    """Ejecuta el filtro (ya validado) a través de la herramienta MCP."""
    try:
        return asyncio.run(_consultar_async(db, usuario_id, filtro))
    except Exception as e:
        error = e
        while isinstance(error, BaseExceptionGroup):
            error = error.exceptions[0]
        if isinstance(error, ErrorDeConsulta):
            raise error from None
        raise ErrorDeConsulta("La consulta no se pudo ejecutar") from None


async def _definicion_async() -> list[dict]:
    async with Client(crear_servidor(None, 0)) as cliente:
        herramientas = (await cliente.list_tools()).tools
        return [{"type": "function", "function": {"name": t.name, "description": t.description or "", "parameters": t.input_schema}}
                for t in herramientas]


@functools.lru_cache(maxsize=1)
def _definicion_en_cache() -> str:
    return json.dumps(asyncio.run(_definicion_async()))


def definicion_para_ollama() -> list[dict]:
    """La definición de la herramienta MCP en el formato de tool calling de Ollama (la misma fuente de verdad).

    Nunca cambia mientras corre la app, por eso se calcula una vez.
    """
    return json.loads(_definicion_en_cache())
