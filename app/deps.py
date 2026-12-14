"""Dependencias comunes: conexión a la base y usuario autenticado (RN-11, RN-12)."""
import sqlite3

from fastapi import Depends, Header, HTTPException

from app.db import conectar

_con: sqlite3.Connection | None = None


def get_db():
    """Una conexión por proceso; las pruebas la reemplazan con otra."""
    global _con
    if _con is None:
        _con = conectar()
    return _con


def usuario_actual(authorization: str | None = Header(default=None), db=Depends(get_db)):
    if not authorization or not authorization.lower().startswith("bearer "):
        raise HTTPException(status_code=401, detail="Sesión requerida")
    token = authorization[7:].strip()
    fila = db.execute(
        "SELECT u.id, u.correo, u.moneda FROM sesion s JOIN usuario u ON u.id = s.usuario_id "
        "WHERE s.token = ?",
        (token,),
    ).fetchone()
    if fila is None:
        raise HTTPException(status_code=401, detail="Sesión inválida")
    return dict(fila)
