"""HU03 a HU06, HU10 y HU11: movimientos, frase rápida, transferencias, compartidos y reembolsos."""
import re

from fastapi import APIRouter, Depends, HTTPException, Query, Response
from pydantic import BaseModel, StrictBool, StrictInt

from app.deps import get_db, usuario_actual
from app.dinero import Monto, MontoInvalido, a_centavos
from app.servicios import alertas, exportador, ia
from app.servicios import categorizacion as cat
from app.servicios import movimientos as mov

router = APIRouter(tags=["movimientos"])

TIPOS_NUEVOS = {"gasto", "ingreso"}


class MovimientoNuevo(BaseModel):
    cuenta_id: int
    tipo: str = "gasto"
    monto: Monto
    descripcion: str
    nota: str = ""
    fecha: str | None = None
    categoria: str | None = None
    subcategoria: str | None = None
    mi_parte_pct: StrictInt = 100
    reembolsable: StrictBool = False


class MovimientoCambio(BaseModel):
    monto: Monto | None = None
    descripcion: str | None = None
    nota: str | None = None
    fecha: str | None = None
    categoria: str | None = None
    subcategoria: str | None = None
    mi_parte_pct: StrictInt | None = None
    reembolsable: StrictBool | None = None


class Frase(BaseModel):
    frase: str
    cuenta_id: int
    fecha: str | None = None


class TransferenciaNueva(BaseModel):
    origen_id: int
    destino_id: int
    monto: Monto
    fecha: str | None = None
    nota: str = ""


class ReembolsoNuevo(BaseModel):
    cuenta_id: int
    monto: Monto
    fecha: str | None = None


def _monto(valor):
    try:
        return a_centavos(valor)
    except MontoInvalido as e:
        raise HTTPException(400, str(e)) from None


def _validar_compartido(tipo, pct, reembolsable):
    if not 0 <= pct <= 100:
        raise HTTPException(400, "mi_parte_pct debe estar entre 0 y 100")
    if tipo != "gasto" and (pct != 100 or reembolsable):
        raise HTTPException(400, "Solo los gastos pueden ser compartidos o reembolsables")
    if reembolsable and pct >= 100:
        raise HTTPException(400, "Un gasto reembolsable debe tener mi_parte_pct menor a 100")


def _insertar(db, usuario_id, d: MovimientoNuevo, monto: int, descripcion: str, fecha: str):
    if d.categoria:
        tipo_cat = "ingreso" if d.tipo == "ingreso" else "gasto"
        if d.subcategoria:
            categoria_id = mov.obtener_o_crear_categoria(db, usuario_id, d.subcategoria, d.categoria, tipo_cat)
        else:
            categoria_id = mov.obtener_o_crear_categoria(db, usuario_id, d.categoria, None, tipo_cat)
        origen, confianza, revision = "manual", None, False
    else:
        categoria_id, origen, confianza, revision = cat.categorizar(db, usuario_id, descripcion, ia.obtener_clasificador(), d.tipo)
    cur = db.execute(
        "INSERT INTO movimiento (usuario_id, cuenta_id, categoria_id, fecha, monto, tipo, nota, descripcion, "
        "mi_parte_pct, reembolsable, origen_categoria, confianza, requiere_revision) "
        "VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)",
        (usuario_id, d.cuenta_id, categoria_id, fecha, monto, d.tipo, d.nota.strip(), descripcion,
         d.mi_parte_pct, int(d.reembolsable), origen, confianza, int(revision)),
    )
    tipos = alertas.evaluar(db, usuario_id, cur.lastrowid)
    db.commit()
    alertas.priorizar(db, usuario_id, cur.lastrowid, tipos, ia.obtener_priorizador())
    return db.execute("SELECT * FROM movimiento WHERE id = ?", (cur.lastrowid,)).fetchone()


@router.post("/movimientos", status_code=201)
def crear(d: MovimientoNuevo, usuario=Depends(usuario_actual), db=Depends(get_db)):
    if d.tipo not in TIPOS_NUEVOS:
        raise HTTPException(400, "El tipo debe ser gasto o ingreso")
    mov.cuenta_del_usuario(db, usuario["id"], d.cuenta_id)
    descripcion = d.descripcion.strip()
    if not descripcion:
        raise HTTPException(400, "La descripción es obligatoria")
    monto = _monto(d.monto)
    fecha = mov.validar_fecha(d.fecha)
    _validar_compartido(d.tipo, d.mi_parte_pct, d.reembolsable)
    return mov.salida(db, _insertar(db, usuario["id"], d, monto, descripcion, fecha))


FRASE = re.compile(r"^(?P<desc>.*\S)\s+(?P<monto>\d+(?:[.,]\d{1,2})?)\s*$")


@router.post("/movimientos/frase", status_code=201)
def desde_frase(f: Frase, usuario=Depends(usuario_actual), db=Depends(get_db)):
    """RN-32: '<descripción> <monto>'; el monto es el último número."""
    mov.cuenta_del_usuario(db, usuario["id"], f.cuenta_id)
    m = FRASE.match(f.frase.strip())
    if not m:
        raise HTTPException(400, "No encontré el monto en la frase. Ejemplo: almuerzo 8.50")
    desc = m.group("desc").strip()
    tipo = "gasto"
    primera = desc.split(" ", 1)[0].lower() if desc else ""
    if primera in {"ingreso", "cobré", "cobre"}:
        tipo = "ingreso"
        desc = desc.split(" ", 1)[1].strip() if " " in desc else ""
    if not desc:
        raise HTTPException(400, "Falta la descripción en la frase. Ejemplo: almuerzo 8.50")
    monto = _monto(m.group("monto"))
    nuevo = MovimientoNuevo(cuenta_id=f.cuenta_id, tipo=tipo, monto=monto / 100, descripcion=desc, fecha=f.fecha)
    fecha = mov.validar_fecha(f.fecha)
    return mov.salida(db, _insertar(db, usuario["id"], nuevo, monto, desc, fecha))


@router.get("/movimientos/exportar")
def exportar(desde: str | None = None, hasta: str | None = None, usuario=Depends(usuario_actual), db=Depends(get_db)):
    """HU21: descarga los movimientos del usuario como CSV (mismo formato que la importación)."""
    desde = mov.validar_fecha(desde) if desde else None
    hasta = mov.validar_fecha(hasta) if hasta else None
    if desde and hasta and desde > hasta:
        raise HTTPException(400, "La fecha inicial no puede ser posterior a la final")
    # BOM para que Excel lea bien los acentos; la importación lo acepta (utf-8-sig).
    contenido = "\ufeff" + exportador.exportar(db, usuario["id"], desde, hasta)
    return Response(contenido.encode("utf-8"), media_type="text/csv; charset=utf-8",
                    headers={"Content-Disposition": 'attachment; filename="movimientos.csv"', "Cache-Control": "no-store"})


@router.get("/movimientos")
def buscar(
    q: str | None = None,
    desde: str | None = None,
    hasta: str | None = None,
    categoria: str | None = None,
    cuenta: int | None = None,
    tipo: str | None = None,
    limite: int = Query(200, ge=1, le=1000),
    usuario=Depends(usuario_actual),
    db=Depends(get_db),
):
    sql = ["SELECT m.* FROM movimiento m LEFT JOIN categoria c ON c.id = m.categoria_id "
           "LEFT JOIN categoria p ON p.id = c.padre_id WHERE m.usuario_id = ? AND m.eliminado = 0"]
    args: list = [usuario["id"]]
    if q:
        sql.append("AND (LOWER(m.descripcion) LIKE ? ESCAPE '\\' OR LOWER(m.nota) LIKE ? ESCAPE '\\')")
        escapado = q.lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        like = f"%{escapado}%"
        args += [like, like]
    if desde:
        sql.append("AND m.fecha >= ?")
        args.append(mov.validar_fecha(desde))
    if hasta:
        sql.append("AND m.fecha <= ?")
        args.append(mov.validar_fecha(hasta))
    if categoria:
        sql.append("AND (c.nombre = ? OR p.nombre = ?)")
        args += [categoria, categoria]
    if cuenta:
        sql.append("AND m.cuenta_id = ?")
        args.append(cuenta)
    if tipo:
        sql.append("AND m.tipo = ?")
        args.append(tipo)
    sql.append("ORDER BY m.fecha DESC, m.id DESC LIMIT ?")
    args.append(limite)
    return [mov.salida(db, f) for f in db.execute(" ".join(sql), args).fetchall()]


@router.patch("/movimientos/{movimiento_id}")
def editar(movimiento_id: int, d: MovimientoCambio, usuario=Depends(usuario_actual), db=Depends(get_db)):
    fila = mov.movimiento_del_usuario(db, usuario["id"], movimiento_id)
    if fila["tipo"] not in TIPOS_NUEVOS:
        raise HTTPException(400, "Las transferencias no se editan; elimínalas y créalas de nuevo")
    monto = fila["monto"] if d.monto is None else _monto(d.monto)
    descripcion = fila["descripcion"] if d.descripcion is None else d.descripcion.strip()
    if not descripcion:
        raise HTTPException(400, "La descripción es obligatoria")
    nota = fila["nota"] if d.nota is None else d.nota.strip()
    fecha = fila["fecha"] if d.fecha is None else mov.validar_fecha(d.fecha)
    pct = fila["mi_parte_pct"] if d.mi_parte_pct is None else d.mi_parte_pct
    reemb = bool(fila["reembolsable"]) if d.reembolsable is None else d.reembolsable
    _validar_compartido(fila["tipo"], pct, reemb)
    if not reemb and mov.recibido(db, movimiento_id) > 0:
        raise HTTPException(400, "No se puede quitar 'reembolsable': ya hay reembolsos registrados")
    # lo ya recibido no puede superar la nueva parte de los demás (RN-63)
    otros = monto - mov.propio(monto, pct)
    if reemb and mov.recibido(db, movimiento_id) > otros:
        raise HTTPException(400, "Ya se recibió más de lo que quedaría por cobrar con ese cambio")
    categoria_id, origen, revision = fila["categoria_id"], fila["origen_categoria"], bool(fila["requiere_revision"])
    if d.categoria:
        nuevo = (mov.obtener_o_crear_categoria(db, usuario["id"], d.subcategoria, d.categoria)
                 if d.subcategoria else
                 mov.obtener_o_crear_categoria(db, usuario["id"], d.categoria, None, fila["tipo"]))
        if nuevo != categoria_id:
            db.execute("INSERT INTO correccion (movimiento_id, categoria_anterior, categoria_nueva) VALUES (?,?,?)",
                       (movimiento_id, categoria_id, nuevo))
            # RN-53: la corrección se recuerda para ese comercio
            db.execute(
                "INSERT INTO regla (usuario_id, palabra_clave, categoria_id, origen) VALUES (?,?,?,'correccion') "
                "ON CONFLICT(usuario_id, palabra_clave) DO UPDATE SET categoria_id = excluded.categoria_id",
                (usuario["id"], cat.normalizar(descripcion), nuevo),
            )
        categoria_id, origen, revision = nuevo, "manual", False
    db.execute(
        "UPDATE movimiento SET monto=?, descripcion=?, nota=?, fecha=?, mi_parte_pct=?, reembolsable=?, "
        "categoria_id=?, origen_categoria=?, requiere_revision=? WHERE id=?",
        (monto, descripcion, nota, fecha, pct, int(reemb), categoria_id, origen, int(revision), movimiento_id),
    )
    tipos = alertas.reevaluar(db, usuario["id"], movimiento_id)
    db.commit()
    alertas.priorizar(db, usuario["id"], movimiento_id, tipos, ia.obtener_priorizador())
    return mov.salida(db, db.execute("SELECT * FROM movimiento WHERE id = ?", (movimiento_id,)).fetchone())


@router.delete("/movimientos/{movimiento_id}")
def eliminar(movimiento_id: int, usuario=Depends(usuario_actual), db=Depends(get_db)):
    fila = mov.movimiento_del_usuario(db, usuario["id"], movimiento_id)
    if mov.recibido(db, movimiento_id) > 0:
        raise HTTPException(400, "No se puede eliminar un gasto que ya tiene reembolsos registrados")
    if fila["grupo_transferencia"] is not None:  # RN-24: el par se elimina junto
        db.execute("UPDATE movimiento SET eliminado = 1 WHERE usuario_id = ? AND grupo_transferencia = ?",
                   (usuario["id"], fila["grupo_transferencia"]))
    else:
        db.execute("UPDATE movimiento SET eliminado = 1 WHERE id = ?", (movimiento_id,))
    db.commit()
    return {"eliminado": movimiento_id}


@router.post("/transferencias", status_code=201)
def transferir(t: TransferenciaNueva, usuario=Depends(usuario_actual), db=Depends(get_db)):
    if t.origen_id == t.destino_id:
        raise HTTPException(400, "No se puede transferir a la misma cuenta")
    origen = mov.cuenta_del_usuario(db, usuario["id"], t.origen_id)
    destino = mov.cuenta_del_usuario(db, usuario["id"], t.destino_id)
    monto = _monto(t.monto)
    fecha = mov.validar_fecha(t.fecha)
    uid = usuario["id"]
    nota = t.nota.strip()
    sal = db.execute(
        "INSERT INTO movimiento (usuario_id, cuenta_id, fecha, monto, tipo, nota, descripcion) "
        "VALUES (?,?,?,?, 'transferencia_salida', ?, ?)",
        (uid, t.origen_id, fecha, monto, nota, f"Transferencia a {destino['nombre']}"),
    ).lastrowid
    ent = db.execute(
        "INSERT INTO movimiento (usuario_id, cuenta_id, fecha, monto, tipo, nota, descripcion, grupo_transferencia) "
        "VALUES (?,?,?,?, 'transferencia_entrada', ?, ?, ?)",
        (uid, t.destino_id, fecha, monto, nota, f"Transferencia desde {origen['nombre']}", sal),
    ).lastrowid
    db.execute("UPDATE movimiento SET grupo_transferencia = ? WHERE id = ?", (sal, sal))
    db.commit()

    def cargar(movimiento_id: int):
        return mov.salida(db, db.execute("SELECT * FROM movimiento WHERE id = ?", (movimiento_id,)).fetchone())

    return {"grupo": sal, "salida": cargar(sal), "entrada": cargar(ent)}


@router.post("/movimientos/{movimiento_id}/reembolsos", status_code=201)
def reembolsar(movimiento_id: int, r: ReembolsoNuevo, usuario=Depends(usuario_actual), db=Depends(get_db)):
    fila = mov.movimiento_del_usuario(db, usuario["id"], movimiento_id)
    if fila["tipo"] != "gasto" or not fila["reembolsable"]:
        raise HTTPException(400, "Ese gasto no está marcado como reembolsable")
    mov.cuenta_del_usuario(db, usuario["id"], r.cuenta_id)
    monto = _monto(r.monto)
    pendiente = mov.por_cobrar(db, fila)
    if monto > pendiente:
        raise HTTPException(400, f"El reembolso ({monto}) supera lo que falta por cobrar ({pendiente})")
    db.execute("INSERT INTO reembolso (movimiento_id, cuenta_id, monto, fecha) VALUES (?,?,?,?)",
               (movimiento_id, r.cuenta_id, monto, mov.validar_fecha(r.fecha)))
    db.commit()
    return mov.salida(db, mov.movimiento_del_usuario(db, usuario["id"], movimiento_id))


@router.get("/por-cobrar")
def lista_por_cobrar(usuario=Depends(usuario_actual), db=Depends(get_db)):
    filas = db.execute(
        "SELECT * FROM movimiento WHERE usuario_id = ? AND eliminado = 0 AND tipo = 'gasto' AND reembolsable = 1 "
        "ORDER BY fecha, id",
        (usuario["id"],),
    ).fetchall()
    items = [mov.salida(db, f) for f in filas]
    pendientes = [i for i in items if i["por_cobrar"] > 0]
    return {"total": sum(i["por_cobrar"] for i in pendientes), "movimientos": pendientes}
