"""Mide la precisión de la categorización contra un conjunto de gastos etiquetados a mano.

Corre la misma función que usa la app (`categorizar`) sobre una base vacía, así que el resultado es
el de las reglas generales (y, si se pasa un clasificador, el de reglas + IA). Los datos son sintéticos.
"""
import csv
import pathlib

from app.db import conectar
from app.servicios.categorizacion import categorizar

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CONJUNTO = RAIZ / "tests" / "data" / "etiquetados.csv"


def cargar(ruta: pathlib.Path = CONJUNTO) -> list[tuple[str, str]]:
    with ruta.open(encoding="utf-8", newline="") as f:
        return [(r["descripcion"].strip(), r["categoria"].strip()) for r in csv.DictReader(f)]


def evaluar(filas: list[tuple[str, str]], clasificador=None) -> list[dict]:
    """Categoriza cada descripción en una base vacía y compara con la categoría esperada."""
    con = conectar(":memory:")
    con.execute("INSERT INTO usuario (correo, hash_contrasena) VALUES ('evaluacion@ejemplo.com', 'x')")
    resultados = []
    for descripcion, esperado in filas:
        cid, origen, confianza, revision = categorizar(con, 1, descripcion, clasificador)
        # una subcategoría (por ejemplo Transporte > Uber) cuenta como su categoría de primer nivel
        obtenido = con.execute(
            "SELECT COALESCE(p.nombre, c.nombre) AS nombre FROM categoria c LEFT JOIN categoria p ON p.id = c.padre_id WHERE c.id = ?",
            (cid,)).fetchone()["nombre"]
        resultados.append({"descripcion": descripcion, "esperado": esperado, "obtenido": obtenido, "origen": origen,
                           "confianza": confianza, "revision": bool(revision), "correcto": obtenido == esperado})
    con.close()
    return resultados


def metricas(resultados: list[dict]) -> dict:
    """Exactitud global y, sobre todo, qué pasa con lo que la app asigna sola (sin pedir revisión)."""
    total = len(resultados)
    auto = [r for r in resultados if not r["revision"]]
    auto_ok = [r for r in auto if r["correcto"]]
    revision = [r for r in resultados if r["revision"]]
    return {
        "total": total,
        "exactitud": sum(r["correcto"] for r in resultados) / total if total else 0.0,
        "asignadas_solas": len(auto),
        "cobertura": len(auto) / total if total else 0.0,
        "precision_de_lo_asignado": len(auto_ok) / len(auto) if auto else None,
        "errores_sin_aviso": len(auto) - len(auto_ok),
        "a_revision": len(revision),
        "revision_con_categoria_correcta": sum(r["correcto"] for r in revision),
    }


def por_categoria(resultados: list[dict]) -> dict[str, tuple[int, int]]:
    tabla: dict[str, list[int]] = {}
    for r in resultados:
        t = tabla.setdefault(r["esperado"], [0, 0])
        t[0] += 1
        t[1] += r["correcto"]
    return {k: (v[1], v[0]) for k, v in tabla.items()}


def porcentaje(x: float | None) -> str:
    return "sin datos" if x is None else f"{x * 100:.1f} %"


def _tabla_metricas(m: dict) -> list[str]:
    return [
        f"| Gastos evaluados | {m['total']} |",
        f"| Exactitud (la categoría final coincide con la esperada) | {porcentaje(m['exactitud'])} |",
        f"| Asignados solos, sin pedir revisión (cobertura) | {m['asignadas_solas']} ({porcentaje(m['cobertura'])}) |",
        f"| **Precisión de lo asignado solo** | **{porcentaje(m['precision_de_lo_asignado'])}** |",
        f"| Errores sin aviso (asignados solos y equivocados) | {m['errores_sin_aviso']} |",
        f"| Enviados a revisión manual | {m['a_revision']} |",
    ]


def informe_markdown(solo_reglas: list[dict], con_jev: list[dict] | None, version_jev: str | None,
                     prioridades: list[tuple[str, float | None]] | None, fecha: str) -> str:
    n = len(solo_reglas)
    s = ["# Precisión de la categorización", "",
         f"Medida el {fecha} con **{n} gastos sintéticos etiquetados a mano** (`tests/data/etiquetados.csv`) "
         "y la misma función que usa la app. Se generó con `python scripts/precision_categorizacion.py`.", "",
         "«Asignado solo» significa que la app puso la categoría sin pedir revisión. "
         "Lo importante es la **precisión de lo asignado solo**: "
         "un gasto enviado a revisión no es un error, un gasto asignado mal y sin aviso sí lo es.", "",
         "## Solo reglas (sin IA)", "", "| Medida | Resultado |", "| --- | --- |", *_tabla_metricas(metricas(solo_reglas)), ""]
    if con_jev is None:
        s += ["## Reglas + Jev", "", "No se midió: no había una clave de Jev (`JEV_API_KEY`).", ""]
    else:
        s += [f"## Reglas + Jev ({version_jev or 'versión no registrada'})", "",
              "| Medida | Resultado |", "| --- | --- |", *_tabla_metricas(metricas(con_jev)), ""]
        usados = [r for r in con_jev if r["origen"] == "ia"]
        if usados:
            confs = sorted(r["confianza"] for r in usados if r["confianza"] is not None)
            s += [f"Jev se consultó en {len(usados)} gastos (los que ninguna regla reconoció). "
                  f"Su confianza fue de {confs[0]:.2f} a {confs[-1]:.2f}, con mediana {confs[len(confs) // 2]:.2f}.", ""]
        s += ["### Por categoría (aciertos de reglas + Jev)", "", "| Categoría esperada | Aciertos |", "| --- | --- |"]
        for cat, (ok, tot) in sorted(por_categoria(con_jev).items()):
            s.append(f"| {cat} | {ok} de {tot} |")
        s.append("")
        fallos = [r for r in con_jev if not r["correcto"]]
        s += ["### Gastos donde la categoría final no coincide", ""]
        if fallos:
            s += ["| Descripción | Esperada | Obtenida | Origen | Confianza | Revisión |", "| --- | --- | --- | --- | --- | --- |"]
            for r in fallos:
                c = f"{r['confianza']:.2f}" if r["confianza"] is not None else "—"
                rev = "sí" if r["revision"] else "no"
                s.append(f"| {r['descripcion']} | {r['esperado']} | {r['obtenido']} | {r['origen']} | {c} | {rev} |")
        else:
            s.append("Ninguno.")
        s.append("")
    if prioridades:
        s += ["## Prioridad de alertas con Jev (`noul`)", "", "| Alerta enviada a Jev | Prioridad |", "| --- | --- |"]
        for texto, p in prioridades:
            s.append(f"| {texto} | {f'{p:.2f}' if p is not None else 'sin respuesta válida'} |")
        s.append("")
    s += ["## Límites de esta medición", "",
          f"- Son {n} descripciones inventadas por quien desarrolló la app; no son gastos reales ni una muestra representativa.",
          "- Las reglas generales son pocas y se escribieron mirando categorías comunes, "
          "así que su precisión se mide sobre ejemplos parecidos a ellas.",
          "- Jev puede variar entre versiones (`jev-latest` es un alias); el resultado vale para la versión indicada.",
          "- Las respuestas de Jev varían un poco entre corridas (la misma consulta puede dar una confianza distinta), "
          "así que una corrida es una muestra y no un valor fijo.",
          "- Tres de los gastos esperados son «Otros»: la app siempre los manda a revisión, de modo que cuentan como categoría correcta "
          "pero nunca como asignados solos.", ""]
    return "\n".join(s)
