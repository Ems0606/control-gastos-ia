"""Pruebas de las funciones puras de la interfaz (web/utiles.js) ejecutadas con node."""
import json
import os
import pathlib
import shutil
import subprocess

import pytest

WEB = pathlib.Path(__file__).resolve().parent.parent / "web"
NODE = shutil.which("node")
pytestmark = pytest.mark.skipif(NODE is None, reason="node no está instalado")


def js(expresion, tz=None):
    guion = (f"const vm=require('vm');const fs=require('fs');const ctx=vm.createContext({{}});"
             f"vm.runInContext(fs.readFileSync({json.dumps(str(WEB / 'utiles.js'))},'utf8')+';this.r='+{json.dumps(expresion)},ctx);"
             "console.log(JSON.stringify(ctx.r));")
    entorno = {**os.environ, "TZ": tz} if tz else None
    salida = subprocess.run([NODE, "-e", guion], capture_output=True, text=True, timeout=30, env=entorno)
    assert salida.returncode == 0, salida.stderr
    return json.loads(salida.stdout)


def test_h_escapa_html():
    assert js("h(`<img src=x onerror=\"alert('x')\">&`)") == "&lt;img src=x onerror=&quot;alert(&#39;x&#39;)&quot;&gt;&amp;"
    assert js("h(null)") == "" and js("h(undefined)") == "" and js("h(5)") == "5"


@pytest.mark.parametrize("mes,n,esperado", [("2026-12", 1, "2027-01"), ("2026-01", -1, "2025-12"), ("2026-03", 0, "2026-03"), ("2026-11", 14, "2028-01")])
def test_sumar_meses(mes, n, esperado):
    assert js(f"sumarMeses('{mes}', {n})") == esperado


@pytest.mark.parametrize("mes,fin", [("2026-12", "2026-12-31"), ("2026-02", "2026-02-28"), ("2028-02", "2028-02-29"), ("2026-04", "2026-04-30")])
def test_fin_de_mes(mes, fin):
    assert js(f"finDeMes('{mes}')") == fin


@pytest.mark.parametrize("fecha,n,esperado", [("2026-12-31", 1, "2027-01-01"), ("2026-03-01", -1, "2026-02-28"), ("2026-12-14", 7, "2026-12-21")])
def test_sumar_dias(fecha, n, esperado):
    assert js(f"sumarDias('{fecha}', {n})") == esperado


def test_nombre_mes_y_dinero():
    assert js("nombreMes('2026-12')") == "diciembre 2026" and js("nombreMes('2027-01')") == "enero 2027"
    assert js("dec(850)") == "8.50" and js("dec(0)") == "0.00" and js("dec(null)") == "0.00" and js("dec(-1250)") == "-12.50"
    assert js("mesDe('2026-12-14')") == "2026-12"


@pytest.mark.parametrize("zona", ["Pacific/Auckland", "Pacific/Kiritimati", "America/Panama", "America/Los_Angeles", "UTC"])
def test_sumar_dias_no_depende_de_la_zona_horaria(zona):
    # en zonas muy adelantadas (UTC+13/+14) pasar por UTC corría el día; «Ayer» y la navegación semanal fallaban
    assert js("sumarDias('2026-12-15', -1)", zona) == "2026-12-14"
    assert js("sumarDias('2026-12-31', 1)", zona) == "2027-01-01" and js("sumarDias('2026-03-01', -1)", zona) == "2026-02-28"
