# Spec: Reglas de negocio

Versión 1.0. Cada regla tiene un identificador que usan los criterios de aceptación y las pruebas.

## Dinero y fechas

- **RN-01** Los montos se guardan como enteros en centavos (nunca como decimales binarios). Se aceptan hasta 2 decimales; más de 2 se rechaza.
- **RN-02** El monto de un movimiento es siempre positivo; el tipo (gasto, ingreso, transferencia) define el signo.
- **RN-03** La fecha se guarda como `AAAA-MM-DD`. La semana empieza en lunes.
- **RN-04** La moneda es una preferencia del usuario (por defecto USD); no hay conversión entre monedas.

## Usuarios y acceso

- **RN-10** El correo es único (sin distinguir mayúsculas). La contraseña tiene al menos 8 caracteres y se guarda con hash y sal (nunca en claro).
- **RN-11** Cada usuario solo ve y modifica sus propios datos.
- **RN-12** Las rutas, salvo registro e inicio de sesión, exigen una sesión válida.

## Cuentas

- **RN-20** Tipos de cuenta: `efectivo`, `debito`, `ahorro`, `credito`.
- **RN-21** Saldo de una cuenta no de crédito = saldo inicial + ingresos + transferencias recibidas − gastos − transferencias enviadas.
- **RN-22** En una cuenta de crédito, el saldo es la **deuda**: gastos − transferencias recibidas (pagos) + saldo inicial de deuda.
- **RN-23** Pagar una tarjeta es una transferencia desde otra cuenta hacia la tarjeta; no es un gasto y no cuenta en el presupuesto.
- **RN-24** Una transferencia son dos movimientos ligados (salida y entrada) con el mismo monto y fecha. Se crean y se eliminan juntos. No se puede transferir de una cuenta a sí misma.

## Movimientos

- **RN-30** Tipos: `gasto`, `ingreso`, `transferencia_salida`, `transferencia_entrada`.
- **RN-31** El título o descripción es obligatorio (se recorta con strip) en gastos e ingresos.
- **RN-32** Frase rápida: "<descripción> <monto>" (el monto es el último número de la frase, con punto o coma decimal). Si no hay monto, se rechaza y se pide al usuario. Una frase siempre crea un gasto, salvo que empiece con "ingreso" o "cobré".
- **RN-33** Eliminar un movimiento lo marca como eliminado y deja de contar en saldos, presupuestos y panel.

## Importación

- **RN-40** Formato esperado: archivo de texto con encabezado `Date, Account, Category, Subcategory, Note, Amount, Income/Expense, Description`, separado por tabulación o coma. Las fechas pueden venir `mm/dd/yyyy` o `AAAA-MM-DD`.
- **RN-41** `Income/Expense` admite `Expenses`, `Income`, `Transfer-Out` y `Transfer-In`. Los pares de transferencia se enlazan por cuenta, monto y fecha consecutivos.
- **RN-42** Antídoto a duplicados: cada fila genera una huella (usuario, fecha, cuenta, monto, nota, tipo). Si la huella ya existe, la fila se omite y se cuenta como duplicada. Dos filas idénticas dentro del mismo archivo son movimientos distintos solo si el archivo trae un número de ocurrencia distinto (se numeran en orden de aparición).
- **RN-43** Las filas inválidas (fecha, monto o tipo no reconocidos) se reportan con su número de línea y no detienen la carga.
- **RN-44** Las cuentas y categorías que no existan se crean en la importación.
- **RN-45** El texto de las columnas es **dato**: nunca se pasa al modelo de lenguaje como instrucción (ver RN-80).

## Categorización

- **RN-50** Orden: 1) corrección previa del usuario para ese comercio, 2) reglas por palabra clave del usuario, 3) reglas generales, 4) IA (solo si ninguna regla coincide).
- **RN-51** La IA devuelve una categoría del catálogo y una confianza entre 0 y 1. Cualquier otra cosa (JSON inválido, categoría fuera del catálogo, confianza fuera de rango) se descarta.
- **RN-52** Si la confianza es menor a 0.70, o la salida de la IA se descartó, el movimiento queda en la categoría `Otros` con `requiere_revision = verdadero`.
- **RN-53** Cuando la persona corrige una categoría, se guarda la corrección y se usa como regla para ese comercio la próxima vez.
- **RN-54** Si la IA no está disponible, la categorización continúa con reglas y deja `requiere_revision` (nunca falla el registro).

## Gastos compartidos y reembolsos

- **RN-60** Un gasto tiene `mi_parte_pct` (0 a 100, por defecto 100). Gasto propio = monto × mi_parte_pct / 100 (redondeo al centavo; la diferencia va a la parte de los demás).
- **RN-61** El presupuesto, el panel de "mis gastos" y los consejos usan solo el **gasto propio**.
- **RN-62** La parte de los demás de un gasto marcado `reembolsable` es dinero **por cobrar**. Por cobrar = parte de los demás − suma de reembolsos recibidos.
- **RN-63** Un reembolso recibido se registra contra un gasto: monto > 0 y no mayor que lo que falta por cobrar. Entra a la cuenta elegida como saldo, pero **no cuenta como ingreso** del mes (no infla ingresos).
- **RN-64** El estado del reembolso se deriva: `ninguno` (no reembolsable), `pendiente` (por cobrar > 0 y nada recibido), `parcial`, `recuperado` (por cobrar = 0).

## Presupuestos

- **RN-70** Un presupuesto es un límite mensual por categoría (monto > 0). Una categoría tiene a lo sumo un presupuesto por mes.
- **RN-71** Progreso = gasto propio del mes en la categoría / límite. Aviso "cerca del límite" desde el 80 %; aviso "superado" desde el 100 %.
- **RN-72** Las transferencias y los pagos de tarjeta no cuentan en el presupuesto (RN-23).

## Seguridad frente a la IA

- **RN-80** El texto de movimientos (nota, descripción, comercio, archivo importado) es dato no confiable. Se entrega al modelo solo dentro de un campo de datos y con la instrucción fija de ignorar órdenes que aparezcan en él.
- **RN-81** El modelo nunca ejecuta consultas ni escribe SQL. Toda salida del modelo se valida contra un esquema antes de usarse.
- **RN-82** Las claves (API de Jev u otras) se leen de variables de entorno y nunca se guardan en el repositorio.
- **RN-83** Los datos del repositorio, de las pruebas y de la demostración son sintéticos.

## Exportación

- **RN-110** La exportación usa el mismo formato que la importación (RN-40): columnas `Date, Account, Category, Subcategory, Note, Amount, Income/Expense, Description`, separadas por coma, fechas `mm/dd/aaaa`, montos con punto y 2 decimales, y `Income/Expense` con `Expenses`, `Income`, `Transfer-Out` o `Transfer-In`. Las transferencias salen como su par (salida y entrada).
- **RN-111** Todo texto exportado que empiece con `=`, `+`, `-` o `@` (o con tabulación o retorno de carro) se precede de una comilla simple `'`, para que una hoja de cálculo no lo ejecute como fórmula. El monto no se modifica. La importación quita esa comilla inicial, de modo que exportar e importar devuelve el texto original.
- **RN-112** La exportación solo incluye movimientos del usuario autenticado que no estén eliminados, ordenados por fecha y luego por identificador.
- **RN-113** Límite conocido: los movimientos escritos a mano no tienen huella de importación, por lo que reimportar el archivo exportado en el **mismo** usuario los duplicaría. El archivo se arma completo en memoria, sin tope de filas (una persona tiene miles de movimientos, no millones). La exportación sirve para respaldo y para llevar los datos a otro usuario u hoja de cálculo; la deduplicación aplica a lo que ya vino de una importación.

## Alertas (decide el código)

- **RN-90** `inusual`: un gasto cuyo gasto propio supera la media de su categoría + 3 desviaciones estándar, con al menos 5 gastos previos en la categoría.
- **RN-91** `duplicado`: otro gasto con la misma cuenta, monto y descripción normalizada dentro de 10 minutos o, para fechas sin hora, el mismo día.
- **RN-92** Cada alerta guarda su motivo en texto y los datos usados. La IA solo puede redactar la explicación a partir de esos datos.
- **RN-93** (Opcional, Jev) Una probabilidad de "revisar" calibrada ordena las alertas; no crea ni borra alertas.

## Asistente y resumen

- **RN-100** El asistente traduce la pregunta a un filtro estructurado `{operacion, categoria?, desde?, hasta?, cuenta?}` con operaciones permitidas `suma`, `conteo`, `lista`, `promedio`. Un filtro inválido o una pregunta fuera de alcance se rechaza con un mensaje claro.
- **RN-101** La respuesta numérica sale de una consulta parametrizada del backend, no del modelo.
- **RN-103** La consulta del asistente se ejecuta a través de una herramienta MCP de **solo lectura** (`consultar_gastos`) creada para el usuario autenticado: no puede ver datos de otro usuario, valida el filtro por su cuenta y no tiene operaciones de escritura. Cuando el modelo local interviene, elige esa herramienta por tool calling y su definición sale del propio servidor MCP.
- **RN-102** El resumen periódico usa solo cifras calculadas por el sistema; el modelo no inventa montos.
