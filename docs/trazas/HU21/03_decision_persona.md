<!-- rol: persona (revisión de la salida del Revisor) | fecha: 2026-12-14 | La revisión la hizo Claude Code en nombre de la persona responsable, por delegación suya. -->

## Decisión sobre `03_revision.md`: los 6 hallazgos se rechazan (falsos positivos)

El Revisor local (`qwen2.5-coder:3b`, ~5 min, tras un primer intento que agotó los 15 min de espera) recibió el diff, el requisito y el resultado real de pytest, ruff y bandit. Su veredicto de evidencia es correcto (los tres con código 0), pero los seis hallazgos afirman que un criterio **no** se cumple y cada uno se desmiente con una prueba que pasa:

| Hallazgo del agente | Comprobación | Decisión |
| --- | --- | --- |
| AC21.1 (router y servicio): el encabezado no sale correcto | `test_el_csv_tiene_el_encabezado_de_la_importacion_y_las_filas_en_su_formato` compara el encabezado y las filas | Rechazado |
| AC21.2: no filtra eliminados | `test_solo_incluye_movimientos_del_usuario_y_no_eliminados`; además la consulta tiene `m.eliminado = 0` (el agente pide justo lo que el código ya hace) | Rechazado |
| AC21.3: no neutraliza | `test_los_textos_que_parecen_formula_se_neutralizan` y `test_la_neutralizacion_cubre_tabulacion_y_retorno…` | Rechazado |
| AC21.4: no reproduce al reimportar | `test_exportar_e_importar_en_otro_usuario_reproduce_los_movimientos` exporta, importa en otro usuario y compara | Rechazado |
| AC21.5: no da 400 | `test_fechas_invalidas_o_rango_invertido_dan_400` (4 casos) | Rechazado |
| «Lo que no pudiste verificar»: dice que no hay script de prueba | Existe `tests/test_exportador.py`; el prompt solo traía el resultado agregado de pytest, no los nombres de las pruebas | Rechazado, pero es un dato útil (ver abajo) |

Su «corrección» sugerida para AC21.4 («que `exportar` devuelva el mismo CSV que `importar`») no tiene sentido: `importar` no devuelve CSV.

### Lo que sí se aprovecha
Nada del contenido del hallazgo. Lo útil es una mejora del proceso: el Revisor no ve el cuerpo de las pruebas porque el diff recortado a 6000 caracteres corta `tests/test_exportador.py`. Se anota en el AI Development Log como límite del modelo local con diffs grandes.

### Conclusión
Con un modelo de 3B, el Revisor local sirve como ejercicio del flujo, no como puerta de calidad. La revisión que decide el merge sigue siendo `/code-review` sobre el PR más el CI en verde.
