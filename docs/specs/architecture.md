# Spec: Arquitectura de alto nivel

Versión 1.0 (original, abajo) y versión final (al final del documento) con la comparación de lo que cambió.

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

## Qué hace cada capa

| Capa | Contenido |
| --- | --- |
| App web (PWA) | Registro rápido, movimientos, cuentas, presupuesto, panel semanal y mensual, alertas, chat asistente, importación. Instalable en el celular. |
| Backend API | Autenticación, cuentas, movimientos, transferencias, reembolsos, importación, presupuestos, panel, alertas, asistente y resumen. |
| Categorizador | Reglas → corrección previa → Jev (`choice` con probabilidades) → revisión humana. |
| Detector de anomalías | Reglas estadísticas y de duplicados; Jev (`noul`) solo ordena por prioridad. |
| Asistente | Ollama convierte la pregunta en un filtro JSON validado; el backend consulta; el modelo redacta con las cifras ya calculadas. |
| Base de datos | SQLite con los datos del modelo de datos. |
| Proceso con agentes | Cuatro roles con traspasos por archivos; herramienta MCP de solo lectura que entrega el requisito; aprobación humana antes del merge. |

## Decisiones de diseño

1. **Reglas primero, IA después:** menos llamadas, más predecible, más barato.
2. **Jev para decisiones tipadas** (categoría con probabilidad, prioridad de alerta); **LLM local para texto libre** (filtros del asistente y redacción). Cada modelo hace lo que mejor hace, como en el Lab 15.
3. **La IA nunca escribe en la base de datos ni genera SQL.** Su salida es un dato validado.
4. **Texto importado = dato.** Defensa ante inyección de instrucciones (Lab 11).
5. **SQLite y archivo local:** sin servidor externo; la demo y el uso personal corren en la misma máquina.
6. **PWA:** una sola base de código web que funciona en el celular.

## Integraciones

| Integración | Para qué | Claves |
| --- | --- | --- |
| Jev (TypeSafe AI) | Categoría con probabilidad, prioridad de alertas | `JEV_API_KEY` (variable de entorno) |
| Ollama (`qwen2.5`) | Filtro del asistente y redacción de resúmenes | Ninguna (local) |
| GitHub Actions | Pruebas en cada PR, artefacto tras el merge | `GITHUB_TOKEN` solo lectura |
| MCP (herramienta de requisitos) | Entrega el requisito autorizado al Planificador | Ninguna |


---

# Arquitectura final (al terminar el desarrollo)

```mermaid
flowchart LR
    subgraph Cliente[Celular o navegador]
      W[App web PWA<br/>HTML + JS sin dependencias<br/>servicio sin conexión solo de la carcasa]
    end
    subgraph Backend[Backend FastAPI - cabeceras de seguridad y CSP]
      A[Auth: hash con sal<br/>y sesiones]
      C1[Cuentas, movimientos<br/>transferencias, compartidos<br/>reembolsos]
      I[Importador seguro<br/>huella contra duplicados<br/>tope de llamadas a la IA]
      CAT[Categorizador<br/>reglas del usuario, generales, IA]
      PN[Presupuestos y panel<br/>semana y mes - gasto propio]
      AL[Alertas por reglas<br/>inusual y duplicado]
      AS[Asistente: reglas primero<br/>filtro validado, consulta segura]
      RS[Resumen y consejos<br/>cifras calculadas]
    end
    DB[(SQLite<br/>una conexión por petición)]
    subgraph IA[Servicios de IA - salida siempre validada, fallo = seguir con reglas]
      J[Jev<br/>choice: categoría con probabilidad<br/>noul: prioridad de alertas]
      O[Ollama local<br/>filtro del asistente si las reglas no alcanzan<br/>reescritura del resumen]
    end
    W -->|JSON + token| A
    W --> C1
    W --> I
    W --> PN
    W --> AS
    W --> RS
    C1 --> CAT
    I --> CAT
    CAT -. solo si nada coincide .-> J
    C1 --> DB
    I --> DB
    PN --> DB
    AL --> DB
    AS --> DB
    RS --> DB
    C1 --> AL
    I --> AL
    AL -. después del commit .-> J
    AS -. si las reglas no entienden .-> O
    RS -. opcional, se descarta si cambia una cifra .-> O
    subgraph Proceso[Proceso de desarrollo con agentes]
      PL[Planificador] --> IM[Implementador] --> RV[Revisor] --> DC[Documentador]
      MCP[(Servidor MCP<br/>requisitos solo lectura)] --> PL
      H{{Aprobación humana}}
    end
    RV --> H
    H --> GH[GitHub: ramas, issues, PR<br/>Actions: pruebas y artefacto]
```

## Qué cambió frente a la arquitectura original

| Tema | Original | Final | Por qué |
| --- | --- | --- | --- |
| Asistente | El LLM convierte la pregunta en filtro | Reglas primero; el LLM local solo si las reglas no entienden | Respuesta inmediata en un equipo sin GPU; el filtro se valida igual |
| Alertas | Reglas y Jev ordena; el LLM redacta la explicación | El motivo lo redacta el código; Jev solo ordena | Una explicación determinista nunca inventa cifras (RN-92) |
| Jev | Categoría y prioridad | Igual, pero la prioridad se pide **después** del commit | La revisión encontró que se llamaba a la red con la base bloqueada |
| Resumen | El LLM redacta | Cifras y consejos por reglas; el LLM puede reescribir y se descarta si cambia una cifra | RN-102 |
| Importación | Archivo con detección de duplicados | Además, pares de transferencia, tope de llamadas a la IA y texto tratado como dato | Revisión y HU08 |
| MCP | Entrega el requisito al Planificador | Servidor de solo lectura con tres herramientas; se usa para verificar que cada historia tenga criterios y reglas existentes | Se agregó al final; el desarrollo se guió por las specs en archivos |
| Seguridad web | No especificada | CSP y cabeceras, una conexión por petición, migración de la base | Hallazgos de la revisión |
| Cliente | PWA | PWA servida por el mismo backend (sin segundo servicio) | Un solo proceso para la demo y el uso personal |

No cambió: SQLite, FastAPI, la regla de que la IA nunca escribe en la base ni genera SQL, y los datos sintéticos en el repositorio.
