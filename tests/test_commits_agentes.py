"""El archivo de commits de agentes se genera a partir del prefijo del mensaje (sin depender del historial real)."""
import importlib.util
import pathlib

RAIZ = pathlib.Path(__file__).resolve().parent.parent
_espec = importlib.util.spec_from_file_location("commits_agentes", RAIZ / "scripts" / "commits_agentes.py")
ca = importlib.util.module_from_spec(_espec)
_espec.loader.exec_module(ca)


def test_el_prefijo_identifica_el_rol_y_lo_demas_va_sin_etiqueta():
    assert ca.rol_de("[agente:implementador] HU21: exportar") == ("implementador", "HU21: exportar")
    assert ca.rol_de("[agente:revisor]  Revisión") == ("revisor", "Revisión")
    for asunto in ("HU21: exportar (#41)", "Aprobar especificaciones v1.0", "[agente:otro] algo", "agente:revisor sin corchetes", ""):
        assert ca.rol_de(asunto) is None, asunto


def test_el_documento_separa_agentes_y_sin_etiqueta_con_su_pr():
    commits = [("a" * 40, "[agente:planificador] Specs"), ("b" * 40, "[agente:implementador] Código | con barra"), ("c" * 40, "Specs (#23)")]
    texto = ca.generar(commits, {"a" * 40: "23", "b" * 40: "24"})
    assert "| planificador | 1 |" in texto and "| implementador | 1 |" in texto and "| revisor | 0 |" in texto
    assert "**Total de agentes** | **2**" in texto and "**Sin etiqueta (aprobación y merges)** | **1**" in texto
    assert "| `aaaaaaa` | planificador | Specs | #23 |" in texto and "| `bbbbbbb` | implementador | Código / con barra | #24 |" in texto
    assert "| `ccccccc` | sin etiqueta | Specs (#23) | — |" in texto  # un merge no está dentro de ningún PR: va sin número


def test_el_numero_de_pr_se_lee_del_asunto_del_merge():
    assert ca.PR.search("HU21: exportar movimientos (#41)").group(1) == "41" and ca.PR.search("sin número") is None
