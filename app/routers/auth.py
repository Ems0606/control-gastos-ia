"""HU01 y HU17: registro, inicio de sesión y moneda."""
import re
import sqlite3

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app import seguridad
from app.deps import get_db, usuario_actual

router = APIRouter(tags=["usuarios"])

CORREO = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class Registro(BaseModel):
    correo: str
    contrasena: str


class Perfil(BaseModel):
    moneda: str


@router.post("/auth/registro", status_code=201)
def registro(datos: Registro, db=Depends(get_db)):
    correo = datos.correo.strip().lower()
    if not CORREO.match(correo):
        raise HTTPException(400, "Correo inválido")
    if len(datos.contrasena) < 8:
        raise HTTPException(400, "La contraseña debe tener al menos 8 caracteres")
    try:
        cur = db.execute(
            "INSERT INTO usuario (correo, hash_contrasena) VALUES (?, ?)",
            (correo, seguridad.hashear(datos.contrasena)),
        )
        db.commit()
    except sqlite3.IntegrityError:
        raise HTTPException(400, "Ese correo ya está registrado") from None
    return {"id": cur.lastrowid, "correo": correo}


@router.post("/auth/login")
def login(datos: Registro, db=Depends(get_db)):
    correo = datos.correo.strip().lower()
    fila = db.execute("SELECT id, hash_contrasena FROM usuario WHERE correo = ?", (correo,)).fetchone()
    if fila is None or not seguridad.verificar(datos.contrasena, fila["hash_contrasena"]):
        raise HTTPException(401, "Credenciales incorrectas")
    token = seguridad.nuevo_token()
    db.execute("INSERT INTO sesion (token, usuario_id) VALUES (?, ?)", (token, fila["id"]))
    db.commit()
    return {"token": token}


@router.get("/yo")
def yo(usuario=Depends(usuario_actual)):
    return usuario


@router.patch("/yo")
def cambiar_moneda(datos: Perfil, usuario=Depends(usuario_actual), db=Depends(get_db)):
    moneda = datos.moneda.strip().upper()
    if not re.fullmatch(r"[A-Z]{3}", moneda):
        raise HTTPException(400, "La moneda debe tener 3 letras (por ejemplo USD)")
    db.execute("UPDATE usuario SET moneda = ? WHERE id = ?", (moneda, usuario["id"]))
    db.commit()
    return {**usuario, "moneda": moneda}
