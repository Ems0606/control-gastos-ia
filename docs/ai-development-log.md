# AI Development Log

Registro de cómo se usó IA para desarrollar este proyecto, qué propuso, qué se aceptó, qué se corrigió y qué se rechazó. La persona responsable del proyecto es Emily Cordoba, que actúa como directora: define el alcance, aprueba cada etapa y decide el merge.

## Roles de los agentes

| Rol | Qué hace | Herramienta real | Qué no puede hacer |
| --- | --- | --- | --- |
| Planificador | Convierte requisitos en especificaciones, historias, criterios y tareas | Claude Code (modelo Claude Sonnet 5.5) | Aprobar su propio plan |
| Implementador | Escribe código y pruebas por historia, en una rama | Claude Code | Integrar a `main` sin PR y sin CI en verde |
| Revisor | Revisa cada diff y el resultado real de las pruebas | Claude Code (sesión de revisión separada) y revisión humana | Declarar "todo bien" sin evidencia |
| Documentador | Sugiere README y documentación a partir del código aprobado | Claude Code y Ollama (qwen2.5) | Escribir sin que se revise |
| Servicios de IA de la app | Categorizar, priorizar alertas, redactar | Jev (TypeSafe AI) y Ollama local | Ejecutar SQL o escribir en la base de datos |

La herramienta MCP de requisitos (solo lectura) entrega al Planificador el requisito autorizado.

## Convención de commits

- `[agente:planificador]`, `[agente:implementador]`, `[agente:revisor]`, `[agente:documentador]`: el trabajo lo produjo un agente de IA y la persona lo revisó.
- Sin etiqueta: decisión o cambio de la persona responsable.

## Bitácora de intervenciones

| Fecha | Rol | Historia | Qué se pidió | Qué respondió la IA | Decisión | Nota |
| --- | --- | --- | --- | --- | --- | --- |
| 2026-12-13 | Planificador | Idea | Mejorar la idea inicial del proyecto | Propuso categorización híbrida (reglas, luego IA validada), alertas por reglas y consultas con filtros validados | Aceptado con cambios | La persona añadió Jev, uso personal, cuentas, tarjetas, compartidos y reembolsos |
| 2026-12-13 | Planificador | Alcance | Definir núcleo y opcionales | Clasificó el asistente y el resumen como opcionales | **Corregido** | Ya estaban comprometidos en el documento enviado al profesor; pasaron a núcleo |
| 2026-12-13 | Planificador | Plan | Calendario hasta el 16 de diciembre | Plan de 3 días con núcleo primero | Aceptado | |
| 2026-12-13 | Planificador | Specs | Escribir outcome, architecture, business-rules, api, data-model, acceptance-criteria | Specs v1.0 | Aprobado por la persona (PR #23) | |
| 2026-12-13 | Implementador | HU01, HU02, HU17 | Backend de usuarios, sesiones y cuentas con pruebas | 17 pruebas y 8 archivos de código | Aceptado tras revisión | PR #24 |
| 2026-12-13 | Revisor | HU01, HU02, HU17 | Revisar el diff del PR #24 | 8 hallazgos: 3 importantes (conexión SQLite compartida entre hilos, UNIQUE con NULL en categorías, deuda de tarjeta ignora ingresos) y 5 menores | 6 corregidos, 2 pospuestos | Pospuestos: caducidad de sesiones y tipo de saldo_inicial (anotados como mejoras) |
| 2026-12-13 | Implementador | HU03-06, HU10, HU11 | Movimientos, frase, transferencias, compartidos y reembolsos | 64 pruebas | Aceptado tras revisión | PR #25 |
| 2026-12-13 | Revisor | HU03-06, HU10, HU11 | Revisar el diff del PR #25 | 8 hallazgos: 2 importantes (reglas por subcadena capturan descripciones ajenas; desmarcar reembolsable dejaba reembolsos huérfanos) y 6 menores | 7 corregidos, 1 pospuesto | Pospuesto: tipo gasto/ingreso en la búsqueda de categoría |
| 2026-12-13 | Implementador | HU03 | Rechazo de montos booleanos | Una prueba propia detectó que `true` se aceptaba como monto (coerción de pydantic) | **Corregido** | Fallo del código del propio agente, detectado por una prueba antes de la revisión |
| 2026-12-13 | Implementador | HU07, HU08, HU09, HU19 (categoría) | Importación segura, categorización con reglas e IA y cliente Jev | 116 pruebas | Aceptado tras revisión | PR #26 |
| 2026-12-13 | Revisor | HU07, HU08, HU09 | Revisar el diff del PR #26 | 8 hallazgos: 4 importantes (endpoint async que bloquea el servidor, tope de llamadas a la IA que no cuenta los fallos, importación de transferencias a la misma cuenta, ingresos categorizados como gastos) y 4 menores | 8 corregidos | El Revisor detectó que la defensa contra caídas de Jev no limitaba el costo en tiempo |
| 2026-12-14 | Implementador | HU12, HU13, HU14 | Presupuestos, panel semanal y mensual, alertas de anomalías | 158 pruebas | Aceptado tras revisión | PR #27. Una prueba propia tenía el valor esperado mal (media 11.00, no 10.00); se corrigió la prueba, no el código |
| 2026-12-14 | Revisor | HU12, HU13, HU14 | Revisar el diff del PR #27 | 6 hallazgos: 1 importante (el historial de alertas se ordenaba por id, no por fecha, y fallaba con archivos en orden inverso) y 5 menores | 6 corregidos | |
| 2026-12-14 | Implementador | HU15, HU16, HU19 | Asistente de consulta, resumen con consejos y prioridad de alertas con Jev | 234 pruebas | Aceptado tras revisión | PR #28 |
| 2026-12-14 | Revisor | HU15, HU16, HU19 | Revisar el diff del PR #28 | 8 hallazgos: 6 importantes (falta de migración de la base, `hoy?` y `ayer?` no reconocidos con signos de puntuación, `en el mes de noviembre` tomado como este mes, valores no hashables del LLM que causaban error 500, texto del LLM que llegaba a la respuesta, llamada de red con la base bloqueada) y 2 menores | 8 corregidos | Dos de los fallos (texto del LLM en la respuesta y error 500) rompían reglas de seguridad de la propia especificación |
| 2026-12-14 | Implementador | HU18 | App web instalable para el celular (HTML, CSS y JavaScript sin dependencias) | PWA con 9 pantallas, probada en un navegador con ancho de celular | Aceptado tras revisión | PR #29. La prueba manual encontró que el servicio sin conexión no se registra dentro del navegador de la herramienta; se verificó que `sw.js` se sirve bien y queda pendiente probarlo en un navegador real |
| 2026-12-14 | Revisor | HU18 | Revisar el diff del PR #29 | 7 hallazgos: 2 importantes (guardar sin cambios movía una subcategoría a una categoría nueva; una respuesta lenta de otra pestaña pisaba la pantalla actual) y 5 menores (caché con errores, mes compartido entre pantallas, foco del modal, falta de CSP, sin pruebas de la lógica de la interfaz) | 7 corregidos | Se verificó en el navegador que ya no se crea la categoría `Metro` de primer nivel |

## Tiempo estimado: con IA frente a sin IA

| Bloque | Con IA (real) | Sin IA (estimado) | Nota |
| --- | --- | --- | --- |
| Especificaciones | | | Se completa al final |
| Backend | | | |
| Frontend | | | |
| Pruebas y CI | | | |
| Documentación | | | |

## Intervenciones humanas (resumen)

Se completa al terminar: respuestas de la IA corregidas o rechazadas / total de intervenciones.
