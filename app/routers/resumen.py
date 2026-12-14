"""HU16: resumen con consejos."""
from fastapi import APIRouter, Depends

from app.deps import get_db, usuario_actual
from app.servicios import resumen
from app.servicios.periodos import validar_mes

router = APIRouter(tags=["resumen"])


@router.get("/resumen")
def obtener(mes: str | None = None, redactar: bool = False, usuario=Depends(usuario_actual), db=Depends(get_db)):
    """Con redactar=true un modelo local reescribe el texto (solo si no cambia ninguna cifra)."""
    return resumen.generar(db, usuario["id"], validar_mes(mes), usuario["moneda"],
                           resumen.RedactorOllama() if redactar else None)
