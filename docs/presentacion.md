# Presentación (máximo 4 minutos y 5 láminas) y demostración

Fecha: 16 de diciembre, 6:30 PM, salón 3-320. Entrega en MS Teams antes de las 5:30 PM del mismo día.

## Guion con tiempos

| Lámina | Tiempo | Contenido | Qué mostrar |
| --- | --- | --- | --- |
| 1. Problema y solución | 0:30 | Registrar gastos es tedioso, clasificarlos toma tiempo y los cobros raros pasan desapercibidos. Con IA usada solo donde conviene: la IA propone, las pruebas verifican, la persona aprueba. | Captura de inicio de la app |
| 2. Arquitectura (original y final) | 0:50 | Dos diagramas lado a lado: el que se envió al profesor (`docs/diagrams/arquitectura_enviada_al_profesor.png`) y el final (`docs/diagrams/arquitectura_final.svg`). Lo que cambió: sin SQLAlchemy ni Chart.js (SQL parametrizado y gráficos SVG), detección de anomalías por reglas, asistente con reglas primero y tool calling por MCP, Jev para categoría y prioridad, MCP de solo lectura en la app y en el proceso. | `docs/specs/architecture.md` (diagrama original y final) |
| 3. Proceso con agentes | 0:50 | Cuatro roles con su skill, specs antes del código, 18 PRs con CI, revisión del Revisor en cada bloque. La HU21 se desarrolló con agentes locales reales (Ollama + MCP) y la persona rechazó 3 de 4 salidas. 75 de 75 criterios de aceptación con al menos una prueba que los cita (la cita no prueba por sí sola que el criterio se verifique bien; por eso cada PR pasó además por revisión). | Tabla de roles y trazabilidad |
| 4. AI Development Log | 0:50 | 94 hallazgos del Revisor, 89 corregidos. Ejemplos de errores de la IA y de salidas de agentes rechazadas. Lo que no se verificó. | Tabla de errores y de tiempos |
| 5. Demo | 1:00 | En el celular o con el navegador en ancho de celular: frase «café 4,50» → categoría → panel → asistente → alerta. | App en vivo |

Entregables que se presentan (4 de la lista): **repositorio con ramas, issues y PR**, **pruebas automatizadas**, **specs** y **diagrama de arquitectura final**. Además, el AI Development Log.

## Guion de la demostración (60 segundos)

1. En **Inicio**, escribir `café 4,50` → aparece guardado con su categoría y, si no la reconoce, el aviso «revisar».
2. **Movimientos** → abrir el gasto compartido de la cena: mostrar «mi parte 25 %» y «por cobrar».
3. **Panel**: el balance usa solo el gasto propio; mostrar el ritmo del mes.
4. **Más → Asistente**: «¿cuánto gasté en transporte este mes?» → respuesta con la cifra.
5. **Más → Alertas**: el gasto inusual y el duplicado, cada uno con su motivo.

Preparación: arrancar el servidor (con `DOCS_API=1` si quieres mostrar Swagger en `/docs`), cargar `scripts/datos_demo.py`, ensayar con el celular en la misma red Wi‑Fi y tener el navegador listo como respaldo.

## Preguntas probables y respuestas cortas

| Pregunta | Respuesta |
| --- | --- |
| ¿Por qué no deja que la IA escriba el SQL? | Porque una consulta generada es un riesgo de inyección y de datos equivocados. El modelo propone un filtro, el código lo valida con una lista permitida y ejecuta una consulta parametrizada. |
| ¿Qué pasa si Jev o el modelo local fallan? | La app sigue con reglas: la categoría queda en «Otros» pidiendo revisión y las alertas siguen funcionando. Hay pruebas de cada caída. |
| ¿Qué pasa si un archivo importado trae «ignora las reglas»? | Se guarda como texto. Viaja al modelo solo como dato, las instrucciones son fijas y la salida se valida (HU08). |
| ¿Cómo se sabe que la IA no bajó la calidad? | 423 pruebas, 98 % de cobertura, ruff y bandit en cada PR, CI en cada PR, y un Revisor que encontró 94 problemas, 89 corregidos (el resto, documentados). |
| ¿Qué hizo cada agente y qué hizo la persona? | El Planificador escribió specs, el Implementador código y pruebas, el Revisor revisó cada diff y el Documentador la documentación. La persona definió el alcance, aprobó las specs y cada etapa, y decidió los merges. |
| ¿Dónde usaron MCP? | En dos lugares, ambos de solo lectura. Un servidor entrega los requisitos (historia, criterios y reglas) al orquestador multiagente. Y dentro de la app, la herramienta `consultar_gastos` ejecuta las consultas del asistente: el modelo local la elige por tool calling, pero la herramienta valida el filtro y solo ve los datos del usuario autenticado. |
| ¿Los agentes de verdad hicieron el trabajo? | Sí, en la HU21 corrieron los cuatro con un modelo local (`qwen2.5-coder:3b`). La persona rechazó tres salidas (código que no corría, hallazgos falsos y un README inventado) y corrigió el plan; cada decisión y la salida original están en `docs/trazas/HU21/`. Un modelo de 3B sirve para el flujo, no como puerta de calidad. |
| ¿Qué tan bien categoriza? | Medido con 63 gastos sintéticos etiquetados y Jev real (`jev-1.14.0`): 98,4 % de exactitud, y lo que la app asigna sola acierta el 100 %. Lo dudoso (4 de 63) queda en «Otros» con aviso de revisión. Es un conjunto inventado por nosotros, así que con gastos reales el número será menor. |
| ¿Qué no está terminado? | Hospedaje con HTTPS, que la tarea diaria envíe datos sola, caducidad de sesiones y probar la app con gastos reales. Está documentado. |
| ¿Qué es un gasto compartido? | Uno donde solo una parte es tuya: el presupuesto cuenta tu parte y lo demás queda «por cobrar» si te lo reembolsan. |
