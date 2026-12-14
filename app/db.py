"""Conexión SQLite y esquema (ver docs/specs/data-model.md)."""
import os
import sqlite3
from pathlib import Path

RUTA_POR_DEFECTO = str(Path(__file__).resolve().parent.parent / "data" / "privado" / "gastos.db")

ESQUEMA = """
CREATE TABLE IF NOT EXISTS usuario (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    correo TEXT NOT NULL UNIQUE,
    hash_contrasena TEXT NOT NULL,
    moneda TEXT NOT NULL DEFAULT 'USD'
);
CREATE TABLE IF NOT EXISTS sesion (
    token TEXT PRIMARY KEY,
    usuario_id INTEGER NOT NULL REFERENCES usuario(id),
    creada TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS cuenta (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuario(id),
    nombre TEXT NOT NULL,
    tipo TEXT NOT NULL CHECK (tipo IN ('efectivo','debito','ahorro','credito')),
    saldo_inicial INTEGER NOT NULL DEFAULT 0,
    UNIQUE (usuario_id, nombre)
);
CREATE TABLE IF NOT EXISTS categoria (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuario(id),
    nombre TEXT NOT NULL,
    padre_id INTEGER REFERENCES categoria(id),
    tipo TEXT NOT NULL DEFAULT 'gasto' CHECK (tipo IN ('gasto','ingreso'))
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_categoria
    ON categoria(usuario_id, nombre, COALESCE(padre_id, 0));
CREATE TABLE IF NOT EXISTS movimiento (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuario(id),
    cuenta_id INTEGER NOT NULL REFERENCES cuenta(id),
    categoria_id INTEGER REFERENCES categoria(id),
    fecha TEXT NOT NULL,
    monto INTEGER NOT NULL CHECK (monto > 0),
    tipo TEXT NOT NULL CHECK (tipo IN ('gasto','ingreso','transferencia_salida','transferencia_entrada')),
    nota TEXT NOT NULL DEFAULT '',
    descripcion TEXT NOT NULL DEFAULT '',
    grupo_transferencia INTEGER,
    huella TEXT,
    mi_parte_pct INTEGER NOT NULL DEFAULT 100 CHECK (mi_parte_pct BETWEEN 0 AND 100),
    reembolsable INTEGER NOT NULL DEFAULT 0,
    origen_categoria TEXT NOT NULL DEFAULT 'manual',
    confianza REAL,
    requiere_revision INTEGER NOT NULL DEFAULT 0,
    eliminado INTEGER NOT NULL DEFAULT 0,
    creado TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE UNIQUE INDEX IF NOT EXISTS ux_movimiento_huella
    ON movimiento(usuario_id, huella) WHERE huella IS NOT NULL;
CREATE INDEX IF NOT EXISTS ix_movimiento_fecha ON movimiento(usuario_id, fecha);
CREATE TABLE IF NOT EXISTS reembolso (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    movimiento_id INTEGER NOT NULL REFERENCES movimiento(id),
    cuenta_id INTEGER NOT NULL REFERENCES cuenta(id),
    monto INTEGER NOT NULL CHECK (monto > 0),
    fecha TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS presupuesto (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuario(id),
    categoria_id INTEGER NOT NULL REFERENCES categoria(id),
    mes TEXT NOT NULL,
    limite INTEGER NOT NULL CHECK (limite > 0),
    UNIQUE (usuario_id, categoria_id, mes)
);
CREATE TABLE IF NOT EXISTS regla (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuario(id),
    palabra_clave TEXT NOT NULL,
    categoria_id INTEGER NOT NULL REFERENCES categoria(id),
    origen TEXT NOT NULL DEFAULT 'usuario',
    UNIQUE (usuario_id, palabra_clave)
);
CREATE TABLE IF NOT EXISTS correccion (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    movimiento_id INTEGER NOT NULL REFERENCES movimiento(id),
    categoria_anterior INTEGER,
    categoria_nueva INTEGER,
    fecha TEXT NOT NULL DEFAULT (datetime('now'))
);
CREATE TABLE IF NOT EXISTS alerta (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    usuario_id INTEGER NOT NULL REFERENCES usuario(id),
    movimiento_id INTEGER NOT NULL REFERENCES movimiento(id),
    tipo TEXT NOT NULL CHECK (tipo IN ('inusual','duplicado')),
    motivo TEXT NOT NULL,
    puntaje REAL,
    estado TEXT NOT NULL DEFAULT 'nueva' CHECK (estado IN ('nueva','vista','descartada')),
    prioridad REAL,
    UNIQUE (movimiento_id, tipo)
);
"""


def ruta_bd() -> str:
    return os.environ.get("GASTOS_DB", RUTA_POR_DEFECTO)


def conectar(ruta: str | None = None) -> sqlite3.Connection:
    ruta = ruta or ruta_bd()
    if ruta != ":memory:":
        Path(ruta).parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(ruta, check_same_thread=False)
    con.row_factory = sqlite3.Row
    con.execute("PRAGMA foreign_keys = ON")
    con.executescript(ESQUEMA)
    _migrar(con)
    return con


def _migrar(con: sqlite3.Connection) -> None:
    """Bases creadas por versiones anteriores: agrega las columnas nuevas."""
    columnas = {f["name"] for f in con.execute("PRAGMA table_info(alerta)").fetchall()}
    if "prioridad" not in columnas:
        con.execute("ALTER TABLE alerta ADD COLUMN prioridad REAL")
        con.commit()
