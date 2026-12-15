<!-- rol: implementador | modelo: qwen2.5-coder:3b | fecha: 2026-12-14 | salida de IA: es una propuesta, no evidencia hasta que la persona la revise -->

### app/servicios/exportador.py
```python
import csv
from datetime import datetime

from app.dinero import Monto, a_centavos
from app.models import Movimiento
from app.servicios import categorizacion as cat

def exportar(db, usuario_id, desde=None, hasta=None) -> str:
    sql = "SELECT * FROM movimiento WHERE usuario_id = ? AND eliminado = 0"
    args = [usuario_id]
    if desde:
        sql += " AND fecha >= ?"
        args.append(desde)
    if hasta:
        sql += " AND fecha <= ?"
        args.append(hasta)
    sql += " ORDER BY fecha, COALESCE(grupo_transferencia, id), id"

    movimientos = db.execute(sql, args).fetchall()

    with open("movimientos.csv", "w", newline="") as csvfile:
        writer = csv.writer(csvfile)
        writer.writerow(["Date", "Account", "Category", "Subcategory", "Note", "Amount", "Income/Expense", "Description"])
        for movimiento in movimientos:
            writer.writerow([
                movimiento.fecha.strftime("%m/%d/%Y"),
                movimiento.cuenta_id,
                movimiento.categoria,
                movimiento.subcategoria,
                movimiento.nota.replace("'", ""),
                a_centavos(movimiento.monto),
                "Expenses" if movimiento.tipo == "gasto" else "Income",
                movimiento.descripcion.replace("'", "")
            ])

    return "movimientos.csv"
```

### tests/test_exportador.py
```python
import pytest
from datetime import datetime

from app.servicios import exportador
from app.models import Movimiento

@pytest.mark.parametrize("desde, hasta, expected", [
    (None, None, ["Date", "Account", "Category", "Subcategory", "Note", "Amount", "Income/Expense", "Description"]),
    ("2023-01-01", "2023-12-31", ["Date", "Account", "Category", "Subcategory", "Note", "Amount", "Income/Expense", "Description"]),
    ("2023-01-01", "2023-01-15", ["Date", "Account", "Category", "Subcategory", "Note", "Amount", "Income/Expense", "Description"]),
])
def test_exportar(desde, hasta, expected):
    db = pytest.db
    usuario_id = 1
    movimientos = [
        Movimiento(id=1, usuario_id=usuario_id, cuenta_id=1, categoria="Food", subcategoria="Lunch", monto=500, tipo="gasto", fecha=datetime(2023, 1, 1)),
        Movimiento(id=2, usuario_id=usuario_id, cuenta_id=2, categoria="Transportation", subcategoria="Car", monto=100, tipo="ingreso", fecha=datetime(2023, 1, 15)),
    ]
    db.execute("INSERT INTO movimiento (id, usuario_id, cuenta_id, categoria_id, fecha, monto, tipo, nota, descripcion, mi_parte_pct, reembolsable, origen_categoria, confianza, requiere_revision) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (1, usuario_id, 1, 1, datetime(2023, 1, 1), 500, "gasto", "Lunch", "Lunch", 100, False, "manual", None, False))
    db.execute("INSERT INTO movimiento (id, usuario_id, cuenta_id, categoria_id, fecha, monto, tipo, nota, descripcion, mi_parte_pct, reembolsable, origen_categoria, confianza, requiere_revision) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)", (2, usuario_id, 2, 2, datetime(2023, 1, 15), 100, "ingreso", "Car", "Car", 100, False, "manual", None, False))
    db.commit()

    result = exportador.exportar(db, usuario_id, desde, hasta)
    with open(result, "r") as csvfile:
        reader = csv.reader(csvfile)
        header = next(reader)
        assert header == expected

    pytest.db.execute("DELETE FROM movimiento WHERE usuario_id = ?", (usuario_id,))
    pytest.db.commit()
```

### app/routers/movimientos.py
```python
from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, StrictBool, StrictInt

from app.deps import get_db, usuario_actual
from app.dinero import Monto, MontoInvalido, a_centavos
from app.servicios import alertas, ia
from app.servicios import categorizacion as cat
from app.servicios import movimientos as mov
from app.servicios import exportador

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


@router.get("/movimientos/exportar", status_code=200, response_class=FileResponse)
def exportar(
    desde: str | None = Query(None, description="Fecha de inicio del rango (formato mm/dd/yyyy)"),
    hasta: str | None = Query(None, description="Fecha de fin del rango (formato mm/dd/yyyy)"),
    usuario=Depends(usuario_actual),
    db=Depends(get_db),
):
    if desde and hasta:
        desde = datetime.strptime(desde, "%m/%d/%Y")
        hasta = datetime.strptime(hasta, "%m/%d/%Y")
        if desde > hasta:
            raise HTTPException(400, "El rango debe ser desde una fecha anterior a la fecha final")
    return exportador.exportar(db, usuario["id"], desde, hasta)
```
