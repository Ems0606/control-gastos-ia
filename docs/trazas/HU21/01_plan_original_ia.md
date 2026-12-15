<!-- rol: planificador | modelo: qwen2.5-coder:3b | fecha: 2026-12-14 | salida de IA: es una propuesta, no evidencia hasta que la persona la revise -->

## Planificador

### Objetivo
Exportar los movimientos del usuario a un archivo CSV para facilitar su almacenamiento y manipulación.

### Pasos
1. **Crear el archivo `movimientos/exportar.py`**:
   - Importar las dependencias necesarias.
   - Definir la ruta `/movimientos/exportar` en el archivo `main.py`.
   - Implementar la lógica para exportar los movimientos del usuario a un archivo CSV.
   - Validar la fecha y rango de exportación.
   - Manejar errores 400 para fechas inválidas o rangos invertidos.

2. **Crear el archivo `models/movimiento.py`**:
   - Definir el modelo `Movimiento` con los campos necesarios.
   - Implementar la lógica para obtener los movimientos del usuario autenticado que no estén eliminados.

3. **Crear el archivo `schemas/movimiento.py`**:
   - Definir el esquema `MovimientoSchema` para la exportación.
   - Implementar la lógica para neutralizar las fórmulas en el CSV.

4. **Crear el archivo `utils/csv_utils.py`**:
   - Implementar la lógica para generar el archivo CSV.
   - Validar el formato del CSV.

5. **Crear el archivo `tests/test_movimientos_exportar.py`**:
   - Escribir pruebas para verificar la exportación de movimientos.
   - Prueba 1: Exportar movimientos del usuario autenticado.
   - Prueba 2: Exportar movimientos con rango de fechas.
   - Prueba 3: Exportar movimientos con filtros de eliminación.
   - Prueba 4: Exportar movimientos con fórmulas neutralizadas.
   - Prueba 5: Exportar movimientos con fechas inválidas.
   - Prueba 6: Exportar movimientos con rangos invertidos.

### Criterios de aceptación verificables
1. **AC21.1**: `GET /movimientos/exportar` devuelve un CSV con el encabezado `Date, Account, Category, Subcategory, Note, Amount, Income/Expense, Description`.
2. **AC21.2**: Solo incluye los movimientos del usuario que no están eliminados, dentro del rango `desde` y `hasta` si se indica.
3. **AC21.3**: Un texto que empieza con `=`, `+`, `-` o `@` se neutraliza para que una hoja de cálculo no lo ejecute como fórmula.
4. **AC21.4**: Exportar y volver a importar el archivo en otra cuenta del mismo usuario no pierde ni cambia movimientos.
5. **AC21.5**: Una fecha inválida o un rango invertido da error 400.

### Pruebas a escribir
1. **test_exportar_movimientos.py**: Verificar la exportación de movimientos del usuario autenticado.
2. **test_exportar_movimientos_rango.py**: Verificar la exportación de movimientos con rango de fechas.
3. **test_exportar_movimientos_filtro.py**: Verificar la exportación de movimientos con filtros de eliminación.
4. **test_exportar_movimientos_neutralizacion.py**: Verificar la neutralización de fórmulas en el CSV.
5. **test_exportar_movimientos_fecha_invalida.py**: Verificar el error 400 para fechas inválidas.
6. **test_exportar_movimientos_rango_invertido.py**: Verificar el error 400 para rangos invertidos.

### Riesgos y preguntas para la persona
- ¿Cómo se manejarán los movimientos eliminados?
- ¿Cómo se manejarán los movimientos con fórmulas en el CSV?
- ¿Cómo se manejarán los movimientos con fechas inválidas o rangos invertidos?
- ¿Cómo se manejarán los movimientos con filtros de eliminación?
- ¿Cómo se manejarán los movimientos con transferencias?
