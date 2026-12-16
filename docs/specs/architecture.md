# Spec: Arquitectura de alto nivel

Este documento tiene tres partes:

1. **Arquitectura original: el diagrama enviado al profesor** (la imagen de abajo). Es la referencia contra la que se compara la versión final.
2. **Especificación v1.0**: el diagrama que se dibujó al escribir las especificaciones (después de la original, con las decisiones del proyecto).
3. **Arquitectura final**, al terminar el desarrollo, con la comparación frente a la original.

## 1. Arquitectura original (enviada al profesor)

![Arquitectura enviada al profesor](../diagrams/arquitectura_enviada_al_profesor.png)

Resumen del diagrama enviado:

- **Frontend web** (HTML/JS o React, Chart.js): registro de gastos, panel de gráficos, presupuestos y alertas, chat asistente e importar archivo.
- **Backend API** (Python, FastAPI, SQLAlchemy): autenticación, gastos, importación, presupuestos, reportes y métricas.
- **Servicio de IA** (salida JSON, tool calling): categorización, detección de anomalías, asistente de consulta, resumen y consejos; llama a un LLM externo con la clave en `.env`.
- **Base de datos**: SQLite o PostgreSQL.
- **Proceso con agentes** con aprobación humana en cada etapa: requisitos (GitHub Issues), diseño (draw.io o Mermaid, diseño de la API), código (agente de IA y Git, una rama por historia), pruebas (pytest y gastos etiquetados), revisión (ruff, bandit y pull request) y documentación (Markdown y Swagger); GitHub Actions corre pruebas y revisiones en cada cambio.

## 2. Especificación v1.0 (dibujada al escribir las specs)

```mermaid
flowchart LR
    subgraph Cliente
      W[App web PWA<br/>HTML / JS]
    end
    subgraph Backend[Backend FastAPI]
      A[Autenticación y sesiones]
      M[Movimientos, cuentas<br/>transferencias, reembolsos]
      I[Importador seguro]
      C[Categorizador híbrido]
      P[Presupuestos y panel]
      AN[Detector de anomalías]
      AS[Asistente y resumen]
    end
    DB[(SQLite)]
    subgraph IA[Servicios de IA]
      J[Jev - TypeSafe AI<br/>decisiones tipadas]
      O[Ollama local<br/>texto y respuestas]
    end
    W -->|HTTPS/JSON| A
    W --> M
    W --> I
    W --> P
    W --> AS
    M --> DB
    I --> C
    M --> C
    C -->|reglas primero| DB
    C -. casos dudosos .-> J
    AN --> DB
    AN -. prioridad .-> J
    AS -. filtro JSON, redacción .-> O
    AS --> DB
    subgraph Proceso[Proceso de desarrollo con agentes]
      PL[Planificador] --> IM[Implementador] --> RV[Revisor] --> DC[Documentador]
      MCP[(MCP: requisitos<br/>solo lectura)] --> PL
      H{{Aprobación humana}}
    end
    RV --> H
    H --> GH[GitHub: PR + Actions]
```

## Qué hace cada capa (v1.0)

| Capa | Contenido |
| --- | --- |
| App web (PWA) | Registro rápido, movimientos, cuentas, presupuesto, panel semanal y mensual, alertas, chat asistente, importación. Instalable en el celular. |
| Backend API | Autenticación, cuentas, movimientos, transferencias, reembolsos, importación, presupuestos, panel, alertas, asistente y resumen. |
| Categorizador | Reglas → corrección previa → Jev (`choice` con probabilidades) → revisión humana. |
| Detector de anomalías | Reglas estadísticas y de duplicados; Jev (`noul`) solo ordena por prioridad. |
| Asistente | Ollama convierte la pregunta en un filtro JSON validado; el backend consulta; el modelo redacta con las cifras ya calculadas. |
| Base de datos | SQLite con los datos del modelo de datos. |
| Proceso con agentes | Cuatro roles con traspasos por archivos; herramienta MCP de solo lectura que entrega el requisito; aprobación humana antes del merge. |

## Decisiones de diseño (v1.0)

1. **Reglas primero, IA después:** menos llamadas, más predecible, más barato.
2. **Jev para decisiones tipadas** (categoría con probabilidad, prioridad de alerta); **LLM local para texto libre** (filtros del asistente y redacción). Cada modelo hace lo que mejor hace, como en el Lab 15.
3. **La IA nunca escribe en la base de datos ni genera SQL.** Su salida es un dato validado.
4. **Texto importado = dato.** Defensa ante inyección de instrucciones (Lab 11).
5. **SQLite y archivo local:** sin servidor externo; la demo y el uso personal corren en la misma máquina.
6. **PWA:** una sola base de código web que funciona en el celular.

## Integraciones (v1.0)

| Integración | Para qué | Claves |
| --- | --- | --- |
| Jev (TypeSafe AI) | Categoría con probabilidad, prioridad de alertas | `JEV_API_KEY` (variable de entorno) |
| Ollama (`qwen2.5`) | Filtro del asistente y redacción de resúmenes | Ninguna (local) |
| GitHub Actions | Pruebas en cada PR, artefacto tras el merge | `GITHUB_TOKEN` solo lectura |
| MCP (herramienta de requisitos) | Entrega el requisito autorizado al Planificador | Ninguna |


---

# 3. Arquitectura final (al terminar el desarrollo)

```mermaid
flowchart LR
    subgraph Cliente[Celular o navegador]
      W[App web PWA<br/>HTML + JS sin dependencias<br/>servicio sin conexión solo de la carcasa]
    end
    subgraph Backend[Backend FastAPI - cabeceras de seguridad y CSP]
      A[Auth: hash con sal<br/>y sesiones]
      C1[Cuentas, movimientos<br/>transferencias, compartidos<br/>reembolsos]
      I[Importador seguro<br/>huella contra duplicados<br/>tope de llamadas a la IA]
      EX[Exportador CSV<br/>mismo formato, neutraliza fórmulas]
      CAT[Categorizador<br/>reglas del usuario, generales, IA]
      PN[Presupuestos y panel<br/>semana y mes - gasto propio]
      AL[Alertas por reglas<br/>inusual y duplicado]
      AS[Asistente: reglas primero<br/>filtro validado]
      MQ[Herramienta MCP consultar_gastos<br/>solo lectura, ligada al usuario]
      RS[Resumen y consejos<br/>cifras calculadas]
    end
    DB[(SQLite<br/>una conexión por petición)]
    subgraph IA[Servicios de IA - salida siempre validada, fallo = seguir con reglas]
      J[Jev<br/>choice: categoría con probabilidad<br/>noul: prioridad de alertas]
      O[Ollama local<br/>tool calling del asistente si las reglas no alcanzan<br/>reescritura del resumen]
    end
    W -->|JSON + token| A
    W --> C1
    W --> I
    W --> EX
    W --> PN
    W --> AS
    W --> RS
    C1 --> CAT
    I --> CAT
    CAT -. solo si nada coincide .-> J
    C1 --> DB
    I --> DB
    EX --> DB
    PN --> DB
    AL --> DB
    AS --> MQ
    MQ --> DB
    RS --> DB
    C1 --> AL
    I --> AL
    AL -. después del commit .-> J
    AS -. si las reglas no entienden: tool calling .-> O
    RS -. opcional, se descarta si cambia una cifra .-> O
    subgraph Proceso[Proceso de desarrollo con agentes]
      SK[Skills por rol y CLAUDE.md]
      PL[Planificador] --> IM[Implementador] --> RV[Revisor] --> DC[Documentador]
      MCP[(Servidor MCP<br/>requisitos solo lectura)] --> PL
      OR[Orquestador local<br/>Ollama + MCP, trazas por rol]
      SK --> PL
      OR -.-> PL
      H{{Aprobación humana}}
    end
    RV --> H
    H --> GH[GitHub: ramas, issues, PR<br/>Actions: ruff + bandit + pytest, artefacto]
```

Imagen del mismo diagrama, lista para las láminas: [`docs/diagrams/arquitectura_final.svg`](../diagrams/arquitectura_final.svg).

## Comparación: diagrama enviado al profesor frente a lo construido

| Elemento del diagrama enviado | Lo construido | Estado |
| --- | --- | --- |
| Frontend: HTML/JS o React, Chart.js | HTML y JavaScript sin dependencias; los gráficos son SVG propios (sin Chart.js) | Cambió: menos dependencias y la carcasa funciona sin conexión |
| Pantallas: registro, panel, presupuestos y alertas, chat asistente, importar archivo | Las cinco existen, más cuentas, por cobrar, resumen y ajustes | Cumplido y ampliado |
| Archivo de gastos CSV/TSV que se sube | La importación acepta TSV y CSV | Cumplido |
| Backend: Python, FastAPI, SQLAlchemy | FastAPI sí; **SQLAlchemy no**: se usa `sqlite3` con consultas parametrizadas | Cambió |
| Módulos: autenticación, gastos, importación, presupuestos, reportes y métricas | Todos; «reportes y métricas» son el panel, la evolución y el resumen (no hay un endpoint de métricas propio) | Cumplido |
| Servicio de IA con salida JSON y tool calling | Salida siempre validada. **Tool calling** en el asistente: el modelo local (Ollama) elige la herramienta MCP `consultar_gastos` y sus argumentos; Jev responde preguntas tipadas (`choice`, `noul`) | Cumplido |
| Categorización de gastos | Reglas primero y Jev para lo que no reconoce | Cumplido |
| Detección de anomalías | Reglas estadísticas y de duplicados; Jev solo ordena las alertas por prioridad | Cambió: la detección no es por IA |
| Asistente de consulta | Reglas primero y modelo local con tool calling si no alcanzan; el filtro se valida y la consulta la ejecuta una herramienta MCP de solo lectura | Cumplido |
| Resumen y consejos | Cifras y consejos por reglas; el modelo local puede reescribir | Cumplido |
| LLM externo con la clave en `.env` | Jev (externo) con la clave en la variable de entorno `JEV_API_KEY`, más Ollama local. `.env` está en `.gitignore`, pero la app no lo carga sola | Cambió y se amplió |
| Base de datos SQLite o PostgreSQL | SQLite | Cumplido (PostgreSQL no) |
| Requisitos: GitHub Issues e historias de usuario | 28 issues, todos cerrados (21 historias de usuario y 7 del proceso) | Cumplido |
| Diseño: draw.io o Mermaid, diseño de la API | Mermaid y `docs/specs/api.md` | Cumplido |
| Código: agente de IA y Git, una rama por historia | Una rama por **bloque** de historias (21 ramas y 21 Pull Requests, del #23 al #49, para 21 historias de usuario y 7 del proceso) | Parcial |
| Pruebas: pytest y gastos etiquetados | pytest (423 pruebas) y 63 gastos sintéticos escritos y etiquetados por la IA. Precisión medida con Jev real: **100 % de lo asignado solo** y 98,4 % de exactitud final (`docs/precision-categorizacion.md`) | Cumplido |
| Revisión: ruff, bandit y pull request | Pull request y revisión del Revisor; **ruff y bandit corren en cada pull request** (`ruff.toml`, `requirements-dev.txt`). Bandit no reporta problemas; 4 consultas SQL del panel llevan una exclusión justificada | Cumplido |
| Documentación: Markdown y Swagger | Markdown y Swagger en `/docs` (FastAPI lo genera). Está apagado por defecto y se activa con `DOCS_API=1`, porque carga scripts de un CDN en el mismo origen que la app | Cumplido |
| Revisión humana que aprueba, corrige o rechaza | Aprobé las especificaciones y el primer PR; después delegué la aprobación en Claude Code mientras el CI y la revisión de código estuvieran en verde | Cumplido con salvedad |
| GitHub Actions: pruebas y revisiones en cada cambio | Ruff, bandit y pruebas en cada pull request; el artefacto se genera solo si todo pasa | Cumplido |

## Cambios respecto a la especificación v1.0

| Tema | Original | Final | Por qué |
| --- | --- | --- | --- |
| Asistente | El LLM convierte la pregunta en filtro | Reglas primero; el LLM local solo si las reglas no entienden | Respuesta inmediata en un equipo sin GPU; el filtro se valida igual |
| Alertas | Reglas y Jev ordena; el LLM redacta la explicación | El motivo lo redacta el código; Jev solo ordena | Una explicación determinista nunca inventa cifras (RN-92) |
| Jev | Categoría y prioridad | Igual, pero la prioridad se pide **después** del commit | La revisión encontró que se llamaba a la red con la base bloqueada |
| Resumen | El LLM redacta | Cifras y consejos por reglas; el LLM puede reescribir y se descarta si cambia una cifra | RN-102 |
| Importación | Archivo con detección de duplicados | Además, pares de transferencia, tope de llamadas a la IA y texto tratado como dato | Revisión y HU08 |
| MCP | Entrega el requisito al Planificador | Dos servidores MCP de solo lectura: el de requisitos (tres herramientas, lo usa el orquestador multiagente) y el de consultas de la app (`consultar_gastos`, lo usa el asistente) | Se agregaron al final del desarrollo |
| Seguridad web | No especificada | CSP y cabeceras, una conexión por petición, migración de la base | Hallazgos de la revisión |
| Cliente | PWA | PWA servida por el mismo backend (sin segundo servicio) | Un solo proceso para la demo y el uso personal |

No cambió: SQLite, FastAPI, la regla de que la IA nunca escribe en la base ni genera SQL, y los datos sintéticos en el repositorio.
