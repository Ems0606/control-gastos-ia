"""Genera docs/commits-agentes.md: qué commits hizo un agente de IA y cuáles son aprobaciones o merges.

La identificación sale del prefijo del mensaje ([agente:rol]); los commits sin prefijo son la aprobación de las
especificaciones y los merges, que Claude Code ejecuta con la cuenta de la persona por delegación suya. Solo lee
el historial de git; no modifica nada más que el archivo.

Uso:  python scripts/commits_agentes.py
"""
import pathlib
import re

# Bandit avisa de cualquier uso de subprocess. Aquí solo se ejecuta `git` con argumentos fijos (sin shell) que no vienen
# de ningún usuario ni de un modelo.
import subprocess  # nosec B404
import sys

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SALIDA = RAIZ / "docs" / "commits-agentes.md"
ROLES = ("planificador", "implementador", "revisor", "documentador")
PREFIJO = re.compile(r"^\[agente:(" + "|".join(ROLES) + r")\]\s*(.*)$")
PR = re.compile(r"\(#(\d+)\)\s*$")


def rol_de(asunto: str):
    """Devuelve (rol, resto del mensaje) si el commit es de un agente; None si no es de un agente."""
    m = PREFIJO.match(asunto)
    return (m.group(1), m.group(2)) if m else None


def git(*args: str) -> str:
    comando = ["git", *args]
    return subprocess.run(comando, cwd=RAIZ, capture_output=True, text=True, encoding="utf-8", check=True).stdout  # nosec B603 B607


def prs_por_commit() -> dict:
    """Asocia cada commit con el Pull Request en el que entró, a partir de los merges «(#N)» de main."""
    mapa = {}
    for linea in git("log", "--merges", "--first-parent", "--format=%H|%P|%s").splitlines():
        _, padres, asunto = linea.split("|", 2)
        m = PR.search(asunto)
        p = padres.split()
        if m and len(p) == 2:
            for c in git("rev-list", f"{p[0]}..{p[1]}").split():
                mapa.setdefault(c, m.group(1))
    return mapa


def tabla(filas) -> str:
    cabecera = ["| Commit | Rol | Cambio | PR |", "| --- | --- | --- | --- |"]
    return "\n".join(cabecera + [f"| `{c}` | {r} | {a} | {pr} |" for c, r, a, pr in filas])


ENCABEZADO = """# Quién hizo cada commit

Cada commit se identifica por el prefijo de su mensaje:

- `[agente:planificador]`, `[agente:implementador]`, `[agente:revisor]`, `[agente:documentador]`: el trabajo lo produjo
  un agente de IA (Claude Code o, en la HU21, un modelo local con Ollama); cada PR pasó por una revisión de código
  y por el CI antes del merge.
- Sin prefijo: mi aprobación de las especificaciones y el commit que cierra cada Pull Request (el merge), que
  Claude Code ejecuta con mi cuenta de GitHub por la aprobación que le delegué (CI en verde y revisión sin
  hallazgos importantes). Ese commit reúne el contenido del PR, cuyo trabajo de agente está etiquetado en los
  commits con prefijo de la propia rama.

Todos los commits usan mi cuenta de GitHub; el prefijo, y no el autor del commit, es lo que los distingue.
La convención y la bitácora de lo que cada agente propuso y se rechazó están en el
[AI Development Log](ai-development-log.md). Las salidas reales de los agentes locales de la HU21 están en
[`docs/trazas/HU21/`](trazas/HU21/).

Este archivo lo genera `python scripts/commits_agentes.py` a partir del historial de git; para actualizarlo,
ejecútalo desde `main` y con el historial completo (no desde una rama ni desde un clon superficial).
"""


def generar(commits, prs) -> str:
    """commits: [(sha, asunto)] del más antiguo al más reciente; prs: {sha: número de PR}."""
    agentes, persona = [], []
    for sha, asunto in commits:
        pr = f"#{prs[sha]}" if sha in prs else "—"
        corto = sha[:7]
        hallado = rol_de(asunto)
        if hallado:
            agentes.append((corto, hallado[0], hallado[1].replace("|", "/"), pr))
        else:
            persona.append((corto, "sin etiqueta", asunto.replace("|", "/"), pr))
    conteo = "\n".join(f"| {rol} | {sum(1 for f in agentes if f[1] == rol)} |" for rol in ROLES)
    return f"""{ENCABEZADO}
## Resumen

| Rol del agente | Commits |
| --- | --- |
{conteo}
| **Total de agentes** | **{len(agentes)}** |
| **Sin etiqueta (aprobación y merges)** | **{len(persona)}** |

## Commits de agentes

{tabla(agentes)}

## Commits sin etiqueta (aprobación y merges)

{tabla(persona)}
"""


def principal() -> int:
    commits = [tuple(linea.split("|", 1)) for linea in git("log", "--reverse", "--format=%H|%s").splitlines()]
    SALIDA.write_text(generar(commits, prs_por_commit()), encoding="utf-8", newline="\n")
    print("Escrito", SALIDA.relative_to(RAIZ))
    return 0


if __name__ == "__main__":
    sys.exit(principal())
