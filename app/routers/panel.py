"""HU13: panel con vista semanal y mensual."""
from datetime import date, timedelta

from fastapi import APIRouter, Depends, HTTPException

from app.deps import get_db, usuario_actual
from app.servicios import panel
from app.servicios.periodos import rango_de_mes, rango_mes, resolver, validar_mes

router = APIRouter(prefix="/panel", tags=["panel"])


@router.get("/resumen")
def resumen(periodo: str = "mes", fecha: str | None = None, usuario=Depends(usuario_actual), db=Depends(get_db)):
    desde, hasta = resolver(periodo, fecha)
    d, h = desde.isoformat(), hasta.isoformat()
    uid = usuario["id"]
    salida = {"periodo": periodo, "desde": d, "hasta": h, **panel.totales(db, uid, d, h),
              "por_categoria": panel.por_categoria(db, uid, d, h), "por_dia": panel.por_dia(db, uid, d, h)}
    hoy = date.fromisoformat(fecha) if fecha else date.today()
    transcurridos = min(max((hoy - desde).days + 1, 1), (hasta - desde).days + 1)
    total_dias = (hasta - desde).days + 1
    salida["promedio_diario"] = salida["gastos_propios"] // transcurridos
    if periodo == "mes":
        mes = desde.strftime("%Y-%m")
        pres = db.execute("SELECT categoria_id, limite FROM presupuesto WHERE usuario_id = ? AND mes = ?", (uid, mes)).fetchall()
        limite = sum(p["limite"] for p in pres)
        gastado = sum(panel.gasto_de_categoria(db, uid, p["categoria_id"], d, h) for p in pres)
        proyeccion = gastado * total_dias // transcurridos
        salida["ritmo"] = {"limite_total": limite, "gastado_en_presupuestos": gastado,
                           "dias_transcurridos": transcurridos, "dias_del_mes": total_dias,
                           "proyeccion": proyeccion,
                           "estado": ("sin_presupuesto" if limite == 0 else
                                      "se_pasaria" if proyeccion > limite else "en_ritmo")}
    return salida


@router.get("/categorias")
def categorias(mes: str | None = None, usuario=Depends(usuario_actual), db=Depends(get_db)):
    desde, hasta = rango_de_mes(validar_mes(mes))
    return panel.por_categoria(db, usuario["id"], desde, hasta)


@router.get("/evolucion")
def evolucion(meses: int = 6, hasta: str | None = None, usuario=Depends(usuario_actual), db=Depends(get_db)):
    if not 1 <= meses <= 24:
        raise HTTPException(400, "meses debe estar entre 1 y 24")
    fin = date.fromisoformat(validar_mes(hasta) + "-01")
    lista = []
    actual = fin
    for _ in range(meses):
        lista.append(actual)
        actual = (actual - timedelta(days=1)).replace(day=1)
    out = []
    for m in reversed(lista):
        d, h = (x.isoformat() for x in rango_mes(m))
        out.append({"mes": m.strftime("%Y-%m"), **panel.totales(db, usuario["id"], d, h)})
    return out
