from fastapi.testclient import TestClient

from app.main import app

cliente = TestClient(app)


def test_salud():
    r = cliente.get("/salud")
    assert r.status_code == 200
    assert r.json() == {"estado": "ok"}


def test_ruta_inexistente_usa_formato_detalle():
    r = cliente.get("/no-existe")
    assert r.status_code == 404
    assert "detalle" in r.json()


def test_categorias_sin_padre_no_se_duplican(db):
    import sqlite3

    import pytest
    db.execute("INSERT INTO usuario (correo, hash_contrasena) VALUES ('a@b.com', 'x')")
    db.execute("INSERT INTO categoria (usuario_id, nombre) VALUES (1, 'Comida')")
    with pytest.raises(sqlite3.IntegrityError):
        db.execute("INSERT INTO categoria (usuario_id, nombre) VALUES (1, 'Comida')")
