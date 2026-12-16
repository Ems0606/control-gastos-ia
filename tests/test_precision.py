import importlib.util
import pathlib
import re

from app.servicios import ia
from herramientas import evaluacion_categorizacion as ev

RAIZ = pathlib.Path(__file__).resolve().parent.parent
FILAS = ev.cargar()


class Falso:
    def __init__(self, respuestas):
        self.respuestas = respuestas

    def clasificar(self, descripcion, catalogo):
        return self.respuestas.get(descripcion)


def test_el_conjunto_etiquetado_es_valido():  # AC20.1
    assert 50 <= len(FILAS) <= 100
    assert len({d for d, _ in FILAS}) == len(FILAS), "hay descripciones repetidas"
    categorias = set(ia.CATALOGO_POR_DEFECTO)
    assert {c for _, c in FILAS} <= categorias
    assert len({c for _, c in FILAS}) >= 8, "el conjunto debe cubrir la mayoría de las categorías"
    assert all(d and c for d, c in FILAS)


def test_solo_reglas_nunca_asigna_mal_sin_avisar():  # AC20.2
    m = ev.metricas(ev.evaluar(FILAS))
    assert m["errores_sin_aviso"] == 0 and m["precision_de_lo_asignado"] == 1.0
    assert 0.1 <= m["cobertura"] <= 0.4  # las reglas son pocas: la mayoría va a revisión
    assert m["a_revision"] == m["total"] - m["asignadas_solas"]


def test_una_subcategoria_cuenta_como_su_categoria_de_primer_nivel():
    r = ev.evaluar([("Uber viaje al centro", "Transporte"), ("Netflix mensual", "Suscripciones")])
    assert [x["obtenido"] for x in r] == ["Transporte", "Suscripciones"] and all(x["correcto"] for x in r)


def test_con_ia_se_mide_lo_que_la_ia_decide():  # AC20.2
    fake = Falso({"Panadería San Judas": ("Comida", 0.95), "Sushi Tokio": ("Salud", 0.9), "Pizzería Nonna": ("Comida", 0.6)})
    filas = [("Panadería San Judas", "Comida"), ("Sushi Tokio", "Comida"), ("Pizzería Nonna", "Comida")]
    r = {x["descripcion"]: x for x in ev.evaluar(filas, fake)}
    assert r["Panadería San Judas"]["correcto"] and not r["Panadería San Judas"]["revision"]
    assert not r["Sushi Tokio"]["correcto"] and not r["Sushi Tokio"]["revision"]  # error sin aviso
    assert r["Pizzería Nonna"]["revision"] and r["Pizzería Nonna"]["obtenido"] == "Otros"  # confianza baja
    m = ev.metricas(list(r.values()))
    assert m["asignadas_solas"] == 2 and m["errores_sin_aviso"] == 1 and m["precision_de_lo_asignado"] == 0.5
    assert m["a_revision"] == 1 and m["revision_con_categoria_correcta"] == 0


def test_las_metricas_no_fallan_con_listas_vacias():
    m = ev.metricas([])
    assert m["total"] == 0 and m["exactitud"] == 0.0 and m["precision_de_lo_asignado"] is None
    assert ev.porcentaje(None) == "sin datos" and ev.porcentaje(0.984) == "98.4 %"


def test_el_informe_incluye_resultados_y_limites():  # AC20.3
    sin = ev.informe_markdown(ev.evaluar(FILAS), None, None, None, "2026-12-14")
    assert "No se midió: no había una clave" in sin and "Límites de esta medición" in sin
    fake = Falso({d: (c, 0.9) for d, c in FILAS})
    con = ev.informe_markdown(ev.evaluar(FILAS), ev.evaluar(FILAS, fake), "jev-x", [("inusual: x", 0.8), ("inusual: y", None)], "2026-12-14")
    assert "Reglas + Jev (jev-x)" in con and "| inusual: x | 0.80 |" in con and "sin respuesta válida" in con
    assert "Gastos donde la categoría final no coincide" in con and "Ninguno." in con


def test_el_informe_publicado_corresponde_al_conjunto_actual():  # AC20.3
    informe = (RAIZ / "docs" / "precision-categorizacion.md").read_text(encoding="utf-8")
    assert f"**{len(FILAS)} gastos sintéticos escritos y etiquetados por la IA**" in informe
    assert "Límites de esta medición" in informe and "Solo reglas" in informe and "Reglas + Jev (jev-" in informe


def test_el_script_de_medicion_existe_y_se_puede_importar():
    espec = importlib.util.spec_from_file_location("precision", RAIZ / "scripts" / "precision_categorizacion.py")
    modulo = importlib.util.module_from_spec(espec)
    espec.loader.exec_module(modulo)
    assert callable(modulo.main) and len(modulo.ALERTAS_DE_PRUEBA) >= 4


def test_ningun_archivo_del_repositorio_contiene_una_clave_de_api():
    patron = re.compile(r"apikey_[0-9a-f]{16,}")
    excluidos = {".venv", ".git", "data", "__pycache__", ".pytest_cache", ".ruff_cache"}
    for ruta in RAIZ.rglob("*"):
        if ruta.is_file() and not (excluidos & set(ruta.relative_to(RAIZ).parts)) and ruta.suffix in {
                ".py", ".md", ".txt", ".json", ".yml", ".yaml", ".toml", ".js", ".html", ".css", ".csv", ".tsv", ".webmanifest"}:
            assert not patron.search(ruta.read_text(encoding="utf-8", errors="ignore")), f"posible clave en {ruta}"


def test_el_conjunto_etiquetado_no_trae_correos_ni_numeros_largos():
    texto = (RAIZ / "tests" / "data" / "etiquetados.csv").read_text(encoding="utf-8")
    assert "@" not in texto and not re.search(r"\d{4}", texto)  # ni correos ni números largos


def test_el_informe_aclara_los_limites_de_la_medicion():  # AC20.3
    texto = ev.informe_markdown(ev.evaluar(FILAS), None, None, None, "2026-12-14")
    assert "varían un poco entre corridas" in texto and "«Otros»" in texto


def test_correr_sin_clave_no_borra_el_resultado_real_publicado(tmp_path, monkeypatch):
    espec = importlib.util.spec_from_file_location("precision2", RAIZ / "scripts" / "precision_categorizacion.py")
    modulo = importlib.util.module_from_spec(espec)
    espec.loader.exec_module(modulo)
    informe = tmp_path / "docs" / "precision-categorizacion.md"
    informe.parent.mkdir()
    informe.write_text("## Reglas + Jev (jev-1.14.0)\nresultado real", encoding="utf-8")
    monkeypatch.setattr(modulo.ev, "RAIZ", tmp_path)
    monkeypatch.delenv("JEV_API_KEY", raising=False)
    assert modulo.main() == 0
    assert informe.read_text(encoding="utf-8") == "## Reglas + Jev (jev-1.14.0)\nresultado real"
    informe.write_text("sin resultado de Jev", encoding="utf-8")  # si no había resultado real, sí se escribe
    modulo.main()
    assert "No se midió: no había una clave" in informe.read_text(encoding="utf-8")
