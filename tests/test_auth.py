from tests.conftest import crear_usuario


def test_registro_correcto(cliente):
    r = cliente.post("/auth/registro", json={"correo": "Ana@Ejemplo.com", "contrasena": "clave-segura-1"})
    assert r.status_code == 201
    assert r.json()["correo"] == "ana@ejemplo.com"  # AC01.1, RN-10


def test_contrasena_corta_se_rechaza(cliente):
    r = cliente.post("/auth/registro", json={"correo": "a@b.com", "contrasena": "corta"})
    assert r.status_code == 400  # AC01.1


def test_correo_invalido(cliente):
    r = cliente.post("/auth/registro", json={"correo": "sin-arroba", "contrasena": "clave-segura-1"})
    assert r.status_code == 400


def test_correo_repetido_se_rechaza(cliente):
    crear_usuario(cliente)
    r = cliente.post("/auth/registro", json={"correo": "ANA@ejemplo.com", "contrasena": "otra-clave-9"})
    assert r.status_code == 400  # AC01.2, sin distinguir mayúsculas


def test_contrasena_se_guarda_con_hash(cliente, db):
    crear_usuario(cliente)
    guardado = db.execute("SELECT hash_contrasena FROM usuario").fetchone()[0]
    assert "clave-segura-1" not in guardado
    assert guardado.startswith("pbkdf2$")  # AC01.3


def test_login_incorrecto_da_401(cliente):
    crear_usuario(cliente)
    r = cliente.post("/auth/login", json={"correo": "ana@ejemplo.com", "contrasena": "equivocada-1"})
    assert r.status_code == 401  # AC01.4
    r = cliente.post("/auth/login", json={"correo": "nadie@ejemplo.com", "contrasena": "clave-segura-1"})
    assert r.status_code == 401


def test_rutas_exigen_sesion(cliente):
    assert cliente.get("/yo").status_code == 401  # RN-12
    assert cliente.get("/cuentas").status_code == 401
    r = cliente.get("/cuentas", headers={"Authorization": "Bearer inventado"})
    assert r.status_code == 401


def test_un_usuario_no_ve_datos_de_otro(cliente):
    a = crear_usuario(cliente, "ana@ejemplo.com")
    b = crear_usuario(cliente, "beto@ejemplo.com")
    cliente.post("/cuentas", json={"nombre": "Efectivo", "tipo": "efectivo"}, headers=a)
    assert len(cliente.get("/cuentas", headers=a).json()) == 1
    assert cliente.get("/cuentas", headers=b).json() == []  # AC01.5, RN-11


def test_moneda_por_defecto_y_cambio(cliente, auth):
    assert cliente.get("/yo", headers=auth).json()["moneda"] == "USD"
    r = cliente.patch("/yo", json={"moneda": "pab"}, headers=auth)
    assert r.status_code == 200 and r.json()["moneda"] == "PAB"  # AC17.1
    assert cliente.get("/yo", headers=auth).json()["moneda"] == "PAB"
    assert cliente.patch("/yo", json={"moneda": "dólares"}, headers=auth).status_code == 400
