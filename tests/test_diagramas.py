"""Los entregables de documentación existen, el diagrama final es un SVG válido y los enlaces del README apuntan a archivos reales."""
import pathlib
import re
import xml.dom.minidom

RAIZ = pathlib.Path(__file__).resolve().parent.parent


def test_el_diagrama_final_es_un_svg_valido_con_los_componentes_clave():
    ruta = RAIZ / "docs" / "diagrams" / "arquitectura_final.svg"
    xml.dom.minidom.parse(str(ruta))  # lanza una excepción si el XML está mal formado
    texto = ruta.read_text(encoding="utf-8")
    for componente in ("FastAPI", "SQLite", "Jev", "Ollama", "MCP", "Exportador", "Aprobación de la persona", "ruff"):
        assert componente in texto, componente
    assert "<title" in texto and "<desc" in texto  # accesible: título y descripción


def test_los_enlaces_relativos_del_readme_y_del_changelog_existen():
    for nombre in ("README.md", "CHANGELOG.md"):
        texto = (RAIZ / nombre).read_text(encoding="utf-8")
        for destino in re.findall(r"\]\((?!https?://|#)([^)#\s]+)", texto):
            assert (RAIZ / destino).exists(), f"{nombre} apunta a {destino}, que no existe"


def test_el_archivo_de_commits_de_agentes_existe_y_explica_la_convencion():
    texto = (RAIZ / "docs" / "commits-agentes.md").read_text(encoding="utf-8")
    assert "[agente:implementador]" in texto and "Sin etiqueta (aprobación y merges)" in texto and "scripts/commits_agentes.py" in texto
