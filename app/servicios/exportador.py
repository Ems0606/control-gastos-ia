"""Exportación de movimientos a CSV con el mismo formato que acepta la importación (RN-110 a RN-112)."""
import csv
import io
from datetime import date

ENCABEZADO = ["Date", "Account", "Category", "Subcategory", "Note", "Amount", "Income/Expense", "Description"]
TIPOS = {"gasto": "Expenses", "ingreso": "Income",
         "transferencia_salida": "Transfer-Out", "transferencia_entrada": "Transfer-In"}
INICIOS_DE_FORMULA = ("=", "+", "-", "@", "\t", "\r")


def neutralizar(texto: str | None) -> str:
    """RN-111: una hoja de cálculo no debe ejecutar como fórmula un texto que el usuario escribió."""
    texto = texto or ""
    return "'" + texto if texto.startswith(INICIOS_DE_FORMULA) else texto


def monto_en_dolares(centavos: int) -> str:
    """Los montos se guardan en centavos enteros; se escriben con punto y 2 decimales, sin flotantes."""
    return f"{centavos // 100}.{centavos % 100:02d}"


def exportar(db, usuario_id: int, desde: str | None = None, hasta: str | None = None) -> str:
    """Devuelve el CSV (texto) de los movimientos del usuario que no están eliminados (RN-112)."""
    sql = ["SELECT m.fecha, m.monto, m.tipo, m.nota, m.descripcion, cu.nombre AS cuenta, "
           "c.nombre AS categoria, p.nombre AS padre "
           "FROM movimiento m JOIN cuenta cu ON cu.id = m.cuenta_id "
           "LEFT JOIN categoria c ON c.id = m.categoria_id LEFT JOIN categoria p ON p.id = c.padre_id "
           "WHERE m.usuario_id = ? AND m.eliminado = 0"]
    args: list = [usuario_id]
    if desde:
        sql.append("AND m.fecha >= ?")
        args.append(desde)
    if hasta:
        sql.append("AND m.fecha <= ?")
        args.append(hasta)
    # La salida de una transferencia queda justo antes de su entrada: así la importación las reconoce como par.
    sql.append("ORDER BY m.fecha, COALESCE(m.grupo_transferencia, m.id), m.id")
    salida = io.StringIO()
    escritor = csv.writer(salida)
    escritor.writerow(ENCABEZADO)
    for f in db.execute(" ".join(sql), args).fetchall():
        categoria, subcategoria = (f["padre"], f["categoria"]) if f["padre"] else (f["categoria"], "")
        escritor.writerow([
            date.fromisoformat(f["fecha"]).strftime("%m/%d/%Y"),
            neutralizar(f["cuenta"]), neutralizar(categoria), neutralizar(subcategoria), neutralizar(f["nota"]),
            monto_en_dolares(f["monto"]), TIPOS[f["tipo"]], neutralizar(f["descripcion"]),
        ])
    return salida.getvalue()
