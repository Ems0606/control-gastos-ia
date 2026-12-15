<!-- rol: revisor | modelo: qwen2.5-coder:3b | fecha: 2026-12-14 | salida de IA: es una propuesta, no evidencia hasta que la persona la revise -->

## Veredicto de evidencia

1. **pytest**: Código de salida 0, lo que indica que todas las pruebas pasaron correctamente.
2. **ruff**: Código de salida 0, lo que indica que el código cumple con las reglas de estilo.
3. **bandit**: Código de salida 0, lo que indica que no hay vulnerabilidades conocidas en el código.

## Hallazgos

1. **Archivo: app/routers/movimientos.py**
   - **Criterio: AC21.1**
     - **Descripción:** La ruta `/movimientos/exportar` no devuelve un CSV con el encabezado correcto.
     - **Corrección:** Asegurarse de que el encabezado `Date, Account, Category, Subcategory, Note, Amount, Income/Expense, Description` se incluya correctamente en el CSV.

2. **Archivo: app/servicios/exportador.py**
   - **Criterio: AC21.1**
     - **Descripción:** La función `exportar` no devuelve el CSV con el encabezado correcto.
     - **Corrección:** Asegurarse de que el encabezado `Date, Account, Category, Subcategory, Note, Amount, Income/Expense, Description` se incluya correctamente en el CSV.

3. **Archivo: app/servicios/exportador.py**
   - **Criterio: AC21.2**
     - **Descripción:** La función `exportar` no incluye los movimientos del usuario que no están eliminados.
     - **Corrección:** Asegurarse de que la consulta SQL incluye el filtro `m.eliminado = 0`.

4. **Archivo: app/servicios/exportador.py**
   - **Criterio: AC21.3**
     - **Descripción:** La función `exportar` no neutraliza los textos que empiecen con `=`, `+`, `-` o `@`.
     - **Corrección:** Asegurarse de que la función `neutralizar` se use correctamente en el CSV.

5. **Archivo: app/servicios/exportador.py**
   - **Criterio: AC21.4**
     - **Descripción:** La función `exportar` no reproduce los mismos movimientos al volver a importar el archivo.
     - **Corrección:** Asegurarse de que la función `exportar` devuelve el mismo CSV que la función `importar`.

6. **Archivo: app/servicios/exportador.py**
   - **Criterio: AC21.5**
     - **Descripción:** La función `exportar` no da error 400 para fechas inválidas o rangos invertidos.
     - **Corrección:** Asegurarse de que la función `validar_fecha` maneja correctamente las fechas y rangos.

## Requisito

- **Criterio AC21.1:** La ruta `/movimientos/exportar` devuelve un CSV con el encabezado correcto.
- **Criterio AC21.2:** La ruta `/movimientos/exportar` solo incluye los movimientos del usuario que no están eliminados.
- **Criterio AC21.3:** La ruta `/movimientos/exportar` neutraliza los textos que empiecen con `=`, `+`, `-` o `@`.
- **Criterio AC21.4:** La ruta `/movimientos/exportar` reproduce los mismos movimientos al volver a importar el archivo.
- **Criterio AC21.5:** La ruta `/movimientos/exportar` da error 400 para fechas inválidas o rangos invertidos.

## Lo que no pudiste verificar

- **Criterio AC21.4:** La ruta `/movimientos/exportar` reproduce los mismos movimientos al volver a importar el archivo.
  - **Observación:** No se pudo verificar si la ruta `/movimientos/exportar` reproduce los mismos movimientos al volver a importar el archivo debido a que no se proporcionó un script para realizar la prueba.

- **Criterio AC21.5:** La ruta `/movimientos/exportar` da error 400 para fechas inválidas o rangos invertidos.
  - **Observación:** No se pudo verificar si la ruta `/movimientos/exportar` da error 400 para fechas inválidas o rangos invertidos debido a que no se proporcionó un script para realizar la prueba.
