<!-- rol: persona (revisión de la salida del Documentador) | fecha: 2026-12-14 | La revisión la hizo Claude Code en nombre de la persona responsable, por delegación suya. -->

## Decisión sobre `04_documentacion_sugerida.md`: rechazada, se escribió la documentación real

El Documentador local (`qwen2.5-coder:3b`) recibió el plan y el diff. Su salida **no se aplicó**:

| Problema | Detalle |
| --- | --- |
| Inventa un README entero | Pide PostgreSQL, SQLAlchemy, `alembic upgrade head`, un `.env` con `DATABASE_URL` y un repositorio `github.com/yourusername/yourproject`. Nada de eso existe en el proyecto (SQLite sin migraciones). |
| Reescribe los criterios de aceptación | Sustituye AC21.2 a AC21.5 por otros que nadie definió (formato de fecha, formato de monto, categorías, sin eliminados) y pierde el criterio de neutralización, el de ida y vuelta y el del error 400. Aplicarlo habría roto la trazabilidad. |
| Copia el plan aprobado dentro del README | Pegó `01_plan.md` como si fuera documentación de usuario. |
| Contacto `[tu correo electrónico]` | Marcador sin completar. |

### Lo que sí se aprovechó
Solo la idea de documentar `GET /movimientos/exportar` con sus parámetros `desde` y `hasta` en `AAAA-MM-DD`. La documentación la escribió Claude Code en `docs/specs/api.md`, `README.md`, `docs/uso-personal.md` y el AI Development Log.

### Conclusión
Los cuatro agentes locales produjeron un borrador con errores graves. El flujo cumple su función de proceso: la salida de cada agente quedó guardada, Claude Code la evaluó por delegación de la persona y solo entró al repositorio lo que se verificó con pruebas.
