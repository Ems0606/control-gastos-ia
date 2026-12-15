"""Respaldo de las exclusiones de bandit B608 en app/servicios/panel.py:
los valores del usuario viajan como parámetros y nunca cambian el texto de la consulta."""
import pytest

from app.servicios import panel

HOSTILES = ["2026-01-01' OR '1'='1", "2026-01-01'; DROP TABLE movimiento; --", "' UNION SELECT correo FROM usuario --"]


@pytest.fixture
def usuario(db):
    db.execute("INSERT INTO usuario (correo, hash_contrasena) VALUES ('a@b.com', 'x')")
    db.execute("INSERT INTO cuenta (usuario_id, nombre, tipo) VALUES (1, 'C', 'efectivo')")
    db.execute("INSERT INTO categoria (usuario_id, nombre) VALUES (1, 'Comida')")
    db.execute("INSERT INTO movimiento (usuario_id, cuenta_id, categoria_id, fecha, monto, tipo, descripcion) "
               "VALUES (1, 1, 1, '2026-12-05', 1000, 'gasto', 'x')")
    db.commit()
    return 1


@pytest.mark.parametrize("hostil", HOSTILES)
def test_las_fechas_hostiles_se_tratan_como_datos(db, usuario, hostil):
    # el texto hostil se compara como una fecha cualquiera (el rango hostil..hostil no contiene nada)
    assert panel.totales(db, 1, hostil, hostil)["gastos_propios"] == 0
    assert panel.por_categoria(db, 1, hostil, hostil) == []
    assert panel.por_dia(db, 1, hostil, hostil) == []
    assert panel.gasto_de_categoria(db, 1, 1, hostil, hostil) == 0
    # si fuera código SQL, "OR '1'='1" devolvería todo; como es un dato, el resultado depende solo del orden del texto
    assert panel.totales(db, 1, "2026-12-06' OR '1'='1", "2026-12-31")["gastos_propios"] == 0
    assert db.execute("SELECT COUNT(*) FROM movimiento").fetchone()[0] == 1  # la tabla sigue intacta


def test_las_consultas_normales_siguen_devolviendo_datos(db, usuario):
    assert panel.totales(db, 1, "2026-12-01", "2026-12-31")["gastos_propios"] == 1000
    assert panel.gasto_de_categoria(db, 1, 1, "2026-12-01", "2026-12-31") == 1000


def test_los_fragmentos_interpolados_son_constantes_sin_datos_del_usuario():
    assert "?" not in panel.PROPIO_SQL and "{" not in panel.PROPIO_SQL
    condicion, args = panel._base("2026-01-01", "2026-01-31")
    assert condicion.count("?") == 3 and args == ["2026-01-01", "2026-01-31"] and "2026" not in condicion
