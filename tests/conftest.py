import pytest
from fastapi.testclient import TestClient

from app import seguridad
from app.db import conectar
from app.deps import get_db
from app.main import app


@pytest.fixture(autouse=True)
def _hash_rapido(monkeypatch):
    # Menos iteraciones solo en pruebas para que corran rápido.
    monkeypatch.setattr(seguridad, "ITERACIONES", 1000)


@pytest.fixture(autouse=True)
def _sin_ia_real(monkeypatch):
    # Las pruebas nunca llaman a servicios externos ni usan claves reales.
    monkeypatch.delenv("JEV_API_KEY", raising=False)
    monkeypatch.setenv("ASISTENTE_LLM", "0")


@pytest.fixture
def db():
    con = conectar(":memory:")
    yield con
    con.close()


@pytest.fixture
def cliente(db):
    app.dependency_overrides[get_db] = lambda: db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()


def crear_usuario(cliente, correo="ana@ejemplo.com", contrasena="clave-segura-1"):
    r = cliente.post("/auth/registro", json={"correo": correo, "contrasena": contrasena})
    assert r.status_code == 201, r.text
    t = cliente.post("/auth/login", json={"correo": correo, "contrasena": contrasena})
    assert t.status_code == 200, t.text
    return {"Authorization": "Bearer " + t.json()["token"]}


@pytest.fixture
def auth(cliente):
    return crear_usuario(cliente)
