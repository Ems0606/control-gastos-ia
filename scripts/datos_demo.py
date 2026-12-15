"""Carga datos SINTÉTICOS de demostración en una instancia en ejecución.

Uso: python scripts/datos_demo.py http://127.0.0.1:8000
Crea el usuario demo@ejemplo.com (contraseña demo-clave-1) con cuentas, movimientos de los
últimos tres meses, presupuestos, un gasto compartido con reembolso y un par de anomalías.
"""
import sys
from datetime import date, timedelta

import httpx

BASE = (sys.argv[1] if len(sys.argv) > 1 else "http://127.0.0.1:8000").rstrip("/")
CORREO, CLAVE = "demo@ejemplo.com", "demo-clave-1"


def main(c=None):
    c = c or httpx.Client(base_url=BASE, timeout=30)
    c.post("/auth/registro", json={"correo": CORREO, "contrasena": CLAVE})
    token = c.post("/auth/login", json={"correo": CORREO, "contrasena": CLAVE}).json()["token"]
    c.headers["Authorization"] = "Bearer " + token
    if c.get("/cuentas").json():
        print("La cuenta demo ya tiene datos; no se carga nada más.")
        return
    cuentas = {n: c.post("/cuentas", json={"nombre": n, "tipo": t, "saldo_inicial": s}).json()["id"]
               for n, t, s in [
                   ("Efectivo", "efectivo", 40), ("Débito", "debito", 600), ("Ahorros", "ahorro", 1500), ("Visa", "credito", 0)]}
    hoy = date.today()
    mes0 = hoy.replace(day=1)

    def dia(mes_atras, d):
        m = mes0
        for _ in range(mes_atras):
            m = (m - timedelta(days=1)).replace(day=1)
        return min(m.replace(day=d), hoy if mes_atras == 0 else m.replace(day=28)).isoformat()

    def mov(cuenta, monto, fecha, desc, cat=None, **extra):
        body = {"cuenta_id": cuentas[cuenta], "monto": monto, "fecha": fecha, "descripcion": desc, **extra}
        if cat:
            body["categoria"] = cat
        r = c.post("/movimientos", json=body)
        if r.status_code != 201:
            raise RuntimeError(f"No se pudo cargar «{desc}»: {r.status_code} {r.text}")
        return r.json()

    for k in (2, 1, 0):  # tres meses
        mov("Débito", 1200, dia(k, 1), "Sueldo", "Ingresos", tipo="ingreso")
        mov("Débito", 300, dia(k, 2), "Renta", "Hogar")
        gastos_del_mes = [
            (3, 28, "Supermercado Central"), (8, 31, "Supermercado Central"), (14, 26, "Supermercado Central"),
            (4, 9, "Almuerzo"), (6, 11, "Cena"), (9, 10, "Desayuno"), (12, 12, "Almuerzo"), (15, 9, "Almuerzo"),
            (5, 3, "Metro"), (10, 3, "Metro"), (16, 6, "Taxi"), (7, 12, "Cine"),
        ]
        for d, monto, desc in gastos_del_mes:
            if k == 0 and d > hoy.day:
                continue
            mov("Visa" if monto > 20 else "Efectivo", monto, dia(k, d), desc)
    # compartido con reembolso
    cena = mov("Visa", 90, dia(0, 1), "Cena de cumpleaños", "Comida", mi_parte_pct=25, reembolsable=True)
    c.post(f"/movimientos/{cena['id']}/reembolsos", json={"cuenta_id": cuentas["Débito"], "monto": 30, "fecha": dia(0, 1)})
    # anomalías sembradas y duplicado
    mov("Visa", 75, dia(0, 1), "Cena de celebración", "Comida")
    mov("Efectivo", 6, dia(0, 1), "Suscripción música")
    mov("Efectivo", 6, dia(0, 1), "Suscripción música")
    # pago parcial de la tarjeta
    c.post("/transferencias", json={"origen_id": cuentas["Débito"], "destino_id": cuentas["Visa"], "monto": 100,
                                    "fecha": dia(0, 1), "nota": "Pago de tarjeta"})
    mes = hoy.strftime("%Y-%m")
    for cat, lim in [("Comida", 150), ("Hogar", 320), ("Transporte", 40), ("Supermercado", 90)]:
        c.put("/presupuestos", json={"categoria": cat, "mes": mes, "limite": lim})
    print("Datos de demostración cargados. Entra con", CORREO, "y la contraseña", CLAVE)


if __name__ == "__main__":
    main()
