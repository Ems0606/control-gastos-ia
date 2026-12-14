"""HU07 y HU08: importación de archivo."""
from fastapi import APIRouter, Depends, File, HTTPException, UploadFile

from app.deps import get_db, usuario_actual
from app.servicios import ia
from app.servicios.importador import ArchivoInvalido, importar

router = APIRouter(tags=["importar"])

MAX_BYTES = 2 * 1024 * 1024


@router.post("/importar")
def importar_archivo(archivo: UploadFile = File(...), usuario=Depends(usuario_actual), db=Depends(get_db)):
    # def (no async): FastAPI lo ejecuta en un hilo y no bloquea el servidor.
    contenido = archivo.file.read(MAX_BYTES + 1)
    if len(contenido) > MAX_BYTES:
        raise HTTPException(400, "El archivo supera 2 MB")
    try:
        return importar(db, usuario["id"], contenido, ia.obtener_clasificador(), ia.obtener_priorizador())
    except ArchivoInvalido as e:
        raise HTTPException(400, str(e)) from None
