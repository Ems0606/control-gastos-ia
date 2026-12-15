"""Genera docs/trazabilidad.md: historia -> criterio de aceptación -> pruebas que lo citan.

Una prueba "cita" un criterio cuando su código o su comentario incluye el identificador (por ejemplo AC07.2).
Uso: python scripts/trazabilidad.py
"""
import ast
import pathlib
import re

RAIZ = pathlib.Path(__file__).resolve().parent.parent
SPEC = (RAIZ / "docs/specs/acceptance-criteria.md").read_text(encoding="utf-8")


def criterios():
    historias = {}
    for linea in SPEC.splitlines():
        m = re.match(r"\| (HU\d+) \| (.+?) \| (\w) \| (.+?) \|", linea)
        if not m:
            continue
        hu, historia, pri, acs = m.groups()
        historias[hu] = {"historia": historia, "pri": pri,
                         "ac": {a: t.strip().rstrip(".") for a, t in
                                (x.split(" ", 1) for x in re.split(r"\s+(?=AC\d+\.\d+ )", acs.strip()) if " " in x)}}
    return historias


def pruebas_por_criterio():
    encontrados: dict[str, set] = {}
    for archivo in sorted((RAIZ / "tests").glob("test_*.py")):
        texto = archivo.read_text(encoding="utf-8")
        lineas = texto.splitlines()
        for nodo in ast.walk(ast.parse(texto)):
            if isinstance(nodo, ast.FunctionDef) and nodo.name.startswith("test_"):
                inicio = min([d.lineno for d in nodo.decorator_list] + [nodo.lineno])
                cuerpo = "\n".join(lineas[inicio - 1: nodo.end_lineno])
                previas = lineas[inicio - 2] if inicio >= 2 else ""
                for ac in set(re.findall(r"AC\d+\.\d+", cuerpo + previas)):
                    encontrados.setdefault(ac, set()).add(f"{archivo.name}::{nodo.name}")
    return encontrados


def main():
    hist, pruebas = criterios(), pruebas_por_criterio()
    total = sum(len(h["ac"]) for h in hist.values())
    cubiertos = sum(1 for h in hist.values() for ac in h["ac"] if ac in pruebas)
    salida = ["# Trazabilidad: historia → criterio → pruebas", "",
              "Generado por `scripts/trazabilidad.py` a partir de `docs/specs/acceptance-criteria.md` "
              "y de los comentarios `ACxx.y` en `tests/`.", "",
              f"**Criterios de aceptación con al menos una prueba que los cita: {cubiertos} de {total}.** "
              "Citar un criterio no demuestra por sí solo que se verifique bien; "
              "por eso cada PR pasó además por la revisión del Revisor.", ""]
    for hu, h in hist.items():
        salida += [f"## {hu}: {h['historia']}", ""]
        salida += ["| Criterio | Pruebas |", "| --- | --- |"]
        for ac, texto in h["ac"].items():
            ps = sorted(pruebas.get(ac, []))
            if ps:
                celda = "<br>".join(f"`{p}`" for p in ps[:4]) + (f"<br>(+{len(ps) - 4} más)" if len(ps) > 4 else "")
            else:
                celda = "**sin prueba que lo cite**"
            salida.append(f"| {ac} {texto.strip()} | {celda} |")
        salida.append("")
    (RAIZ / "docs/trazabilidad.md").write_text("\n".join(salida), encoding="utf-8")
    print(f"{cubiertos}/{total} criterios con al menos una prueba que los cita")
    for h in hist.values():
        for ac in h["ac"]:
            if ac not in pruebas:
                print("  sin prueba:", ac)


if __name__ == "__main__":
    main()
