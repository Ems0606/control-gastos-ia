"""Conversión de montos a centavos enteros (RN-01, RN-02)."""
from decimal import Decimal, InvalidOperation
from typing import Union

from pydantic import StrictFloat, StrictInt, StrictStr

# Tipo de entrada para montos: un booleano nunca es un monto (se rechaza con 422).
Monto = Union[StrictInt, StrictFloat, StrictStr]


class MontoInvalido(ValueError):
    pass


def a_centavos(valor, permitir_cero: bool = False) -> int:
    """Acepta número o texto ("8.50", "8,50"); devuelve centavos enteros."""
    if isinstance(valor, bool):
        raise MontoInvalido("Monto inválido")
    texto = str(valor).strip().replace(",", ".")
    try:
        d = Decimal(texto)
    except InvalidOperation:
        raise MontoInvalido("Monto inválido") from None
    if not d.is_finite():
        raise MontoInvalido("Monto inválido")
    if d.as_tuple().exponent < -2:
        raise MontoInvalido("El monto admite máximo 2 decimales")
    centavos = int(d * 100)
    if centavos < 0 or (centavos == 0 and not permitir_cero):
        raise MontoInvalido("El monto debe ser positivo")
    return centavos
