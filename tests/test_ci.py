import importlib.util
import pathlib
import subprocess
import sys

import pytest

RAIZ = pathlib.Path(__file__).resolve().parent.parent
CI = (RAIZ / ".github" / "workflows" / "ci.yml").read_text(encoding="utf-8")


def test_el_ci_corre_ruff_bandit_y_las_pruebas_en_cada_cambio():
    assert "pull_request:" in CI and "python -m ruff check ." in CI
    assert "python -m bandit -r app herramientas scripts" in CI and "python -m pytest" in CI
    # la revisión automática va antes de las pruebas y el empaquetado depende de que todo pase
    assert CI.index("ruff check") < CI.index("bandit") < CI.index("pytest")
    assert "needs: test" in CI


def test_las_herramientas_de_revision_estan_en_los_requisitos_de_desarrollo():
    dev = (RAIZ / "requirements-dev.txt").read_text(encoding="utf-8")
    assert "ruff" in dev and "bandit" in dev and "-r requirements.txt" in dev


def test_la_configuracion_de_ruff_existe_y_justifica_sus_excepciones():
    cfg = (RAIZ / "ruff.toml").read_text(encoding="utf-8")
    assert "select" in cfg and "line-length" in cfg
    assert "extend-immutable-calls" in cfg  # FastAPI: Depends() en valores por defecto


def test_las_exclusiones_de_bandit_tienen_justificacion():
    panel = (RAIZ / "app" / "servicios" / "panel.py").read_text(encoding="utf-8")
    assert panel.count("# nosec B608") == 4 and "bandit B608" in panel and "parámetros" in panel
    for archivo in (RAIZ / "app").rglob("*.py"):
        if archivo.name != "panel.py":
            assert "nosec" not in archivo.read_text(encoding="utf-8"), archivo
    orquestador = (RAIZ / "herramientas" / "multiagentes.py").read_text(encoding="utf-8")
    assert orquestador.count("# nosec B404") == 1 and "listas fijas de argumentos (sin shell)" in orquestador


def test_las_versiones_de_las_herramientas_de_revision_estan_fijas():
    dev = (RAIZ / "requirements-dev.txt").read_text(encoding="utf-8")
    assert "ruff==" in dev and "bandit==" in dev and ">=" not in dev


def _ejecutar(*args):
    return subprocess.run([sys.executable, "-m", *args], cwd=RAIZ, capture_output=True, text=True, timeout=120, check=False)


@pytest.mark.skipif(importlib.util.find_spec("ruff") is None, reason="ruff no está instalado")
def test_ruff_no_reporta_problemas():
    r = _ejecutar("ruff", "check", ".")
    assert r.returncode == 0, r.stdout + r.stderr


@pytest.mark.skipif(importlib.util.find_spec("bandit") is None, reason="bandit no está instalado")
def test_bandit_no_reporta_problemas():
    r = _ejecutar("bandit", "-r", "app", "herramientas", "scripts", "-q")
    assert r.returncode == 0, r.stdout + r.stderr
