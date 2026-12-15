# Spec: API

Versión 1.0. Formato JSON. Autenticación con cabecera `Authorization: Bearer <token>` (salvo registro e inicio de sesión). Errores: `{"detalle": "mensaje"}` con 400 (datos inválidos), 401 (sin sesión), 404 (no existe o no es tuyo) o 422 (esquema inválido).

| Método y ruta | Descripción | Reglas |
| --- | --- | --- |
| `GET /salud` | Estado del servicio | |
| `POST /auth/registro` | Crea usuario `{correo, contrasena}` | RN-10 |
| `POST /auth/login` | Devuelve `{token}` | RN-10, RN-12 |
| `GET /yo`, `PATCH /yo` | Perfil y moneda | RN-04 |
| `GET /cuentas`, `POST /cuentas` | Lista y crea cuentas con saldo | RN-20, RN-21, RN-22 |
| `PATCH /cuentas/{id}` | Renombra o cambia el saldo inicial | |
| `GET /categorias`, `POST /categorias` | Categorías y subcategorías | |
| `GET /movimientos/exportar` | Descarga los movimientos del usuario como CSV (`text/csv`); filtros opcionales `desde` y `hasta` en `AAAA-MM-DD`; 400 si una fecha es inválida o el rango está invertido | RN-110 a RN-113 |
| `GET /movimientos` | Busca con `q`, `desde`, `hasta`, `categoria`, `cuenta`, `tipo` | RN-33 |
| `POST /movimientos` | Crea gasto o ingreso | RN-01 a RN-03, RN-30, RN-31, RN-50 a RN-54, RN-60 |
| `POST /movimientos/frase` | Crea un gasto desde una frase | RN-32 |
| `PATCH /movimientos/{id}` | Edita monto, descripción, categoría, mi parte, reembolsable | RN-53, RN-60 |
| `DELETE /movimientos/{id}` | Elimina (lógico) | RN-33, RN-24 |
| `POST /transferencias` | Crea el par de movimientos | RN-23, RN-24 |
| `POST /movimientos/{id}/reembolsos` | Registra un reembolso recibido | RN-62, RN-63 |
| `GET /por-cobrar` | Lista de lo pendiente de reembolso | RN-62, RN-64 |
| `POST /importar` | Carga un archivo (multipart) y devuelve `{importados, duplicados, invalidos[]}` | RN-40 a RN-45 |
| `GET /presupuestos?mes=AAAA-MM` | Límites y progreso | RN-70 a RN-72 |
| `PUT /presupuestos` | Fija el límite de una categoría y mes | RN-70 |
| `GET /panel/resumen?periodo=semana\|mes&fecha=` | Totales, balance y ritmo contra el presupuesto | RN-03, RN-61 |
| `GET /panel/categorias`, `GET /panel/evolucion` | Datos para los gráficos | RN-61 |
| `GET /alertas`, `PATCH /alertas/{id}` | Alertas y su estado | RN-90 a RN-93 |
| `POST /asistente/preguntar` | `{pregunta}` → respuesta con la cifra calculada | RN-100, RN-101 |
| `GET /resumen?mes=AAAA-MM` | Resumen con consejos | RN-102 |

## Ejemplos

`POST /movimientos/frase` → `{"frase": "almuerzo 8.50", "cuenta_id": 1}`
→ `201 {"id": 12, "descripcion": "almuerzo", "monto": 850, "categoria": "Comida", "requiere_revision": false}`

`POST /asistente/preguntar` → `{"pregunta": "¿cuánto gasté en transporte el mes pasado?"}`
→ `200 {"filtro": {"operacion": "suma", "categoria": "Transporte", "desde": "2026-11-01", "hasta": "2026-11-30"}, "resultado": 4235, "respuesta": "Gastaste 42.35 en Transporte en noviembre."}`
