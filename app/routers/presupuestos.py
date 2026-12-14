"""HU12: presupuestos mensuales por categoría."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel

from app.deps import get_db, usuario_actual
from app.dinero import Monto, MontoInvalido, a_centavos
from app.servicios import panel
from app.servicios.periodos import rango_de_mes, validar_mes

router = APIRouter(tags=["presupuestos"])


class PresupuestoNuevo(BaseModel):
    categoria: str
    mes: str
    limite: Monto


@router.put("/presupuestos")
def fijar(p: PresupuestoNuevo, usuario=Depends(usuario_actual), db=Depends(get_db)):
    mes = validar_mes(p.mes)
    try:
        limite = a_centavos(p.limite)
    except MontoInvalido as e:
        raise HTTPException(400, str(e)) from None
    fila = db.execute(
        "SELECT id FROM categoria WHERE usuario_id = ? AND nombre = ? ORDER BY padre_id IS NOT NULL, id LIMIT 1",
        (usuario["id"], p.categoria.strip())).fetchone()
    if fila is None:
        raise HTTPException(400, "Esa categoría no existe; créala primero")
    cid = fila["id"]
    db.execute(
        "INSERT INTO presupuesto (usuario_id, categoria_id, mes, limite) VALUES (?,?,?,?) "
        "ON CONFLICT(usuario_id, categoria_id, mes) DO UPDATE SET limite = excluded.limite",
        (usuario["id"], cid, mes, limite))
    db.commit()
    return {"categoria": p.categoria.strip(), "mes": mes, "limite": limite}


@router.get("/presupuestos")
def progreso(mes: str | None = None, usuario=Depends(usuario_actual), db=Depends(get_db)):
    mes = validar_mes(mes)
    desde, hasta = rango_de_mes(mes)
    filas = db.execute(
        "SELECT p.categoria_id, c.nombre, p.limite FROM presupuesto p JOIN categoria c ON c.id = p.categoria_id "
        "WHERE p.usuario_id = ? AND p.mes = ? ORDER BY c.nombre", (usuario["id"], mes)).fetchall()
    items = []
    for f in filas:
        gastado = panel.gasto_de_categoria(db, usuario["id"], f["categoria_id"], desde, hasta)
        pct, estado = panel.estado_presupuesto(gastado, f["limite"])
        items.append({"categoria": f["nombre"], "limite": f["limite"], "gastado": gastado,
                      "restante": f["limite"] - gastado, "porcentaje": pct, "estado": estado})
    return {"mes": mes, "presupuestos": items}
