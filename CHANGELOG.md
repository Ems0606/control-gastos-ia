# Historial de cambios

Cada cambio entró a `main` por un Pull Request con CI en verde y una revisión de código; Claude Code lo fusionó con mi cuenta por la aprobación que delegué (ver el README). El detalle de cada uno (qué propuso la IA, qué se corrigió) está en el [AI Development Log](docs/ai-development-log.md); la lista de commits por rol está en [commits-agentes.md](docs/commits-agentes.md) y el historial completo, en `git log`.

| PR | Fecha de merge (UTC) | Cambio | Rama |
| --- | --- | --- | --- |
| #23 | 2026-12-14 | Especificaciones v1.0 | `docs/especificaciones` |
| #24 | 2026-12-14 | HU01, HU02, HU17: usuarios, sesiones y cuentas | `feat/hu01-02-17-usuarios-cuentas` |
| #25 | 2026-12-14 | HU03-06, HU10, HU11: movimientos, transferencias, compartidos y reembolsos | `feat/hu03-06-10-11-movimientos` |
| #26 | 2026-12-14 | HU07, HU08, HU09: importación segura y categorización con IA | `feat/hu07-08-09-importacion-categorizacion` |
| #27 | 2026-12-14 | HU12, HU13, HU14: presupuestos, panel y alertas | `feat/hu12-13-14-presupuestos-panel-alertas` |
| #28 | 2026-12-14 | HU15, HU16, HU19: asistente, resumen con consejos y prioridad de alertas | `feat/hu15-16-19-asistente-resumen-prioridad` |
| #29 | 2026-12-14 | HU18: app web instalable para el celular (PWA) | `feat/hu18-pwa-movil` |
| #30 | 2026-12-14 | Documentación final, trazabilidad y servidor MCP de requisitos | `docs/documentacion-final` |
| #31 | 2026-12-14 | Arquitectura: diagrama enviado como original, comparación y Swagger sin bloqueo | `docs/arquitectura-enviada` |
| #35 | 2026-12-15 | HP04: ruff y bandit en la revisión y en CI | `feat/hp04-ruff-bandit` |
| #36 | 2026-12-15 | HU20: gastos etiquetados, precisión de la categorización y prueba real con Jev | `feat/hu20-precision-categorizacion` |
| #38 | 2026-12-15 | HP06: skills de los cuatro roles y orquestador multiagente local | `feat/hp06-multiagentes-skills` |
| #39 | 2026-12-15 | HP05: MCP dentro de la app y tool calling del asistente | `feat/hp05-mcp-en-la-app` |
| #41 | 2026-12-15 | HU21: exportar movimientos a CSV (flujo multiagente local) | `feat/hu21-exportar-con-multiagentes` |
| #42 | 2026-12-15 | Checklist final: cifras al día, CHANGELOG y spec ai-log | `docs/checklist-final` |
| #44 | 2026-12-15 | HP07: interfaz cercana y clara con el skill de diseño impeccable | `feat/ui-amigable` |
| #45 | 2026-12-16 | Corregir sumarDias en zonas horarias adelantadas | `fix/sumar-dias-zona-horaria` |
| #46 | 2026-12-16 | Entregables: cifras al día, diagrama final en SVG y commits de agentes | `docs/entregables-final` |
| #47 | 2026-12-16 | Quitar de la documentación material de preparación que no es un entregable | `docs/quitar-notas-presentacion` |
| #48 | 2026-12-16 | Correcciones de la revisión de entregables: CHANGELOG, conteo de Pull Requests y pruebas unitarias | `docs/correcciones-entregables` |
| #49 | 2026-12-16 | Aclarar en la documentación quién hizo cada paso del proceso | `docs/redaccion-autoria` |
| #50 | 2026-12-16 | Aclarar las descripciones del CHANGELOG y del AI log | `docs/aclarar-descripciones` |

Los commits de trabajo de un agente llevan el prefijo `[agente:rol]`; los demás son mi aprobación de las especificaciones y los merges de cada PR, que Claude Code ejecuta con mi cuenta por delegación mía.
