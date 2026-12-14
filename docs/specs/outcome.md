# Spec: Outcome (resultado esperado)

Versión 1.0 · Proyecto final, Tópicos Especiales II (UTP, 1GS-241)

## Problema

- Registrar cada gasto a mano es tedioso y se abandona.
- Aun registrados, clasificar y analizar los gastos toma tiempo, y los cobros raros o duplicados pasan sin detectarse.
- Con varias cuentas (efectivo, tarjetas de crédito, ahorros) es fácil perder el hilo de los saldos, de lo que se debe pagar a la tarjeta y de lo que otros deben reembolsar.
- Los gastos compartidos distorsionan el presupuesto personal si se cuentan completos.
- Del lado del desarrollo, construir una aplicación así de punta a punta es lento, y acelerarlo con IA sin control baja la calidad.

## Resultado para la persona usuaria

1. **Registrar sin esfuerzo:** formulario, una frase ("almuerzo 8.50") o importar un archivo.
2. **Ver los gastos ya clasificados** por categoría, con confianza visible y corrección manual.
3. **Tener las cuentas bien:** saldos de efectivo, débito, ahorro y tarjetas de crédito, con transferencias entre cuentas y pago de tarjeta.
4. **Presupuestar con justicia:** los gastos compartidos solo cuentan en la parte propia, y los reembolsos pendientes se ven como "por cobrar".
5. **Entender sus hábitos** con vista semanal y mensual, gráficos y un resumen con consejos.
6. **Recibir alertas** ante un gasto inusual o duplicado.
7. **Preguntar en lenguaje natural:** "¿cuánto gasté en transporte el mes pasado?".
8. **Usarlo en el celular** como app web instalable (PWA).

## Resultado para el proceso de desarrollo

Demostrar que un flujo de agentes de IA con roles (Planificador, Implementador, Revisor, Documentador) cubre el ciclo completo (requisitos, diseño, código, pruebas, revisión y documentación) sin perder calidad, gracias a:

- especificación aprobada antes de codificar,
- ramas, issues y Pull Requests con CI,
- pruebas automatizadas,
- aprobación humana entre etapas,
- un AI Development Log con respuestas incorrectas y cambios rechazados.

## Indicadores de éxito

| Indicador | Qué mide | Cómo se calcula |
| --- | --- | --- |
| Precisión de la categorización | % de gastos bien clasificados | Contra un conjunto sintético etiquetado a mano (`tests/data/etiquetados.csv`) |
| Cobertura de pruebas | % del código cubierto | `pytest --cov` |
| Tiempo de desarrollo | Tiempo con IA frente al estimado sin IA | Tabla del AI Development Log |
| Intervenciones humanas | Respuestas de la IA corregidas o rechazadas | Conteo en el AI Development Log |
| Historias completadas | Terminadas y validadas frente a planificadas | Issues cerrados / issues planificados |
| Detección de anomalías | Alertas correctas sobre casos sembrados | Datos sintéticos con casos conocidos |

## Alcance

### Incluye

- Usuarios y acceso: registro, inicio de sesión y preferencias básicas (moneda).
- Cuentas (efectivo, débito, ahorro, tarjeta de crédito) y transferencias.
- Registro de gastos e ingresos: formulario, frase rápida y gestión (editar, eliminar, buscar).
- Importación de archivo evitando duplicados y con defensa ante instrucciones ocultas en el texto.
- Categorización con IA: reglas primero, IA para lo que no reconoce, corrección manual.
- Gastos compartidos y reembolsos.
- Presupuestos mensuales por categoría con aviso.
- Panel de gráficos con vista semanal y mensual.
- Detección de anomalías con IA.
- Asistente de consulta en lenguaje natural.
- Resumen periódico con consejos.
- App web instalable en el celular (PWA).

### No incluye

- Conexión directa con bancos.
- Pagos.
- Roles complejos de usuario.
- Despliegue a producción (la entrega es un artefacto de CI).
- Lectura de recibos con fotos (OCR) y conversión entre monedas.
- Datos reales en el repositorio: todo el material versionado es sintético.

---

Versión 1.0 aprobada: fecha 2026-12-13; aprobador(es) Emily Cordoba
