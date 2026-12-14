"""Categorías y subcategorías."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.deps import get_db, usuario_actual
from app.servicios.movimientos import obtener_o_crear_categoria

router = APIRouter(tags=["categorias"])


class CategoriaNueva(BaseModel):
    nombre: str
    padre: str | None = None
    tipo: str = "gasto"


@router.get("/categorias")
def listar(usuario=Depends(usuario_actual), db=Depends(get_db)):
    filas = db.execute(
        "SELECT c.id, c.nombre, c.tipo, p.nombre AS padre FROM categoria c "
        "LEFT JOIN categoria p ON p.id = c.padre_id WHERE c.usuario_id = ? ORDER BY COALESCE(p.nombre, c.nombre), c.nombre",
        (usuario["id"],),
    ).fetchall()
    return [dict(f) for f in filas]


@router.post("/categorias", status_code=201)
def crear(c: CategoriaNueva, usuario=Depends(usuario_actual), db=Depends(get_db)):
    if c.tipo not in {"gasto", "ingreso"}:
        raise HTTPException(400, "El tipo debe ser gasto o ingreso")
    cid = obtener_o_crear_categoria(db, usuario["id"], c.nombre, c.padre, c.tipo)
    db.commit()
    fila = db.execute(
        "SELECT c.id, c.nombre, c.tipo, p.nombre AS padre FROM categoria c "
        "LEFT JOIN categoria p ON p.id = c.padre_id WHERE c.id = ?", (cid,)
    ).fetchone()
    return dict(fila)
