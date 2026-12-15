# Uso personal: cada día y desde el celular

Esta guía es para usar la aplicación con tus datos reales. Los datos reales **no van al repositorio**: la base de datos vive en `data/privado/gastos.db`, que Git ignora.

## 1. Arrancarla en tu computadora

Solo en tu computadora (lo más seguro):

```
.venv\Scripts\python -m uvicorn app.main:app --host 127.0.0.1 --port 8000
```

Si además quieres abrirla desde el celular:

```
.venv\Scripts\python -m uvicorn app.main:app --host 0.0.0.0 --port 8000
```

> **Advertencia:** con `0.0.0.0` cualquiera que esté en tu misma red Wi‑Fi puede llegar a la aplicación. Como va por HTTP sin cifrar, otra persona de esa red podría capturar tu sesión, y el registro está abierto, así que podría crear su propia cuenta en tu instancia. Úsalo solo en una red privada de tu casa, ciérralo cuando termines y no lo uses en redes públicas.

- En la computadora: http://127.0.0.1:8000
- En el celular, **con el celular en la misma red Wi‑Fi**: `http://IP-DE-TU-PC:8000` (la IP sale de `ipconfig`, línea «Dirección IPv4»).

La computadora debe estar encendida y el servidor en marcha para que el celular funcione. Por la red local la app funciona, pero el navegador solo permite **instalarla como app completa y usarla sin conexión** con HTTPS. Para usarla fuera de casa hay que hospedarla (ver el punto 5).

## 2. Primer uso

1. Crea tu usuario en la pantalla de acceso.
2. En **Cuentas**, crea tus cuentas: efectivo, débito, ahorro y cada tarjeta de crédito. En una tarjeta, el «saldo inicial» es la **deuda** que ya tenías.
3. Registra de dos maneras: escribiendo en **Inicio** una frase como `almuerzo 8.50` o con **+ Nuevo** en Movimientos.

## 3. Mantenerla al día

- **Pagar una tarjeta:** Cuentas → «Transferir o pagar tarjeta». No cuenta como gasto, así que no mueve tu presupuesto.
- **Gasto compartido:** al crear o editar un gasto, pon «Mi parte (%)». El presupuesto cuenta solo tu parte. Si te lo van a reembolsar, marca «¿Me lo reembolsan? Sí» y aparecerá en **Más → Por cobrar**; cuando te paguen, usa «Cobrado».
- **Categorías:** si la app se equivoca, edita el movimiento y cambia la categoría; la próxima vez la recordará para ese comercio.
- **Presupuestos:** Más → Presupuestos → «+ Fijar» (la categoría debe existir).

## 4. Traer movimientos desde un archivo exportado

Si tienes un proceso que te entrega cada día un archivo de movimientos para otra app (por ejemplo, una tarea programada que lee los avisos de tus correos), la app lee el formato `.tsv` de Money Manager:

`Date, Account, Category, Subcategory, Note, Amount, Income/Expense, Description`

1. Abre el archivo que te entrega ese proceso.
2. En la app: **Más → Importar archivo** y elige el `.tsv`.
3. La importación no duplica lo que ya cargaste; crea las cuentas y categorías que falten y enlaza las transferencias `Transfer-Out` / `Transfer-In`.

Para sacar tus datos, `GET /movimientos/exportar` (con `desde` y `hasta` opcionales, en `AAAA-MM-DD`) descarga un CSV con el mismo formato. Sirve de respaldo y para llevar los datos a otro usuario o a una hoja de cálculo. No lo reimportes en el mismo usuario: lo que escribiste a mano no tiene huella de importación y se duplicaría (RN-113).

Qué cambia y qué no con ese proceso:

| Quieres | ¿Se puede hoy? |
| --- | --- |
| Que la app lea el archivo | Sí, importándolo a mano (arriba). No hay que cambiar el proceso. |
| Que el proceso envíe los datos solo a la app | No todavía. Si corre en la nube, necesitaría llegar a tu app; eso exige hospedarla con HTTPS y un token propio. Queda como mejora. |

Antes de importar tus datos reales por primera vez, crea tus cuentas con **los mismos nombres** que usa el archivo y marca las tarjetas como «Tarjeta de crédito»; si no, la app las crea con un tipo estimado por el nombre.

## 5. Jev, el modelo local y los respaldos

- **Jev:** crea una clave en https://console.typesafe.ai/keys y arranca el servidor con la variable `JEV_API_KEY` definida. Sin clave, la app categoriza con reglas y te pide revisar lo que no reconoce. Está probado con Jev real (ver `docs/precision-categorizacion.md`). Las claves se crean con vencimiento: renuévala si ves que casi todo vuelve a pedir revisión.

  Para usarla **solo en esa ventana de PowerShell** (no queda guardada):

  ```
  $env:JEV_API_KEY = "tu_clave"
  .venv\Scripts\python -m uvicorn app.main:app --port 8000
  ```

  No pegues una clave en un chat, un commit ni un documento. Si ya la guardaste de forma permanente, bórrala con `[Environment]::SetEnvironmentVariable('JEV_API_KEY', $null, 'User')` y revócala en la consola de TypeSafe cuando termines.
- **Asistente y resumen con IA local:** instala Ollama y el modelo `qwen2.5:3b`. Si no está, el asistente entiende las preguntas más comunes con reglas.
- **Respaldo:** copia el archivo `data/privado/gastos.db` de vez en cuando.
- **Hospedaje (después de la entrega):** con datos reales conviene HTTPS, una contraseña fuerte, un volumen persistente para la base y que el token de sesión caduque (hoy no caduca).

## 6. Límites conocidos

- Sin HTTPS no se instala como app completa.
- Las sesiones no caducan y no hay cierre de sesión en el servidor.
- Un solo usuario por base es lo recomendado; no hay roles.
- La proyección del ritmo del mes es lineal.
