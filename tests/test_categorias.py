def test_crear_y_listar_categorias_con_subcategoria(cliente, auth):
    r = cliente.post("/categorias", json={"nombre": "Metro", "padre": "Transporte"}, headers=auth)
    assert r.status_code == 201 and r.json()["padre"] == "Transporte"
    nombres = [(c["nombre"], c["padre"]) for c in cliente.get("/categorias", headers=auth).json()]
    assert ("Transporte", None) in nombres and ("Metro", "Transporte") in nombres


def test_categoria_repetida_devuelve_la_misma(cliente, auth):
    a = cliente.post("/categorias", json={"nombre": "Comida"}, headers=auth).json()
    b = cliente.post("/categorias", json={"nombre": "Comida"}, headers=auth).json()
    assert a["id"] == b["id"]


def test_categoria_vacia_o_tipo_invalido(cliente, auth):
    assert cliente.post("/categorias", json={"nombre": "  "}, headers=auth).status_code == 400
    assert cliente.post("/categorias", json={"nombre": "X", "tipo": "otro"}, headers=auth).status_code == 400
