"""HU15: asistente de consulta."""
from datetime import date

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.deps import get_db, usuario_actual
from app.servicios import asistente
from app.servicios.movimientos import validar_fecha

router = APIRouter(tags=["asistente"])


class Pregunta(BaseModel):
    pregunta: str
    fecha: str | None = None  # fecha de referencia para "este mes", "ayer", etc.


@router.post("/asistente/preguntar")
def preguntar(p: Pregunta, usuario=Depends(usuario_actual), db=Depends(get_db)):
    hoy = date.fromisoformat(validar_fecha(p.fecha))
    try:
        return asistente.preguntar(db, usuario["id"], p.pregunta, hoy, usuario["moneda"], asistente.obtener_interprete())
    except asistente.PreguntaFueraDeAlcance as e:
        raise HTTPException(400, str(e)) from None
