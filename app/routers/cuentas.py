"""HU02: cuentas con saldo."""
import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.deps import get_db, usuario_actual
from app.dinero import MontoInvalido, a_centavos
from app.servicios.saldos import saldo_cuenta

router = APIRouter(tags=["cuentas"])

TIPOS = {"efectivo", "debito", "ahorro", "credito"}


class CuentaNueva(BaseModel):
    nombre: str
    tipo: str
    saldo_inicial: float | str = 0


class CuentaCambio(BaseModel):
    nombre: str | None = None
    saldo_inicial: float | str | None = None


def _salida(db, usuario_id, fila):
    saldo = saldo_cuenta(db, usuario_id, fila["id"], fila["tipo"], fila["saldo_inicial"])
    clave = "deuda" if fila["tipo"] == "credito" else "saldo"
    return {
        "id": fila["id"],
        "nombre": fila["nombre"],
        "tipo": fila["tipo"],
        "saldo_inicial": fila["saldo_inicial"],
        clave: saldo,
    }


@router.get("/cuentas")
def listar(usuario=Depends(usuario_actual), db=Depends(get_db)):
    filas = db.execute(
        "SELECT id, nombre, tipo, saldo_inicial FROM cuenta WHERE usuario_id = ? ORDER BY id",
        (usuario["id"],),
    ).fetchall()
    return [_salida(db, usuario["id"], f) for f in filas]


@router.post("/cuentas", status_code=201)
def crear(datos: CuentaNueva, usuario=Depends(usuario_actual), db=Depends(get_db)):
    nombre = datos.nombre.strip()
    if not nombre:
        raise HTTPException(400, "El nombre es obligatorio")
    if datos.tipo not in TIPOS:
        raise HTTPException(400, "Tipo de cuenta inválido")
    try:
        inicial = a_centavos(datos.saldo_inicial, permitir_cero=True)
    except MontoInvalido as e:
        raise HTTPException(400, str(e)) from None
    try:
        cur = db.execute(
            "INSERT INTO cuenta (usuario_id, nombre, tipo, saldo_inicial) VALUES (?, ?, ?, ?)",
            (usuario["id"], nombre, datos.tipo, inicial),
        )
        db.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(400, "Ya existe una cuenta con ese nombre") from None
    fila = db.execute("SELECT id, nombre, tipo, saldo_inicial FROM cuenta WHERE id = ?", (cur.lastrowid,)).fetchone()
    return _salida(db, usuario["id"], fila)


@router.patch("/cuentas/{cuenta_id}")
def cambiar(cuenta_id: int, datos: CuentaCambio, usuario=Depends(usuario_actual), db=Depends(get_db)):
    fila = db.execute(
        "SELECT id, nombre, tipo, saldo_inicial FROM cuenta WHERE id = ? AND usuario_id = ?",
        (cuenta_id, usuario["id"]),
    ).fetchone()
    if fila is None:
        raise HTTPException(404, "Cuenta no encontrada")
    nombre = fila["nombre"] if datos.nombre is None else datos.nombre.strip()
    if not nombre:
        raise HTTPException(400, "El nombre es obligatorio")
    inicial = fila["saldo_inicial"]
    if datos.saldo_inicial is not None:
        try:
            inicial = a_centavos(datos.saldo_inicial, permitir_cero=True)
        except MontoInvalido as e:
            raise HTTPException(400, str(e)) from None
    try:
        db.execute("UPDATE cuenta SET nombre = ?, saldo_inicial = ? WHERE id = ?", (nombre, inicial, cuenta_id))
        db.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(400, "Ya existe una cuenta con ese nombre") from None
    fila = db.execute("SELECT id, nombre, tipo, saldo_inicial FROM cuenta WHERE id = ?", (cuenta_id,)).fetchone()
    return _salida(db, usuario["id"], fila)
