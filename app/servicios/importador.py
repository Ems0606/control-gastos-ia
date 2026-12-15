"""Importación de movimientos desde un archivo de texto (RN-40 a RN-45).

Formato: encabezado `Date, Account, Category, Subcategory, Note, Amount,
Income/Expense, Description`, separado por tabulación o coma.
El texto del archivo es dato: se guarda tal cual y nunca se ejecuta (RN-45, RN-80).
"""
import csv
import hashlib
import io
import re
from datetime import datetime

from app.dinero import MontoInvalido, a_centavos
from app.servicios import alertas
from app.servicios import categorizacion as cat
from app.servicios.movimientos import obtener_o_crear_categoria

COLUMNAS = ["date", "account", "category", "subcategory", "note", "amount", "income/expense", "description"]
TIPOS = {"expenses": "gasto", "expense": "gasto", "income": "ingreso",
         "transfer-out": "transferencia_salida", "transfer-in": "transferencia_entrada"}
MAX_FILAS = 5000
MAX_LLAMADAS_IA = 30  # tope por archivo: el resto queda para revisión manual


class ArchivoInvalido(ValueError):
    pass


class _ConTope:
    """Cuenta TODAS las llamadas a la IA (también las que fallan) y deja de llamar al llegar al tope."""

    def __init__(self, clasificador, tope: int):
        self._c, self._tope, self.llamadas = clasificador, tope, 0

    def clasificar(self, descripcion, catalogo):
        if self._c is None or self.llamadas >= self._tope:
            return None
        self.llamadas += 1
        return self._c.clasificar(descripcion, catalogo)


class _ConTopePrioridad:
    def __init__(self, priorizador, tope: int):
        self._p, self._tope, self.llamadas = priorizador, tope, 0

    def prioridad(self, resumen):
        if self._p is None or self.llamadas >= self._tope:
            return None
        self.llamadas += 1
        return self._p.prioridad(resumen)


def _fecha(texto: str) -> str:
    texto = texto.strip()
    for formato in ("%m/%d/%Y", "%Y-%m-%d"):
        try:
            if formato == "%Y-%m-%d" and not re.fullmatch(r"\d{4}-\d{2}-\d{2}", texto):
                continue
            return datetime.strptime(texto, formato).date().isoformat()
        except ValueError:
            continue
    raise ValueError("Fecha inválida (use mm/dd/aaaa o AAAA-MM-DD)")


def _tipo_cuenta(nombre: str) -> str:
    n = nombre.lower()
    if any(x in n for x in ("visa", "amex", "mastercard", "tarjeta", "credit", "crédit")):
        return "credito"
    if any(x in n for x in ("ahorro", "saving")):
        return "ahorro"
    if any(x in n for x in ("efectivo", "cash")):
        return "efectivo"
    return "debito"


def _cuenta(db, usuario_id: int, nombre: str, creadas: set) -> int:
    nombre = nombre.strip()
    fila = db.execute("SELECT id FROM cuenta WHERE usuario_id = ? AND LOWER(nombre) = LOWER(?)", (usuario_id, nombre)).fetchone()
    if fila:
        return fila["id"]
    cur = db.execute("INSERT INTO cuenta (usuario_id, nombre, tipo) VALUES (?, ?, ?)",
                     (usuario_id, nombre, _tipo_cuenta(nombre)))
    creadas.add(nombre)
    return cur.lastrowid


def _sin_neutralizar(texto: str) -> str:
    """Deshace la comilla que la exportación antepone a un texto que parece fórmula (RN-111)."""
    return texto[1:] if len(texto) > 1 and texto[0] == "'" and texto[1] in "=+-@" else texto


def leer(contenido: bytes) -> list[tuple[int, dict]]:
    """Devuelve [(número de línea, fila)]. Lanza ArchivoInvalido si el encabezado no sirve."""
    try:
        texto = contenido.decode("utf-8-sig")
    except UnicodeDecodeError:
        raise ArchivoInvalido("El archivo debe estar en UTF-8") from None
    lineas = texto.splitlines()
    if not lineas:
        raise ArchivoInvalido("El archivo está vacío")
    delim = "\t" if lineas[0].count("\t") >= lineas[0].count(",") else ","
    lector = csv.reader(io.StringIO(texto), delimiter=delim)
    encabezado = [c.strip().lower() for c in next(lector)]
    faltan = [c for c in COLUMNAS if c not in encabezado]
    if faltan:
        raise ArchivoInvalido("Faltan columnas: " + ", ".join(faltan))
    filas = []
    for campos in lector:
        linea = lector.line_num
        if not any(c.strip() for c in campos):
            continue
        filas.append((linea, {k: _sin_neutralizar(campos[i].strip() if i < len(campos) else "") for i, k in enumerate(encabezado)}))
        if len(filas) > MAX_FILAS:
            raise ArchivoInvalido(f"El archivo supera el máximo de {MAX_FILAS} filas")
    return filas


def _huella(usuario_id, base: str, apariciones: dict) -> str:
    """RN-42: misma fila repetida dentro del archivo = movimientos distintos por número de aparición."""
    apariciones[base] = apariciones.get(base, 0) + 1
    return hashlib.sha256(f"{usuario_id}|{base}|{apariciones[base]}".encode()).hexdigest()


def importar(db, usuario_id: int, contenido: bytes, clasificador=None, priorizador=None) -> dict:
    filas = leer(contenido)
    resumen = {"importados": 0, "duplicados": 0, "invalidos": [], "cuentas_creadas": []}
    apariciones: dict = {}
    creadas: set = set()
    ia_limitada = _ConTope(clasificador, MAX_LLAMADAS_IA)
    prioridad_limitada = _ConTopePrioridad(priorizador, MAX_LLAMADAS_IA)
    pendientes_prioridad: list = []
    i = 0
    while i < len(filas):
        linea, f = filas[i]
        i += 1
        try:
            tipo = TIPOS.get(f["income/expense"].lower())
            if tipo is None:
                raise ValueError("Tipo no reconocido (Expenses, Income, Transfer-Out, Transfer-In)")
            fecha = _fecha(f["date"])
            monto = a_centavos(f["amount"])
            if not f["account"].strip():
                raise ValueError("Falta la cuenta")
            descripcion = (f["description"] or f["note"]).strip()
            if tipo in ("gasto", "ingreso") and not descripcion:
                raise ValueError("Falta la descripción")
        except (ValueError, MontoInvalido) as e:
            resumen["invalidos"].append({"linea": linea, "motivo": str(e)})
            continue

        if tipo == "transferencia_salida":
            # RN-41: la salida va seguida de su entrada (mismo monto y fecha)
            if i >= len(filas) or filas[i][1]["income/expense"].lower() != "transfer-in":
                resumen["invalidos"].append({"linea": linea, "motivo": "Transferencia sin su fila Transfer-In"})
                continue
            linea2, f2 = filas[i]
            try:
                if _fecha(f2["date"]) != fecha or a_centavos(f2["amount"]) != monto:
                    raise ValueError("La entrada no coincide en fecha y monto con la salida")
            except (ValueError, MontoInvalido) as e:
                resumen["invalidos"].append({"linea": linea2, "motivo": str(e)})
                i += 1
                continue
            i += 1
            if f["account"].strip().lower() == f2["account"].strip().lower():
                resumen["invalidos"].append({"linea": linea, "motivo": "La transferencia usa la misma cuenta de origen y destino"})
                continue
            h1 = _huella(usuario_id, f"{fecha}|{f['account']}|{monto}|{f['note']}|{tipo}", apariciones)
            if db.execute("SELECT 1 FROM movimiento WHERE usuario_id = ? AND huella = ?", (usuario_id, h1)).fetchone():
                resumen["duplicados"] += 2  # la salida y la entrada
                _huella(usuario_id, f"{fecha}|{f2['account']}|{monto}|{f2['note']}|transferencia_entrada", apariciones)
                continue
            o = _cuenta(db, usuario_id, f["account"], creadas)
            d = _cuenta(db, usuario_id, f2["account"], creadas)
            nota = f["note"]
            desc = descripcion or f"Transferencia a {f2['account']}"
            sal = db.execute(
                "INSERT INTO movimiento (usuario_id, cuenta_id, fecha, monto, tipo, nota, descripcion, huella, "
                "origen_categoria) VALUES (?,?,?,?, 'transferencia_salida', ?, ?, ?, 'importado')",
                (usuario_id, o, fecha, monto, nota, desc, h1)).lastrowid
            h2 = _huella(usuario_id, f"{fecha}|{f2['account']}|{monto}|{f2['note']}|transferencia_entrada", apariciones)
            db.execute(
                "INSERT INTO movimiento (usuario_id, cuenta_id, fecha, monto, tipo, nota, descripcion, huella, "
                "grupo_transferencia, origen_categoria) VALUES (?,?,?,?, 'transferencia_entrada', ?, ?, ?, ?, 'importado')",
                (usuario_id, d, fecha, monto, f2["note"], f2["description"] or desc, h2, sal))
            db.execute("UPDATE movimiento SET grupo_transferencia = ? WHERE id = ?", (sal, sal))
            resumen["importados"] += 2
            continue
        if tipo == "transferencia_entrada":
            resumen["invalidos"].append({"linea": linea, "motivo": "Transfer-In sin su fila Transfer-Out"})
            continue

        h = _huella(usuario_id, f"{fecha}|{f['account']}|{monto}|{f['note']}|{tipo}|{descripcion}", apariciones)
        if db.execute("SELECT 1 FROM movimiento WHERE usuario_id = ? AND huella = ?", (usuario_id, h)).fetchone():
            resumen["duplicados"] += 1
            continue
        cuenta_id = _cuenta(db, usuario_id, f["account"], creadas)
        tipo_cat = "ingreso" if tipo == "ingreso" else "gasto"
        if f["category"]:
            categoria_id = (obtener_o_crear_categoria(db, usuario_id, f["subcategory"], f["category"], tipo_cat)
                            if f["subcategory"] else obtener_o_crear_categoria(db, usuario_id, f["category"], None, tipo_cat))
            origen, confianza, revision = "importado", None, False
        else:
            categoria_id, origen, confianza, revision = cat.categorizar(
                db, usuario_id, descripcion, ia_limitada, tipo)
        nuevo_id = db.execute(
            "INSERT INTO movimiento (usuario_id, cuenta_id, categoria_id, fecha, monto, tipo, nota, descripcion, huella, "
            "origen_categoria, confianza, requiere_revision) VALUES (?,?,?,?,?,?,?,?,?,?,?,?)",
            (usuario_id, cuenta_id, categoria_id, fecha, monto, tipo, f["note"], descripcion, h, origen, confianza,
             int(revision))).lastrowid
        con_alerta = alertas.evaluar(db, usuario_id, nuevo_id)
        if con_alerta:
            pendientes_prioridad.append((nuevo_id, con_alerta))
        resumen["importados"] += 1
    db.commit()
    for mid, tipos in pendientes_prioridad:  # tras confirmar, sin la base bloqueada
        alertas.priorizar(db, usuario_id, mid, tipos, prioridad_limitada)
    resumen["cuentas_creadas"] = sorted(creadas)
    return resumen
