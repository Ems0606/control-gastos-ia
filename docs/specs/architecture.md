# Spec: Arquitectura de alto nivel

Versión 1.0 (original). La versión final se actualiza al terminar y se compara con esta.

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
