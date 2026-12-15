<!-- rol: documentador | modelo: qwen2.5-coder:3b | fecha: 2026-12-14 | salida de IA: es una propuesta, no evidencia hasta que la persona la revise -->

### Documentación del README

```markdown
# Control de Gastos con IA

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

## Instalación y Uso

### Requisitos
- Python 3.8 o superior
- PostgreSQL
- FastAPI
- Pydantic
- SQLAlchemy

### Instalación
1. Clona el repositorio:
   ```bash
   git clone https://github.com/yourusername/yourproject.git
   cd yourproject
   ```
2. Crea un entorno virtual:
   ```bash
   python -m venv venv
   source venv/bin/activate  # En Windows use `venv\Scripts\activate`
   ```
3. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

### Configuración
1. Crea un archivo `.env` con las siguientes variables:
   ```
   DATABASE_URL=postgresql://user:password@localhost:5432/yourdatabase
   SECRET_KEY=yoursecretkey
   ```
2. Ejecuta las migraciones:
   ```bash
   alembic upgrade head
   ```

### Uso
1. Inicia el servidor:
   ```bash
   uvicorn app.main:app --reload
   ```
2. Accede a la API en `http://localhost:8000/docs` para ver los endpoints disponibles.

## Documentación de la API

### Endpoints

#### `/movimientos/exportar`
- **Método:** `GET`
- **Descripción:** Descarga los movimientos del usuario como CSV (mismo formato que la importación).
- **Parámetros:**
  - `desde`: Fecha inicial (formato `YYYY-MM-DD`).
  - `hasta`: Fecha final (formato `YYYY-MM-DD`).
- **Respuesta:** CSV con el encabezado `Date,Account,Category,Subcategory,Note,Amount,Income/Expense,Description`.

## Criterios de Aceptación

### AC21.1
- **Descripción:** La ruta `/movimientos/exportar` devuelve un CSV con el encabezado `Date,Account,Category,Subcategory,Note,Amount,Income/Expense,Description`.
- **Criterio:** El CSV debe tener el formato especificado en el encabezado.

### AC21.2
- **Descripción:** La fecha en el CSV está en el formato `mm/dd/aaaa`.
- **Criterio:** La fecha debe ser formateada correctamente en el CSV.

### AC21.3
- **Descripción:** El monto en el CSV es un número en dólares con punto y 2 decimales.
- **Criterio:** El monto debe ser formateado correctamente en el CSV.

### AC21.4
- **Descripción:** La categoría y subcategoría en el CSV son las categorías y subcategorías de los movimientos.
- **Criterio:** La categoría y subcategoría deben ser correctas en el CSV.

### AC21.5
- **Descripción:** El CSV no contiene movimientos eliminados.
- **Criterio:** El CSV debe excluir movimientos eliminados.

## Pruebas

### Pruebas automatizadas

- `tests/test_exportador.py`: Prueba la función `exportar` con varios casos de prueba, incluyendo neutralización, rango, eliminados, fecha inválida, rango invertido y transferencias.

## Contacto

Si tienes alguna pregunta o necesitas ayuda, contáctanos en [tu correo electrónico].

---

### Documentación de `docs/specs/acceptance-criteria.md`

```markdown
# Criterios de Aceptación

## HU21 — exportar movimientos a CSV

### AC21.1
- **Descripción:** La ruta `/movimientos/exportar` devuelve un CSV con el encabezado `Date,Account,Category,Subcategory,Note,Amount,Income/Expense,Description`.
- **Criterio:** El CSV debe tener el formato especificado en el encabezado.

### AC21.2
- **Descripción:** La fecha en el CSV está en el formato `mm/dd/aaaa`.
- **Criterio:** La fecha debe ser formateada correctamente en el CSV.

### AC21.3
- **Descripción:** El monto en el CSV es un número en dólares con punto y 2 decimales.
- **Criterio:** El monto debe ser formateado correctamente en el CSV.

### AC21.4
- **Descripción:** La categoría y subcategoría en el CSV son las categorías y subcategorías de los movimientos.
- **Criterio:** La categoría y subcategoría deben ser correctas en el CSV.

### AC21.5
- **Descripción:** El CSV no contiene movimientos eliminados.
- **Criterio:** El CSV debe excluir movimientos eliminados.

## Pruebas

### Pruebas automatizadas

- `tests/test_exportador.py`: Prueba la función `exportar` con varios casos de prueba, incluyendo neutralización, rango, eliminados, fecha inválida, rango invertido y transferencias.
```
