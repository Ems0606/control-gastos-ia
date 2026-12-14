"""HU14: alertas de gastos inusuales y duplicados."""
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel

from app.deps import get_db, usuario_actual

router = APIRouter(tags=["alertas"])
ESTADOS = {"nueva", "vista", "descartada"}


class Cambio(BaseModel):
    estado: str


@router.get("/alertas")
def listar(estado: str | None = None, limite: int = Query(200, ge=1, le=1000), usuario=Depends(usuario_actual), db=Depends(get_db)):
    if estado is not None and estado not in ESTADOS:
        raise HTTPException(400, "Estado inválido")
    sql = ("SELECT a.id, a.tipo, a.motivo, a.puntaje, a.prioridad, a.estado, a.movimiento_id, m.descripcion, m.monto, m.fecha "
           "FROM alerta a JOIN movimiento m ON m.id = a.movimiento_id "
           "WHERE a.usuario_id = ? AND m.eliminado = 0")
    args: list = [usuario["id"]]
    if estado:
        sql += " AND a.estado = ?"
        args.append(estado)
    sql += " ORDER BY a.prioridad IS NULL, a.prioridad DESC, a.id DESC LIMIT ?"
    args.append(limite)
    return [dict(f) for f in db.execute(sql, args).fetchall()]


@router.patch("/alertas/{alerta_id}")
def cambiar(alerta_id: int, c: Cambio, usuario=Depends(usuario_actual), db=Depends(get_db)):
    if c.estado not in ESTADOS:
        raise HTTPException(400, "Estado inválido")
    cur = db.execute("UPDATE alerta SET estado = ? WHERE id = ? AND usuario_id = ?", (c.estado, alerta_id, usuario["id"]))
    if cur.rowcount == 0:
        raise HTTPException(404, "Alerta no encontrada")
    db.commit()
    return {"id": alerta_id, "estado": c.estado}
