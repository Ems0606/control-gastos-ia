"""Rangos de fechas (RN-03: la semana empieza en lunes)."""
import calendar
from datetime import date, timedelta

from fastapi import HTTPException

from app.servicios.movimientos import validar_fecha


def rango_semana(fecha: date) -> tuple[date, date]:
    lunes = fecha - timedelta(days=fecha.weekday())
    return lunes, lunes + timedelta(days=6)


def rango_mes(fecha: date) -> tuple[date, date]:
    return fecha.replace(day=1), fecha.replace(day=calendar.monthrange(fecha.year, fecha.month)[1])


def validar_mes(mes: str | None) -> str:
    if mes is None:
        return date.today().strftime("%Y-%m")
    try:
        date.fromisoformat(mes + "-01")
    except ValueError:
        raise HTTPException(400, "El mes debe tener el formato AAAA-MM") from None
    if len(mes) != 7:
        raise HTTPException(400, "El mes debe tener el formato AAAA-MM")
    return mes


def rango_de_mes(mes: str) -> tuple[str, str]:
    d1, d2 = rango_mes(date.fromisoformat(mes + "-01"))
    return d1.isoformat(), d2.isoformat()


def resolver(periodo: str, fecha: str | None) -> tuple[date, date]:
    f = date.fromisoformat(validar_fecha(fecha))
    if periodo == "semana":
        return rango_semana(f)
    if periodo == "mes":
        return rango_mes(f)
    raise HTTPException(400, "El periodo debe ser semana o mes")
