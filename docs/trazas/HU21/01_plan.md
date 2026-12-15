<!-- rol: persona (aprobación) | fecha: 2026-12-14 | Plan aprobado con correcciones sobre 01_plan_original_ia.md. La revisión la hizo Claude Code en nombre de la persona responsable, por delegación suya. -->

## Plan aprobado de HU21 — exportar movimientos a CSV

### Decisión sobre la propuesta del Planificador
- **Aprobado:** el objetivo, los cinco criterios AC21.1 a AC21.5 y la lista de casos de prueba (neutralización de fórmulas, rango, eliminados, fecha inválida, rango invertido).
- **Rechazado:** la estructura de archivos. Proponía `movimientos/exportar.py`, `models/movimiento.py`, `schemas/movimiento.py` y `utils/csv_utils.py`, carpetas que este proyecto no tiene, y seis archivos de prueba sueltos.
- **Rechazado:** las «preguntas para la persona»: ya están resueltas en RN-110 a RN-112 (el plan no las leyó). Faltaba tratar las transferencias.

### Pasos aprobados (estructura real del proyecto)
1. `app/servicios/exportador.py` (nuevo): función `exportar(db, usuario_id, desde, hasta) -> str` que arma el CSV con el módulo `csv`. Columnas y orden de `app/servicios/importador.COLUMNAS`, con el encabezado `Date,Account,Category,Subcategory,Note,Amount,Income/Expense,Description`.
   - Fecha `mm/dd/aaaa`; monto en dólares con punto y 2 decimales a partir de centavos enteros (`monto / 100`, con aritmética entera, sin flotantes).
   - `Income/Expense`: `Expenses`, `Income`, `Transfer-Out`, `Transfer-In`.
   - Categoría y subcategoría: si la categoría del movimiento tiene padre, `Category` es el padre y `Subcategory` es la hija.
   - Solo `eliminado = 0` y `usuario_id` del usuario; orden `fecha, COALESCE(grupo_transferencia, id), id`, para que cada Transfer-Out quede justo antes de su Transfer-In (así lo exige la importación).
   - Neutralizar con `'` los textos de cuenta, categoría, subcategoría, nota y descripción que empiecen con `=`, `+`, `-`, `@`, tabulación o retorno de carro (RN-111). El monto no se toca.
2. `app/routers/movimientos.py`: `GET /movimientos/exportar?desde=&hasta=`, definido **antes** de las rutas con `{movimiento_id}`. Valida fechas con `mov.validar_fecha` (400 si es inválida), rechaza `desde > hasta` con 400 y responde `text/csv` con `Content-Disposition: attachment`.
3. `tests/test_exportador.py` (nuevo, un solo archivo, citando AC21.1 a AC21.5 en comentarios): cabecera; solo del usuario y sin eliminados; rango; neutralización; viaje de ida y vuelta (exportar, importar en otra cuenta y comparar); fecha inválida; rango invertido; transferencias.
4. No hay modelos ni esquemas nuevos: no se toca la base de datos.

### Fuera de alcance
Botón en la PWA y exportación de otros formatos.
