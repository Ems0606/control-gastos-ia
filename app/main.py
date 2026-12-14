from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from starlette.exceptions import HTTPException

from app.routers import auth, categorias, cuentas, importar, movimientos

app = FastAPI(title="Control de gastos con IA", version="0.4.0")
app.include_router(auth.router)
app.include_router(cuentas.router)
app.include_router(categorias.router)
app.include_router(movimientos.router)
app.include_router(importar.router)


@app.exception_handler(HTTPException)
async def error_http(_: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detalle": exc.detail})


@app.exception_handler(RequestValidationError)
async def error_validacion(_: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"detalle": "Datos inválidos", "errores": jsonable_encoder(exc.errors())})


@app.get("/salud")
def salud():
    return {"estado": "ok"}
