# Instrucciones del proyecto para agentes de IA

Aplicación de control de gastos personales con IA (FastAPI + SQLite + app web sin dependencias). Proyecto final de Tópicos Especiales II.

## Cómo se trabaja
- Cuatro roles, cada uno con su skill en `.claude/skills/<rol>/SKILL.md`: **planificador**, **implementador**, **revisor** y **documentador**. Los skills son las instrucciones de cada rol y también las usa el orquestador local (`herramientas/multiagentes.py`).
- Las especificaciones van primero (`docs/specs/`); el requisito autorizado se lee por el servidor MCP de solo lectura (`herramientas/mcp_requisitos.py`).
- Una rama y un Pull Request por bloque de trabajo. Ningún merge sin CI en verde y sin revisión.
- La persona responsable fija el alcance y la regla de aprobación; los agentes proponen. Claude Code fusiona cada PR por delegación suya cuando el CI está en verde y la revisión no deja hallazgos importantes.

## Convenciones
- Commits de trabajo de un agente: prefijo `[agente:planificador]`, `[agente:implementador]`, `[agente:revisor]` o `[agente:documentador]`. Sin prefijo: la aprobación de las especificaciones y los merges, que Claude Code ejecuta con la cuenta de la persona por delegación suya.
- Nada de claves ni datos reales en el repositorio: las claves van en variables de entorno y todos los datos versionados son sintéticos.
- Montos en centavos enteros; consultas SQL siempre con parámetros `?`.
- La IA nunca escribe en la base de datos ni genera SQL; su salida siempre se valida.

## Comandos
```
python -m ruff check .
python -m bandit -r app herramientas scripts -q
python -m pytest -q --cov=app
python scripts/trazabilidad.py
```
