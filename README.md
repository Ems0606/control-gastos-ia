# Control de gastos con IA

Aplicación web de control de gastos personales con IA. Es mi proyecto final de Tópicos Especiales II (UTP, 1GS-241): la desarrollé dirigiendo agentes de IA (Claude Code y modelos locales con Ollama) en todo el ciclo de desarrollo. Yo defino el alcance, los requisitos y la regla de aprobación; los agentes escriben el código, las pruebas y los documentos, y cada commit suyo lleva su etiqueta.

**Pregunta guía:** ¿cómo usar IA para acelerar el ciclo completo de desarrollo de software sin sacrificar calidad?
**Respuesta del proyecto:** la IA propone, las pruebas verifican y yo fijo qué se acepta. La IA decide solo donde conviene (entender una frase, clasificar un caso dudoso, ordenar alertas) y siempre con su salida validada; los números, las alertas y las consultas a la base de datos los calcula el código.

| | |
| --- | --- |
| Pruebas | 423 automatizadas, cobertura 98 %, 75 de 75 criterios de aceptación con al menos una prueba que los cita ([trazabilidad](docs/trazabilidad.md)) |
| Historias | 21 de usuario y 7 del proceso, todas cerradas con su PR ([issues](https://github.com/Ems0606/control-gastos-ia/issues?q=is%3Aissue)) |
| Proceso | 21 Pull Requests con CI (del #23 al #49). Yo aprobé las especificaciones (#23) y el primer PR de código (#24); los demás los delegué en una regla (CI en verde y revisión sin hallazgos importantes) y Claude Code los fusionó con mi cuenta. Los 20 de código y documentación pasaron por una revisión de código de Claude Code (`/code-review`) antes del merge. La HU21 se desarrolló con el flujo multiagente local y deja sus trazas en `docs/trazas/HU21/` |
| IA en la app | Jev (decisiones tipadas con probabilidad) y Ollama local (filtros y redacción) |
| MCP | Dos servidores de solo lectura: el de requisitos (`herramientas/mcp_requisitos.py`, lo lee el orquestador multiagente) y el de consultas de la app (`app/servicios/consultas_mcp.py`), por el que pasa el asistente |

## Qué hace

- **Registro rápido:** formulario, una frase como `almuerzo 8.50` o importar un archivo (sin duplicados).
- **Cuentas y tarjetas:** efectivo, débito, ahorro y tarjeta de crédito; transferencias y pago de tarjeta que no cuentan como gasto.
- **Categorización con IA:** reglas primero, Jev para lo que no reconoce, confianza visible y corrección manual que se recuerda.
- **Compartidos y reembolsos:** un gasto compartido solo cuenta tu parte en el presupuesto; los reembolsos pendientes aparecen como «por cobrar».
- **Presupuestos y panel:** vista semanal y mensual, gasto por categoría, evolución, ingresos contra gastos y ritmo del mes.
- **Alertas:** gasto inusual y cobro duplicado, con su motivo; Jev solo las ordena por prioridad.
- **Asistente:** «¿cuánto gasté en transporte el mes pasado?» → filtro validado → consulta segura → respuesta con la cifra calculada.
- **Exportar a CSV** (`GET /movimientos/exportar`): mismo formato que la importación, con textos neutralizados contra fórmulas de hoja de cálculo.
- **Resumen con consejos** del mes.
- **App para el celular:** PWA instalable.

![Inicio](docs/capturas/app_inicio.jpg) ![Panel](docs/capturas/app_panel.jpg) ![Asistente](docs/capturas/app_asistente.jpg)

## Cómo ejecutarla

Requisitos: Python 3.12 o superior.

```
python -m venv .venv
.venv\Scripts\python -m pip install -r requirements.txt
.venv\Scripts\python -m uvicorn app.main:app --port 8000
```

Abre http://127.0.0.1:8000. Para ver datos de ejemplo (sintéticos), con el servidor en marcha:

```
.venv\Scripts\python scripts\datos_demo.py http://127.0.0.1:8000
```

Entra con `demo@ejemplo.com` y la contraseña `demo-clave-1`. La guía para usarla a diario y desde el celular está en [docs/uso-personal.md](docs/uso-personal.md).

### Variables de entorno (opcionales)

| Variable | Para qué |
| --- | --- |
| `JEV_API_KEY` | Activa Jev (categoría con probabilidad y prioridad de alertas). Sin ella la app sigue con reglas. |
| `GASTOS_DB` | Ruta de la base SQLite (por defecto `data/privado/gastos.db`, fuera de Git). |
| `OLLAMA_URL`, `OLLAMA_MODELO` | Modelo local para el asistente y el resumen (por defecto `qwen2.5:3b`). |
| `ASISTENTE_LLM=0` | Desactiva el modelo local; el asistente usa solo reglas. |
| `DOCS_API=1` | Activa Swagger (`/docs`), ReDoc (`/redoc`) y `/openapi.json`. Apagado por defecto. |

Las claves nunca se guardan en el repositorio. Todos los datos versionados son sintéticos.

## Precisión de la categorización

Medida con 63 gastos sintéticos (los escribió y etiquetó la IA) y Jev real (`jev-1.14.0`), el 14 de diciembre de 2026 ([informe completo](docs/precision-categorizacion.md)):

| | Solo reglas | Reglas + Jev |
| --- | --- | --- |
| Exactitud de la categoría final | 25,4 % | 98,4 % |
| Asignados solos sin pedir revisión | 20,6 % | 93,7 % |
| **Precisión de lo asignado solo** | **100 %** | **100 %** |
| Errores sin aviso | 0 | 0 |

Lo que la app no reconoce con seguridad queda en «Otros» pidiendo revisión, no se equivoca en silencio. Son gastos inventados, no reales: con gastos reales se espera un resultado menor. Para repetir la medición: `python scripts/precision_categorizacion.py` (con `JEV_API_KEY` mide también Jev).

## Pruebas

```
python -m pip install -r requirements-dev.txt
python -m ruff check .
python -m bandit -r app herramientas scripts -q
python -m pytest -q --cov=app
python scripts/trazabilidad.py
```

La suite de pytest combina dos tipos de prueba. Las **pruebas unitarias** ejercitan funciones y módulos sueltos, sin servidor ni red (por ejemplo `tests/test_multiagentes.py`, `tests/test_precision.py`, `tests/test_ia_categorizacion.py` y `tests/test_mcp.py`). Las **pruebas de integración** llaman a la API con un cliente HTTP de prueba y una base temporal (por ejemplo `tests/test_movimientos.py` y `tests/test_auth.py`). Todas son automáticas y corren juntas en el CI.

CI (GitHub Actions) corre ruff (estilo y errores sencillos), bandit (seguridad) y las pruebas en cada Pull Request; tras el merge a `main` genera el artefacto `paquete-control-gastos` (empaquetar no es desplegar).

## Estructura

```
app/            backend FastAPI (routers/ y servicios/)
web/            app web instalable (HTML, CSS y JavaScript sin dependencias)
tests/          pruebas automatizadas
docs/specs/     outcome, architecture, business-rules, api, data-model, acceptance-criteria, ai-log
docs/           AI Development Log, trazabilidad, uso personal, capturas y diagramas
herramientas/   servidor MCP de requisitos (solo lectura)
scripts/        datos de demostración, trazabilidad y verificación de requisitos por MCP
.github/        flujo de CI
```

## Documentación

- [Outcome](docs/specs/outcome.md) · [Arquitectura (la enviada al profesor, la v1.0 y la final, con su comparación)](docs/specs/architecture.md) · [Reglas de negocio](docs/specs/business-rules.md)
- [API](docs/specs/api.md) (la documentación interactiva Swagger está en `/docs` si arrancas el servidor con `DOCS_API=1`; por defecto está apagada) · [Modelo de datos](docs/specs/data-model.md) · [Historias y criterios](docs/specs/acceptance-criteria.md)
- [AI Development Log](docs/ai-development-log.md) · [Trazabilidad](docs/trazabilidad.md) · [Historial de cambios](CHANGELOG.md) · [Quién hizo cada commit](docs/commits-agentes.md) · [Diagrama final](docs/diagrams/arquitectura_final.svg)

## Flujo multiagente (como en el Laboratorio 16)

Cada rol es un agente con sus propias instrucciones, que viven en `.claude/skills/<rol>/SKILL.md` (los usa Claude Code como skills del proyecto y el orquestador local como instrucciones del agente). `herramientas/multiagentes.py` corre los roles con un modelo local (Ollama), lee el requisito por MCP y deja una traza por rol en `docs/trazas/<historia>/`:

```
python herramientas/multiagentes.py planificar HU21
python herramientas/multiagentes.py implementar HU21 --archivos app/routers/movimientos.py
python herramientas/multiagentes.py revisar HU21
python herramientas/multiagentes.py documentar HU21
```

Los agentes proponen y yo fijo las reglas: el orquestador solo escribe trazas, sus comandos de verificación son fijos y el Revisor recibe el resultado real de pytest, ruff y bandit. En la HU21 delegué en Claude Code la decisión sobre cada salida (aceptarla, corregirla o rechazarla); la cabecera de cada `docs/trazas/HU21/*_decision_persona.md` lo indica.

## Cómo se desarrolló (resumen)

Cuatro roles de agentes con traspasos por archivos: **Planificador** (specs e historias), **Implementador** (código y pruebas por historia, en una rama), **Revisor** (una pasada de revisión de código por PR con `/code-review`) y **Documentador** (README y documentos). Los cuatro roles los ejecutó Claude Code; en la HU21 también corrieron como agentes locales con Ollama. Yo aprobé las especificaciones antes de implementar las historias y el primer PR de código (#24), y delegué los siguientes en la regla de CI en verde y revisión sin hallazgos importantes. Cada commit de trabajo de un agente lleva el prefijo `[agente:rol]`; los commits sin etiqueta son mi aprobación de las especificaciones y los merges de cada PR, que Claude Code ejecuta con mi cuenta por esa delegación. El detalle de lo que la IA propuso, lo que se aceptó, lo que se corrigió y lo que el Revisor encontró está en el [AI Development Log](docs/ai-development-log.md).
