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
    utiles = (WEB / "utiles.js").read_text(encoding="utf-8")
    assert "const h = (s) =>" in utiles and "&lt;" in utiles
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
    for archivo in ("app.js", "utiles.js", "sw.js"):
        r = subprocess.run([node, "--check", str(WEB / archivo)], capture_output=True, text=True)
        assert r.returncode == 0, r.stderr


def test_las_respuestas_llevan_cabeceras_de_seguridad(cliente):
    for ruta in ("/", "/salud", "/app.js"):
        r = cliente.get(ruta)
        assert "default-src 'self'" in r.headers["content-security-policy"] and "script-src 'self'" in r.headers["content-security-policy"]
        assert r.headers["x-content-type-options"] == "nosniff"


def test_el_service_worker_no_guarda_respuestas_con_error(cliente):
    assert "if (r.ok)" in cliente.get("/sw.js").text


def test_el_formulario_de_edicion_solo_envia_la_categoria_si_cambio():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert 'cat !== f.dataset.cat' in js and 'data-cat=' in js


def test_cada_pantalla_tiene_su_propio_mes():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert 'mesActual("movs")' in js and 'mesActual("pres")' in js and 'mesActual("resumen")' in js and "estado.mes " not in js


def test_la_moneda_del_usuario_se_usa_en_toda_la_interfaz():  # AC17.2
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert "currency: estado.moneda" in js and "estado.moneda = yo.moneda" in js
    assert "subAjustes" in js and 'data-form="moneda"' in js


def test_la_documentacion_interactiva_esta_apagada_por_defecto(cliente):
    for ruta in ("/docs", "/redoc", "/openapi.json"):
        assert cliente.get(ruta).status_code == 404, ruta
    assert "content-security-policy" in cliente.get("/docs").headers  # y todo lleva CSP


def test_la_documentacion_se_activa_solo_a_pedido(db):
    from fastapi.testclient import TestClient

    from app.deps import get_db
    from app.main import crear_app
    activa = crear_app(docs=True)
    activa.dependency_overrides[get_db] = lambda: db
    c = TestClient(activa)
    for ruta in ("/docs", "/redoc"):
        r = c.get(ruta)
        assert r.status_code == 200 and "content-security-policy" not in r.headers, ruta  # Swagger usa un CDN
    assert c.get("/openapi.json").json()["info"]["title"] == "Control de gastos con IA"
    assert "content-security-policy" in c.get("/").headers  # la app sí lleva CSP


def test_la_variable_de_entorno_activa_la_documentacion(monkeypatch):
    from app.main import crear_app
    monkeypatch.delenv("DOCS_API", raising=False)
    assert crear_app().docs_url is None
    monkeypatch.setenv("DOCS_API", "0")
    assert crear_app().docs_url is None
    monkeypatch.setenv("DOCS_API", "1")
    assert crear_app().docs_url == "/docs"


def test_el_chat_muestra_una_burbuja_de_espera_mientras_responde_el_modelo():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert "Pensando…" in js and "estado.chat[espera] =" in js


def test_la_interfaz_usa_iconos_propios_y_ya_no_emojis_en_la_navegacion():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert "const ICONOS = {" in js and "function icono(" in js
    for emoji in ("🏠", "🧾", "💳", "📊", "⚠️", "🎯", "🤝", "💬", "📝", "⬆️", "⚙️"):
        assert emoji not in js, emoji


def test_el_estado_de_un_presupuesto_se_dice_con_texto_y_no_solo_con_color():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    for texto in ('"Superado"', '"Cerca del límite"', '"En orden"'):
        assert texto in js
    assert 'aria-pressed="${estado.periodo' in js and 'aria-current="page"' in js


def test_cambiar_de_pantalla_vuelve_arriba_y_las_sugerencias_del_asistente_existen():
    js = (WEB / "app.js").read_text(encoding="utf-8")
    assert js.count("window.scrollTo(0, 0)") >= 2 and "sugerencia(el)" in js and 'data-accion="sugerencia"' in js


def test_los_estilos_respetan_movimiento_reducido_y_no_cargan_recursos_externos():
    css = (WEB / "styles.css").read_text(encoding="utf-8")
    assert "prefers-reduced-motion" in css and ":focus-visible" in css and "prefers-color-scheme: dark" in css
    assert "http://" not in css and "https://" not in css and "@import" not in css and "@font-face" not in css


def test_el_servicio_sin_conexion_cambio_de_version_para_no_servir_estilos_viejos(cliente):
    assert 'const VERSION = "gastos-v3"' in cliente.get("/sw.js").text
