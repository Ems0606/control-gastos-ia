# Spec: Modelo de datos

Base de datos SQLite. Montos en centavos (enteros). Todas las tablas con datos de usuario llevan `usuario_id`.

```mermaid
erDiagram
    USUARIO ||--o{ CUENTA : tiene
    USUARIO ||--o{ CATEGORIA : define
    USUARIO ||--o{ MOVIMIENTO : registra
    USUARIO ||--o{ PRESUPUESTO : fija
    USUARIO ||--o{ SESION : abre
    CUENTA ||--o{ MOVIMIENTO : contiene
    CATEGORIA ||--o{ MOVIMIENTO : clasifica
    CATEGORIA ||--o{ PRESUPUESTO : limita
    CATEGORIA ||--o{ REGLA : "apunta a"
    MOVIMIENTO ||--o{ REEMBOLSO : recibe
    MOVIMIENTO ||--o{ ALERTA : genera
    MOVIMIENTO ||--o{ CORRECCION : "se corrige con"

    USUARIO { int id PK
      text correo UK
      text hash_contrasena
      text moneda }
    SESION { text token PK
      int usuario_id FK
      text creada }
    CUENTA { int id PK
      int usuario_id FK
      text nombre
      text tipo
      int saldo_inicial }
    CATEGORIA { int id PK
      int usuario_id FK
      text nombre
      int padre_id FK
      text tipo }
    MOVIMIENTO { int id PK
      int usuario_id FK
      int cuenta_id FK
      int categoria_id FK
      text fecha
      int monto
      text tipo
      text nota
      text descripcion
      int grupo_transferencia
      text huella UK
      int mi_parte_pct
      int reembolsable
      text origen_categoria
      real confianza
      int requiere_revision
      int eliminado }
    REEMBOLSO { int id PK
      int movimiento_id FK
      int cuenta_id FK
      int monto
      text fecha }
    PRESUPUESTO { int id PK
      int usuario_id FK
      int categoria_id FK
      text mes
      int limite }
    REGLA { int id PK
      int usuario_id FK
      text palabra_clave
      int categoria_id FK
      text origen }
    CORRECCION { int id PK
      int movimiento_id FK
      int categoria_anterior
      int categoria_nueva
      text fecha }
    ALERTA { int id PK
      int usuario_id FK
      int movimiento_id FK
      text tipo
      text motivo
      real puntaje
      text estado }
```

## Restricciones importantes

- `MOVIMIENTO.huella` es única por usuario (evita duplicados en la importación, RN-42).
- `MOVIMIENTO.tipo` ∈ {`gasto`, `ingreso`, `transferencia_salida`, `transferencia_entrada`}.
- `MOVIMIENTO.mi_parte_pct` ∈ [0, 100], por defecto 100.
- `CUENTA.tipo` ∈ {`efectivo`, `debito`, `ahorro`, `credito`}.
- `PRESUPUESTO` es único por (`usuario_id`, `categoria_id`, `mes`).
- `REEMBOLSO.monto` ≤ lo que falta por cobrar del gasto (se valida en el servicio).
- La eliminación es lógica (`eliminado = 1`).
