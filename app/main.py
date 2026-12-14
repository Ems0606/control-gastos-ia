from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from app.routers import alertas, asistente, auth, categorias, cuentas, importar, movimientos, panel, presupuestos, resumen

app = FastAPI(title="Control de gastos con IA", version="0.7.0")
app.include_router(auth.router)
app.include_router(cuentas.router)
app.include_router(categorias.router)
app.include_router(movimientos.router)
app.include_router(importar.router)
app.include_router(presupuestos.router)
app.include_router(panel.router)
app.include_router(alertas.router)
app.include_router(asistente.router)
app.include_router(resumen.router)


@app.exception_handler(HTTPException)
async def error_http(_: Request, exc: HTTPException):
    return JSONResponse(status_code=exc.status_code, content={"detalle": exc.detail})


@app.exception_handler(RequestValidationError)
async def error_validacion(_: Request, exc: RequestValidationError):
    return JSONResponse(status_code=422, content={"detalle": "Datos inválidos", "errores": jsonable_encoder(exc.errors())})


RUTAS_DE_DOCUMENTACION = {"/docs", "/redoc"}
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
       "connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'")


@app.middleware("http")
async def cabeceras_de_seguridad(request: Request, call_next):
    respuesta = await call_next(request)
    if request.url.path not in RUTAS_DE_DOCUMENTACION:  # Swagger y ReDoc cargan sus scripts desde un CDN
        respuesta.headers.setdefault("Content-Security-Policy", CSP)
    respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
    respuesta.headers.setdefault("Referrer-Policy", "no-referrer")
    return respuesta


@app.get("/salud")
def salud():
    return {"estado": "ok"}


# La app web (PWA) se sirve al final, para que las rutas de la API tengan prioridad.
WEB = Path(__file__).resolve().parent.parent / "web"
if WEB.is_dir():
    app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
