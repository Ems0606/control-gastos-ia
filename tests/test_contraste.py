"""La paleta de la interfaz cumple el contraste mínimo WCAG AA (4,5:1) en tema claro y oscuro."""
import math
import pathlib
import re

CSS = (pathlib.Path(__file__).resolve().parent.parent / "web" / "styles.css").read_text(encoding="utf-8")
PARES = [("texto", "fondo"), ("texto", "tarjeta"), ("suave", "fondo"), ("suave", "tarjeta"), ("suave", "hundido"), ("sobre-marca", "marca"),
         ("marca-osc", "marca-tinta"), ("aviso", "aviso-tinta"), ("ok", "ok-tinta"), ("mal", "mal-tinta"), ("ok", "tarjeta"),
         ("mal", "tarjeta"), ("aviso", "tarjeta"), ("marca", "tarjeta"), ("marca-osc", "tarjeta"), ("texto", "aviso-tinta"),
         ("sobre-marca", "marca-osc"), ("marca-osc", "hundido"), ("texto", "hundido")]


def _srgb_lineal(L, C, h):
    a, b = C * math.cos(math.radians(h)), C * math.sin(math.radians(h))
    l_, m_, s_ = L + 0.3963377774 * a + 0.2158037573 * b, L - 0.1055613458 * a - 0.0638541728 * b, L - 0.0894841775 * a - 1.2914855480 * b
    lc, mc, sc = l_ ** 3, m_ ** 3, s_ ** 3
    rgb = (4.0767416621 * lc - 3.3077115913 * mc + 0.2309699292 * sc, -1.2684380046 * lc + 2.6097574011 * mc - 0.3413193965 * sc,
           -0.0041960863 * lc - 0.7034186147 * mc + 1.7076147010 * sc)
    return [min(1, max(0, x)) for x in rgb]


def _tokens(bloque):
    return {n: _srgb_lineal(float(L), float(C), float(h or 190))
            for n, L, C, h in re.findall(r"--([a-z-]+):\s*oklch\(([\d.]+)\s+([\d.]+)\s+(?:var\(--tono\)|([\d.]+))", bloque)}


def _contraste(a, b):
    la, lb = (0.2126 * a[0] + 0.7152 * a[1] + 0.0722 * a[2]), (0.2126 * b[0] + 0.7152 * b[1] + 0.0722 * b[2])
    return (max(la, lb) + 0.05) / (min(la, lb) + 0.05)


def _temas():
    claro = _tokens(CSS[CSS.index(":root {"):CSS.index("@media (prefers-color-scheme: dark)")])
    oscuro = {**claro, **_tokens(CSS[CSS.index("@media (prefers-color-scheme: dark)"):CSS.index("* { box-sizing")])}
    return {"claro": claro, "oscuro": oscuro}


def test_todos_los_pares_de_texto_cumplen_wcag_aa_en_los_dos_temas():
    for tema, t in _temas().items():
        for texto, fondo in PARES:
            r = _contraste(t[texto], t[fondo])
            assert r >= 4.5, f"{tema}: {texto} sobre {fondo} = {r:.2f}"


def test_la_calculadora_de_contraste_es_correcta():
    assert round(_contraste([1, 1, 1], [0, 0, 0]), 1) == 21.0 and round(_contraste([0.5, 0.5, 0.5], [0.5, 0.5, 0.5]), 1) == 1.0
