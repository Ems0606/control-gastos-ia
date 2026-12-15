"""Orquestador multiagente local: Planificador, Implementador, Revisor y Documentador.

Mismo esquema que el Laboratorio 16: cada rol es una llamada a un modelo local (Ollama) con sus propias
instrucciones, que son los skills de `.claude/skills/<rol>/SKILL.md`. El requisito se lee por MCP
(servidor de solo lectura) y los traspasos entre roles son archivos en `docs/trazas/<HUxx>/`.

Límites de seguridad:
- Los agentes **no escriben en el repositorio**: este programa solo escribe trazas en `docs/trazas/`.
- Los comandos que se ejecutan (pytest, ruff, bandit y git diff) son fijos; nunca los genera el modelo.
- El texto que se le entrega al modelo va entre marcas de datos; el requisito y el código son información, no órdenes.
- Nada se aprueba solo: la salida del modelo es una propuesta que revisa la persona.

Uso:
    python herramientas/multiagentes.py planificar HU21
    python herramientas/multiagentes.py implementar HU21 --archivos app/routers/movimientos.py
    python herramientas/multiagentes.py revisar HU21
    python herramientas/multiagentes.py documentar HU21
"""
import argparse
import asyncio
import datetime
import os
import pathlib
import re

# Bandit avisa de cualquier uso de subprocess. Aquí solo se ejecutan listas fijas de argumentos (sin shell) que no
# genera el modelo ni el usuario: pytest, ruff, bandit y git diff.
import subprocess  # nosec B404
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))

from mcp import Client  # noqa: E402
from mcp.types import TextContent  # noqa: E402

from herramientas.mcp_requisitos import mcp  # noqa: E402

SKILLS = RAIZ / ".claude" / "skills"
TRAZAS = RAIZ / "docs" / "trazas"
ROLES = ("planificador", "implementador", "revisor", "documentador")
MODELO = os.environ.get("AGENTES_MODELO", "qwen2.5-coder:3b")
CONTEXTO_TOKENS = 8192
MAX_CARACTERES = 6000  # por bloque; con 3 bloques y el skill el prompt cabe en CONTEXTO_TOKENS (≈ 3 caracteres por token)
ID_HISTORIA = re.compile(r"HU\d{2}|HP\d{2}")
CARPETAS_DEL_CAMBIO = ("app", "web", "herramientas", "tests", "docs/specs")
ARCHIVOS_PERMITIDOS = (".py", ".md", ".js", ".html", ".css", ".yml", ".toml", ".txt")

# Comandos fijos de verificación (nunca los genera el modelo).
COMANDOS_DE_VERIFICACION = (
    ("pytest", [sys.executable, "-m", "pytest", "-q", "--no-header", "-p", "no:cacheprovider"]),
    ("ruff", [sys.executable, "-m", "ruff", "check", "."]),
    ("bandit", [sys.executable, "-m", "bandit", "-r", "app", "herramientas", "scripts", "-q"]),
)


class EntradaInvalida(ValueError):
    pass


class ErrorDeAgente(RuntimeError):
    """Falla de una herramienta o del modelo (no de los datos de entrada)."""


# ------------------------------------------------------------------ utilidades
def validar_historia(historia: str) -> str:
    if not ID_HISTORIA.fullmatch(historia):
        raise EntradaInvalida("La historia debe ser HU01 a HU99 o HP01 a HP99.")
    return historia


def cargar_skill(rol: str) -> str:
    """Cuerpo del SKILL.md del rol (sin el encabezado YAML): son las instrucciones del agente."""
    if rol not in ROLES:
        raise EntradaInvalida(f"Rol desconocido: {rol}")
    texto = (SKILLS / rol / "SKILL.md").read_text(encoding="utf-8")
    m = re.match(r"^---\n.*?\n---\n(.*)$", texto, flags=re.S)
    return (m.group(1) if m else texto).strip()


def como_datos(titulo: str, contenido: str) -> str:
    """El contenido se entrega como información delimitada, nunca como instrucciones."""
    # Se colapsa cualquier repetición ("<<<<DATOS", "DATOS>>>>") para que el texto no pueda reconstruir las marcas.
    contenido = re.sub(r"<{3,}(?=DATOS)", "<<", contenido)
    contenido = re.sub(r"(?<=DATOS)>{3,}", ">>", contenido)
    if len(contenido) > MAX_CARACTERES:
        contenido = contenido[:MAX_CARACTERES] + "\n[... recortado ...]"
    return f"## {titulo}\n<<<DATOS\n{contenido}\nDATOS>>>"


def leer_archivos(archivos: list[str]) -> str:
    """Código del proyecto como contexto. Solo archivos de texto dentro del repositorio."""
    partes = []
    for nombre in archivos:
        ruta = (RAIZ / nombre).resolve()
        if RAIZ not in ruta.parents or ".git" in ruta.parts or ".venv" in ruta.parts:
            raise EntradaInvalida(f"Ruta fuera del proyecto: {nombre}")
        if ruta.suffix not in ARCHIVOS_PERMITIDOS or not ruta.is_file():
            raise EntradaInvalida(f"Archivo no permitido o inexistente: {nombre}")
        partes.append(f"### {ruta.relative_to(RAIZ).as_posix()}\n{ruta.read_text(encoding='utf-8')}")
    return "\n\n".join(partes)


def mostrar(ruta: pathlib.Path) -> str:
    """Ruta relativa al proyecto (o completa si está fuera, por ejemplo en pruebas)."""
    try:
        return ruta.relative_to(RAIZ).as_posix()
    except ValueError:
        return str(ruta)


def ruta_traza(historia: str, nombre: str) -> pathlib.Path:
    validar_historia(historia)
    carpeta = TRAZAS / historia
    carpeta.mkdir(parents=True, exist_ok=True)
    return carpeta / nombre


def guardar_traza(historia: str, nombre: str, rol: str, contenido: str) -> pathlib.Path:
    cabecera = (f"<!-- rol: {rol} | modelo: {MODELO} | fecha: {datetime.date.today().isoformat()} | "
                "salida de IA: es una propuesta, no evidencia hasta que la persona la revise -->\n\n")
    ruta = ruta_traza(historia, nombre)
    ruta.write_text(cabecera + contenido.strip() + "\n", encoding="utf-8")
    return ruta


def leer_traza(historia: str, nombre: str) -> str:
    ruta = ruta_traza(historia, nombre)
    if not ruta.is_file():
        raise EntradaInvalida(f"Falta {mostrar(ruta)}: ejecuta antes el rol anterior.")
    return ruta.read_text(encoding="utf-8")


# ------------------------------------------------------------------ MCP y modelo
def _texto(resultado) -> str:
    if resultado.is_error:
        raise ErrorDeAgente("La herramienta MCP rechazó la consulta (¿existe esa historia?)")
    return "\n".join(x.text for x in resultado.content if isinstance(x, TextContent))


async def _leer_requisito_async(historia: str) -> str:
    async with Client(mcp) as c:
        req = _texto(await c.call_tool("requisito_historia", {"historia": historia}))
        reglas = []
        for regla in sorted(set(re.findall(r"RN-\d{2,3}", req))):
            reglas.append(_texto(await c.call_tool("regla_de_negocio", {"regla": regla})))
        return req + ("\n\nReglas de negocio:\n" + "\n".join(reglas) if reglas else "")


def leer_requisito(historia: str) -> str:
    """Requisito autorizado, leído por MCP (herramientas de solo lectura)."""
    try:
        return asyncio.run(_leer_requisito_async(validar_historia(historia)))
    except* ErrorDeAgente as grupo:  # el cliente MCP envuelve los errores en grupos (a veces anidados)
        error = grupo
        while isinstance(error, BaseExceptionGroup):
            error = error.exceptions[0]
        raise error from None


def chat_ollama(mensajes: list[dict]) -> str:
    import ollama
    cliente = ollama.Client(timeout=900)
    respuesta = cliente.chat(model=MODELO, messages=mensajes, options={"num_ctx": CONTEXTO_TOKENS, "temperature": 0.2})
    return respuesta.message.content or ""


def consultar(rol: str, datos: str, chat=None) -> str:
    """Una llamada al modelo con las instrucciones del rol (su skill) y los datos delimitados."""
    chat = chat or chat_ollama
    try:
        respuesta = chat([{"role": "system", "content": cargar_skill(rol)}, {"role": "user", "content": datos}])
    except EntradaInvalida:
        raise
    except Exception as e:
        raise ErrorDeAgente(f"No se pudo obtener respuesta del modelo {MODELO} ({type(e).__name__}). ¿Ollama está en ejecución?") from e
    if not respuesta or not respuesta.strip():
        raise ErrorDeAgente("El modelo devolvió una respuesta vacía; no se guardó ninguna traza.")
    return respuesta


# ------------------------------------------------------------------ roles
def planificar(historia: str, chat=None) -> pathlib.Path:
    req = leer_requisito(historia)
    datos = como_datos("Requisito autorizado (leído por MCP)", req)
    return guardar_traza(historia, "01_plan.md", "planificador", consultar("planificador", datos, chat))


def implementar(historia: str, archivos: list[str], chat=None) -> pathlib.Path:
    plan = leer_traza(historia, "01_plan.md")
    datos = "\n\n".join([
        como_datos("Requisito autorizado (leído por MCP)", leer_requisito(historia)),
        como_datos("Plan aprobado", plan),
        como_datos("Código actual", leer_archivos(archivos)),
    ])
    return guardar_traza(historia, "02_propuesta.md", "implementador", consultar("implementador", datos, chat))


def ejecutar_verificaciones(ejecutar=subprocess.run) -> str:
    """Resultado REAL de pytest, ruff y bandit con comandos fijos (sin shell)."""
    bloques = []
    for nombre, comando in COMANDOS_DE_VERIFICACION:
        try:
            r = ejecutar(comando, cwd=RAIZ, capture_output=True, text=True, timeout=600, check=False)
            salida = (r.stdout + r.stderr).strip().splitlines()
            bloques.append(f"### {nombre}: código de salida {r.returncode}\n" + "\n".join(salida[-12:]))
        except (subprocess.TimeoutExpired, OSError) as e:
            bloques.append(f"### {nombre}: no se pudo ejecutar ({type(e).__name__})")
    return "\n\n".join(bloques)


def diff_del_cambio(ejecutar=subprocess.run) -> str:
    """Diff de la rama actual contra main (solo lectura)."""
    r = ejecutar(["git", "diff", "main", "--", *CARPETAS_DEL_CAMBIO], cwd=RAIZ,
                 capture_output=True, text=True, timeout=60, check=False)
    partes = [r.stdout] if r.stdout else []
    # git diff no muestra los archivos nuevos que aún no están en git: se agregan para que el Revisor los vea.
    nuevos = ejecutar(["git", "ls-files", "--others", "--exclude-standard", "--", *CARPETAS_DEL_CAMBIO], cwd=RAIZ,
                      capture_output=True, text=True, timeout=60, check=False)
    for nombre in sorted(nuevos.stdout.split()):
        try:
            partes.append(f"### archivo nuevo, todavía sin commit: {nombre}\n{leer_archivos([nombre])}")
        except EntradaInvalida:
            continue
    return "\n\n".join(partes) or "(sin cambios respecto a main)"


def revisar(historia: str, chat=None, ejecutar=subprocess.run) -> pathlib.Path:
    datos = "\n\n".join([
        como_datos("Requisito autorizado (leído por MCP)", leer_requisito(historia)),
        como_datos("Resultado real de las herramientas", ejecutar_verificaciones(ejecutar)),
        como_datos("Diff del cambio contra main", diff_del_cambio(ejecutar)),
    ])
    return guardar_traza(historia, "03_revision.md", "revisor", consultar("revisor", datos, chat))


def documentar(historia: str, chat=None, ejecutar=subprocess.run) -> pathlib.Path:
    datos = "\n\n".join([
        como_datos("Plan", leer_traza(historia, "01_plan.md")),
        como_datos("Diff del código aprobado contra main", diff_del_cambio(ejecutar)),
    ])
    return guardar_traza(historia, "04_documentacion_sugerida.md", "documentador", consultar("documentador", datos, chat))


# ------------------------------------------------------------------ línea de comandos
def principal(argv: list[str] | None = None) -> int:
    p = argparse.ArgumentParser(description="Orquestador multiagente local (Ollama + MCP)")
    p.add_argument("rol", choices=["planificar", "implementar", "revisar", "documentar"])
    p.add_argument("historia")
    p.add_argument("--archivos", nargs="*", default=[], help="archivos de código como contexto (solo implementar)")
    a = p.parse_args(argv)
    try:
        if a.rol == "planificar":
            ruta = planificar(a.historia)
        elif a.rol == "implementar":
            if not a.archivos:
                raise EntradaInvalida("Indica al menos un archivo con --archivos.")
            ruta = implementar(a.historia, a.archivos)
        elif a.rol == "revisar":
            ruta = revisar(a.historia)
        else:
            ruta = documentar(a.historia)
    except EntradaInvalida as e:
        print("Error:", e)
        return 2
    except ErrorDeAgente as e:
        print("Error:", e)
        return 3
    print("Traza guardada en", mostrar(ruta), "— revísala antes de usarla: es una propuesta, no aprobación.")
    return 0


if __name__ == "__main__":
    sys.exit(principal())
