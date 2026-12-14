# Control de gastos con IA

Aplicación web de control de gastos personales con IA, desarrollada con agentes de IA en todo el ciclo de desarrollo y con revisión humana. Proyecto final de Tópicos Especiales II (UTP, 1GS-241).

> Estado: en desarrollo. Las especificaciones están en `docs/specs/`.

## Qué hace

Registro rápido de gastos (formulario, frase o archivo), cuentas y tarjetas, gastos compartidos y reembolsos, presupuestos, panel semanal y mensual, alertas de anomalías, asistente de consulta y resumen con consejos. Funciona como app web instalable en el celular.

## Documentación

- `docs/specs/outcome.md`: problema, resultado e indicadores
- `docs/specs/architecture.md`: arquitectura de alto nivel
- `docs/specs/business-rules.md`: reglas de negocio
- `docs/specs/api.md`: API
- `docs/specs/data-model.md`: modelo de datos
- `docs/specs/acceptance-criteria.md`: historias y criterios de aceptación
- `docs/ai-development-log.md`: AI Development Log

## Requisitos

Python 3.12 o superior.

## Ejecutar pruebas

```
python -m pip install -r requirements.txt
python -m pytest -q
```

## Datos y claves

Todos los datos del repositorio son sintéticos. Las claves (por ejemplo `JEV_API_KEY`) se leen de variables de entorno y no se guardan en Git.
