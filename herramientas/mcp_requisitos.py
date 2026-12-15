"""Servidor MCP de requisitos: SOLO LECTURA.

Entrega a los agentes (por ejemplo al Planificador) el requisito autorizado de cada historia,
sus criterios de aceptación y las reglas de negocio que cita, leyendo `docs/specs/`.
No escribe archivos, no ejecuta comandos y no recibe rutas: solo identificadores validados.
La salida es un dato para el agente, no una orden.
"""
import pathlib
import re

from mcp.server import MCPServer
from mcp.server.mcpserver.exceptions import ToolError

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SPEC = RAIZ / "docs" / "specs"

mcp = MCPServer("RequisitosGastos")

ID_HISTORIA = re.compile(r"^(HU|HP)\d{2}$")
ID_REGLA = re.compile(r"^RN-\d{2,3}$")


def _leer(nombre: str) -> str:
    return (SPEC / nombre).read_text(encoding="utf-8")


def _filas_de_historias() -> dict[str, list[str]]:
    filas = {}
    for linea in _leer("acceptance-criteria.md").splitlines():
        m = re.match(r"\| ((?:HU|HP)\d{2}) \| (.+) \|\s*$", linea)
        if m:
            filas[m.group(1)] = [c.strip() for c in m.group(2).split(" | ")]
    return filas


@mcp.tool()
def listar_historias() -> str:
    """Lista las historias de usuario (HUxx) y del proceso (HPxx) con su prioridad."""
    salida = []
    for id_, c in _filas_de_historias().items():
        pri = c[1] if id_.startswith("HU") and len(c) > 1 else "proceso"
        salida.append(f"{id_} [{pri}] {c[0]}")
    return "\n".join(salida)


@mcp.tool()
def requisito_historia(historia: str) -> str:
    """Devuelve la historia, sus criterios de aceptación y las reglas de negocio citadas. Ejemplo: HU07."""
    if not ID_HISTORIA.fullmatch(historia):
        raise ToolError("Identificador inválido. Use HU01 a HU19 o HP01 a HP03.")
    filas = _filas_de_historias()
    if historia not in filas:
        raise ToolError(f"No existe la historia {historia}.")
    c = filas[historia]
    texto = f"{historia}: {c[0]}\nCriterios: {c[2] if historia.startswith('HU') else c[1]}"
    reglas = c[3] if historia.startswith("HU") and len(c) > 3 else ""
    if reglas.strip():
        texto += f"\nReglas citadas: {reglas}"
    return texto


@mcp.tool()
def regla_de_negocio(regla: str) -> str:
    """Devuelve el texto de una regla de negocio. Ejemplo: RN-42."""
    if not ID_REGLA.fullmatch(regla):
        raise ToolError("Identificador inválido. Use el formato RN-42.")
    for linea in _leer("business-rules.md").splitlines():
        if linea.startswith(f"- **{regla}**"):
            return linea[2:]
    raise ToolError(f"No existe la regla {regla}.")
