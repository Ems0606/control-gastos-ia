<!-- rol: persona (revisión de la propuesta del Implementador) | fecha: 2026-12-14 | La revisión la hizo Claude Code en nombre de la persona responsable, por delegación suya. -->

## Decisión sobre `02_propuesta.md`: rechazada casi completa

El Implementador local (`qwen2.5-coder:3b`) propuso un módulo, una prueba y un router. Se probó contra el proyecto real y **no se aplicó tal cual**. Motivos, en orden de gravedad:

| # | Problema de la propuesta | Por qué se rechaza |
| --- | --- | --- |
| 1 | `from app.models import Movimiento` y objetos `movimiento.fecha.strftime(...)`, `movimiento.categoria`, `movimiento.subcategoria` | `app.models` no existe; el proyecto usa `sqlite3` con filas, la fecha es texto ISO y la categoría sale de un `JOIN`. No arranca. |
| 2 | Escribe `movimientos.csv` en el disco del servidor y devuelve la ruta | Dos usuarios pisarían el mismo archivo y el contenido de uno quedaría a la vista del otro. Debe devolverse en la respuesta, sin tocar el disco. |
| 3 | Neutraliza con `.replace("'", "")`, es decir, borra comillas | No protege nada: una celda `=1+1` sigue siendo fórmula (RN-111 pide anteponer `'`). Además altera el texto del usuario. |
| 4 | `a_centavos(movimiento.monto)` para escribir el monto | Convierte en la dirección contraria (de texto a centavos); el CSV saldría con centavos en vez de dólares. |
| 5 | La columna `Account` lleva `cuenta_id` | Debe llevar el nombre de la cuenta; si no, el archivo no se puede volver a importar (AC21.4). |
| 6 | `"Expenses" if gasto else "Income"` | Las transferencias salen como ingreso (RN-110 pide `Transfer-Out` y `Transfer-In`). |
| 7 | Categoría y subcategoría sin `JOIN` con el padre | No distingue categoría de subcategoría. |
| 8 | El router parsea `mm/dd/yyyy` con `strptime` sin capturar el error | Una fecha inválida da 500, no 400 (AC21.5). La API usa `AAAA-MM-DD` con `mov.validar_fecha`. Tampoco importa `re` ni `FileResponse`. |
| 9 | La prueba usa `pytest.db`, que no existe, e importa `app.models` | No corre. Y solo verifica el encabezado: no prueba nada de AC21.2 a AC21.5. |
| 10 | Reimprime el archivo `movimientos.py` completo | Ruido de cientos de líneas; se necesitaba solo la ruta nueva. |

### Lo que sí se aprovechó
- La idea de la consulta (`eliminado = 0`, filtro por `usuario_id`, rango `fecha >= ? / <= ?`, parámetros `?`).
- El orden `fecha, COALESCE(grupo_transferencia, id), id`, que era justo lo que pedía el plan aprobado.
- La lista de ocho columnas del encabezado.

### Conclusión
Un modelo de 3 mil millones de parámetros sirve para un borrador, no para código que se pueda fusionar. El código se escribió siguiendo el plan aprobado, se probó con pytest y pasó por la revisión. Esto se anota en el AI Development Log como evidencia del flujo: cada salida se guarda y solo entra lo que se verifica.
