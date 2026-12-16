# Quién hizo cada commit

Cada commit se identifica por el prefijo de su mensaje:

- `[agente:planificador]`, `[agente:implementador]`, `[agente:revisor]`, `[agente:documentador]`: el trabajo lo produjo
  un agente de IA (Claude Code o, en la HU21, un modelo local con Ollama); cada PR pasó por una revisión de código
  y por el CI antes del merge.
- Sin prefijo: mi aprobación de las especificaciones y el commit que cierra cada Pull Request (el merge), que
  Claude Code ejecuta con mi cuenta de GitHub por la aprobación que le delegué (CI en verde y revisión sin
  hallazgos importantes). Ese commit reúne el contenido del PR, cuyo trabajo de agente está etiquetado en los
  commits con prefijo de la propia rama.

Todos los commits usan mi cuenta de GitHub; el prefijo, y no el autor del commit, es lo que los distingue.
La convención y la bitácora de lo que cada agente propuso y se rechazó están en el
[AI Development Log](ai-development-log.md). Las salidas reales de los agentes locales de la HU21 están en
[`docs/trazas/HU21/`](trazas/HU21/).

Este archivo lo genera `python scripts/commits_agentes.py` a partir del historial de git; para actualizarlo,
ejecútalo desde `main` y con el historial completo (no desde una rama ni desde un clon superficial).

## Resumen

| Rol del agente | Commits |
| --- | --- |
| planificador | 3 |
| implementador | 27 |
| revisor | 2 |
| documentador | 13 |
| **Total de agentes** | **45** |
| **Sin etiqueta (aprobación y merges)** | **21** |

## Commits de agentes

| Commit | Rol | Cambio | PR |
| --- | --- | --- | --- |
| `27d8292` | implementador | Estructura inicial, CI y prueba de salud | — |
| `5b3d313` | planificador | Especificaciones v1.0: outcome, arquitectura, reglas, API, modelo de datos y criterios | #23 |
| `b399663` | implementador | HU01, HU02 y HU17: usuarios, sesiones, cuentas y saldos con pruebas | #24 |
| `72134fc` | implementador | Corregir hallazgos de la revisión: conexión por petición, categorías únicas, deuda con ingresos | #24 |
| `7f8f398` | implementador | HU03 a HU06, HU10 y HU11: movimientos, frase, transferencias, compartidos y reembolsos | #25 |
| `a85c56a` | implementador | Corregir hallazgos del PR #25: reglas por palabra completa, reembolsos, frase, LIKE y tipos estrictos | #25 |
| `9163087` | implementador | HU07, HU08, HU09 y HU19 (categoría): importación segura, categorización con reglas e IA y cliente Jev | #26 |
| `7bdc760` | implementador | Corregir hallazgos del PR #26: endpoint sin bloqueo, tope de IA, transferencias, ingresos y cuentas | #26 |
| `aef1ca1` | implementador | HU12, HU13 y HU14: presupuestos, panel semanal y mensual, y alertas de anomalías | #27 |
| `4506dfe` | implementador | Corregir hallazgos del PR #27: historial por fecha, reevaluar al editar, presupuestos sin crear categorías | #27 |
| `141679c` | implementador | HU15, HU16 y HU19: asistente de consulta, resumen con consejos y prioridad de alertas con Jev | #28 |
| `21dd357` | implementador | Corregir hallazgos del PR #28: migración, periodos del asistente, validación del LLM y prioridad tras el commit | #28 |
| `de28e11` | implementador | HU18: app web instalable para el celular (PWA), datos de demostración y capturas | #29 |
| `0367ce8` | implementador | Corregir hallazgos del PR #29: categoría al editar, carrera de renders, mes por pantalla, foco del modal, CSP y pruebas de utilidades | #29 |
| `305dd15` | documentador | Documentación final: README, arquitectura final, guía de uso, guion de la presentación, trazabilidad y servidor MCP de requisitos | #30 |
| `18e5dbf` | documentador | Corregir hallazgos del PR #30: afirmaciones de cobertura, advertencia de red, validación MCP, trazabilidad y datos de demostración probados | #30 |
| `054d01e` | documentador | Arquitectura: el diagrama enviado al profesor es la original, comparación con lo construido y Swagger sin bloqueo de CSP | #31 |
| `22d8026` | implementador | Swagger apagado por defecto (DOCS_API=1), fábrica de la app, pruebas y cifras actualizadas | #31 |
| `7b9e89f` | documentador | Registrar la comparación con el diagrama enviado y la revisión del PR #31 en el log | #31 |
| `7901abc` | implementador | HP04: ruff y bandit en la revisión y en CI, hallazgos corregidos y exclusiones justificadas | #35 |
| `9d876cd` | implementador | Corregir hallazgos del PR #35: versiones fijas, pruebas que ejecutan ruff y bandit, prueba de inyección y cifras actualizadas | #35 |
| `5a05b65` | implementador | HU20: conjunto de gastos etiquetados, medición de precisión y prueba real con Jev | #36 |
| `7bab6dc` | documentador | Resultados de la prueba real con Jev en README y guía de uso | #36 |
| `74afdb3` | implementador | Corregir hallazgos del PR #36: no borrar el resultado real sin clave, límites de la medición, cifras y guía de claves; segunda corrida con Jev real | #36 |
| `778250c` | implementador | HP06: skills de los cuatro roles, CLAUDE.md y orquestador multiagente local (Ollama + MCP) con trazas | #38 |
| `49c3875` | implementador | Corregir hallazgos del PR #38: marcas de datos, presupuesto de contexto, archivos nuevos en el diff y errores claros | #38 |
| `7e850a0` | implementador | HP05: herramienta MCP de consulta de solo lectura en la app y tool calling del asistente con Ollama | #39 |
| `9e7f26f` | implementador | Corregir hallazgos del PR #39: categorías como datos, errores claros, caché, raíz singular/plural y burbuja de espera | #39 |
| `d6737a9` | planificador | HU21: especificación de exportación a CSV (RN-110 a RN-112, AC21.1 a AC21.5) | #41 |
| `d393784` | planificador | HU21: plan propuesto por el Planificador local (qwen2.5-coder:3b), sin editar | #41 |
| `7af12a8` | revisor | HU21: plan aprobado con correcciones (estructura real del proyecto, transferencias) | #41 |
| `32a820c` | implementador | HU21: exportación a CSV (servicio, endpoint y pruebas); la propuesta del agente local se rechazó y se reescribió | #41 |
| `094f71b` | revisor | HU21: revisión del agente local y decisión sobre sus hallazgos | #41 |
| `a883399` | documentador | HU21: decisión sobre la salida del Documentador local y documentación real (API, README, guía de uso, AI log) | #41 |
| `91dec58` | implementador | Corregir hallazgos del PR #41: la importación deshace la neutralización, Cache-Control no-store y pruebas más estrictas | #41 |
| `73ecb2a` | documentador | Checklist final: cifras al día, historial de cambios (CHANGELOG) y especificación ai-log | #42 |
| `fbe4f3e` | documentador | Corregir hallazgos del PR #42: CHANGELOG con su propio PR y totales acotados al PR #41 | #42 |
| `5a63cf7` | implementador | HP07: interfaz cercana y clara (paleta OKLCH con contraste AA, iconos propios, tema oscuro, Inicio reorganizado) y PRODUCT.md | #44 |
| `6ab82fc` | implementador | Corregir hallazgos del PR #44: hover del segmento activo, aria-busy, doble envío de sugerencias y más pares de contraste | #44 |
| `7d7fd32` | implementador | Corregir «Ayer» y la navegación semanal en zonas muy adelantadas (sumarDias con partes locales) | #45 |
| `154c2c5` | documentador | Entregables: cifras al día, diagrama final en SVG, CHANGELOG y archivo de commits de agentes | #46 |
| `0904e76` | documentador | Corregir hallazgos del PR #46: flechas de IA desde los módulos correctos, nota de regeneración y fecha del CHANGELOG | #46 |
| `fa88b54` | documentador | Quitar las notas de preparación de la presentación del repositorio (no son un entregable) | #47 |
| `5f9c2ec` | documentador | Aclarar en el AI log que el guion de la presentación se quitó del repositorio | #47 |
| `bbd3384` | documentador | Redacción en la voz de la autora y corrección de lo que atribuía a la persona aprobaciones y revisiones | — |

## Commits sin etiqueta (aprobación y merges)

| Commit | Rol | Cambio | PR |
| --- | --- | --- | --- |
| `6dbeaa4` | sin etiqueta | Aprobar especificaciones v1.0 | #23 |
| `4fbb688` | sin etiqueta | Especificaciones v1.0 (#23) | — |
| `1294f10` | sin etiqueta | HU01, HU02, HU17: usuarios, sesiones y cuentas (#24) | — |
| `1e214c2` | sin etiqueta | HU03-06, HU10, HU11: movimientos, transferencias, compartidos y reembolsos (#25) | — |
| `953b953` | sin etiqueta | HU07, HU08, HU09: importación segura y categorización con IA (#26) | — |
| `5a80b53` | sin etiqueta | HU12, HU13, HU14: presupuestos, panel y alertas (#27) | — |
| `2f56b36` | sin etiqueta | HU15, HU16, HU19: asistente, resumen con consejos y prioridad de alertas (#28) | — |
| `d88b6fa` | sin etiqueta | HU18: app web instalable para el celular (PWA) (#29) | — |
| `0e59c17` | sin etiqueta | Documentación final, trazabilidad y servidor MCP de requisitos (#30) | — |
| `7ec6a81` | sin etiqueta | Arquitectura: diagrama enviado como original, comparación y Swagger opt-in (#31) | — |
| `15f819d` | sin etiqueta | HP04: ruff y bandit en la revisión y en CI (#35) | — |
| `0d0ed01` | sin etiqueta | HU20: gastos etiquetados, precisión de la categorización y prueba real con Jev (#36) | — |
| `fa74956` | sin etiqueta | HP06: skills de los cuatro roles y orquestador multiagente local (#38) | — |
| `de6a4fe` | sin etiqueta | HP05: MCP dentro de la app y tool calling del asistente (#39) | — |
| `0e351ab` | sin etiqueta | HU21: exportar movimientos a CSV con el flujo multiagente local (#41) | — |
| `fcdb710` | sin etiqueta | Checklist final: cifras al día, CHANGELOG y spec ai-log (#42) | — |
| `fd46040` | sin etiqueta | HP07: interfaz cercana y clara con el skill de diseño impeccable (#44) | — |
| `d778a86` | sin etiqueta | Corregir sumarDias en zonas horarias adelantadas (#45) | — |
| `495c7ab` | sin etiqueta | Entregables: cifras al día, diagrama final en SVG y commits de agentes (#46) | — |
| `e5e48ee` | sin etiqueta | Quitar las notas de preparación de la presentación del repositorio (#47) | — |
| `2a8015b` | sin etiqueta | Correcciones de la revisión de entregables: CHANGELOG, conteo de PRs y pruebas unitarias (#48) | — |
