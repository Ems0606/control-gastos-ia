import json
import pathlib
import re

WEB = pathlib.Path(__file__).resolve().parent.parent / "web"


def test_la_raiz_sirve_la_app(cliente):
    r = cliente.get("/")
    assert r.status_code == 200 and "Control de gastos" in r.text
    assert 'name="viewport"' in r.text and 'rel="manifest"' in r.text  # AC18.2: pantalla estrecha


def test_el_manifiesto_permite_instalar_la_app(cliente):
    m = cliente.get("/manifest.webmanifest").json()  # AC18.1
    assert m["display"] == "standalone" and m["start_url"] == "/" and m["name"] and m["short_name"]
    tamanos = {i["sizes"] for i in m["icons"]}
    assert {"192x192", "512x512"} <= tamanos
    for icono in m["icons"]:  # todos los iconos declarados existen y son PNG
        r = cliente.get(icono["src"])
        assert r.status_code == 200 and r.content[:8] == b"\x89PNG\r\n\x1a\n"


def test_el_servicio_sin_conexion_no_guarda_la_api(cliente):
    sw = cliente.get("/sw.js").text
    assert "addAll" in sw and "CARCASA.includes" in sw  # solo la carcasa, la API va a la red


def test_los_archivos_de_la_app_existen_y_se_referencian(cliente):
    html = (WEB / "index.html").read_text(encoding="utf-8")
    for ruta in re.findall(r'(?:href|src)="(/[^"]+)"', html):
        assert cliente.get(ruta).status_code == 200, ruta


def test_la_api_tiene_prioridad_sobre_la_app(cliente):
    assert cliente.get("/salud").json() == {"estado": "ok"}
    assert cliente.get("/cuentas").status_code == 401


def test_el_js_escapa_el_texto_del_usuario_y_no_usa_eval():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert "const h = (s) =>" in js and "&lt;" in js
    assert "eval(" not in js and "document.write" not in js
    # los avisos usan textContent (no interpretan HTML); el resto del texto del usuario pasa por h()
    assert "el.textContent = texto" in js
    for campo in ("m.descripcion", "a.descripcion", "a.motivo", "c.nombre", "x.motivo", "m.fecha", "d.texto", "c.nombre"):
        for linea in js.splitlines():
            if "aviso(" in linea:
                continue
            for trozo in re.findall(r"\$\{([^}]*" + re.escape(campo) + r"[^}]*)\}", linea):
                assert trozo.strip().startswith(("h(", "dec(", "fmt(", "nombreMes(")) or "h(" in trozo, (campo, linea)


def test_la_app_tiene_todas_las_vistas_del_alcance():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    for funcion in ("vistaInicio", "vistaMovs", "vistaCuentas", "vistaPanel", "subPresupuestos", "subAlertas", "subCobrar",
                    "subAsistente", "subResumen", "subImportar", "subAjustes"):
        assert f"function {funcion}" in js
    assert "/movimientos/frase" in js  # AC18.3: registro rápido en la pantalla de inicio


def test_el_javascript_tiene_sintaxis_valida():
    import shutil
    import subprocess
    import pytest
    node = shutil.which("node")
    if node is None:
        pytest.skip("node no está instalado")
    for archivo in ("app.js", "sw.js"):
        r = subprocess.run([node, "--check", str(WEB / archivo)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr
