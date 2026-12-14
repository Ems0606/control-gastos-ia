import os
from pathlib import Path

from fastapi import FastAPI, Request
from fastapi.encoders import jsonable_encoder
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from starlette.exceptions import HTTPException

from app.routers import alertas, asistente, auth, categorias, cuentas, importar, movimientos, panel, presupuestos, resumen

RUTAS_DE_DOCUMENTACION = {"/docs", "/redoc"}
CSP = ("default-src 'self'; script-src 'self'; style-src 'self' 'unsafe-inline'; img-src 'self' data:; "
       "connect-src 'self'; object-src 'none'; base-uri 'self'; frame-ancestors 'none'; form-action 'self'")
WEB = Path(__file__).resolve().parent.parent / "web"


def crear_app(docs: bool | None = None) -> FastAPI:
    """Crea la aplicación.

    La documentación interactiva (Swagger en /docs, ReDoc en /redoc y /openapi.json) está APAGADA por
    defecto: Swagger carga sus scripts desde un CDN y, al servirse en el mismo origen que la app, no debe
    estar disponible cuando hay datos reales. Se activa con `DOCS_API=1` (o `crear_app(docs=True)`).
    """
    if docs is None:
        docs = os.environ.get("DOCS_API") == "1"
    app = FastAPI(title="Control de gastos con IA", version="0.7.0",
                  docs_url="/docs" if docs else None, redoc_url="/redoc" if docs else None,
                  openapi_url="/openapi.json" if docs else None)
    for modulo in (auth, cuentas, categorias, movimientos, importar, presupuestos, panel, alertas, asistente, resumen):
        app.include_router(modulo.router)

    @app.exception_handler(HTTPException)
    async def error_http(_: Request, exc: HTTPException):
        return JSONResponse(status_code=exc.status_code, content={"detalle": exc.detail})

    @app.exception_handler(RequestValidationError)
    async def error_validacion(_: Request, exc: RequestValidationError):
        return JSONResponse(status_code=422, content={"detalle": "Datos inválidos", "errores": jsonable_encoder(exc.errors())})

    @app.middleware("http")
    async def cabeceras_de_seguridad(request: Request, call_next):
        respuesta = await call_next(request)
        if not (docs and request.url.path in RUTAS_DE_DOCUMENTACION):  # solo si se activó: Swagger usa un CDN
            respuesta.headers.setdefault("Content-Security-Policy", CSP)
        respuesta.headers.setdefault("X-Content-Type-Options", "nosniff")
        respuesta.headers.setdefault("Referrer-Policy", "no-referrer")
        return respuesta

    @app.get("/salud")
    def salud():
        return {"estado": "ok"}

    # La app web (PWA) se sirve al final, para que las rutas de la API tengan prioridad.
    if WEB.is_dir():
        app.mount("/", StaticFiles(directory=WEB, html=True), name="web")
    return app


app = crear_app()
