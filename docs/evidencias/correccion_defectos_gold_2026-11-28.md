# Los dos defectos de Gold, corregidos y comprobados en los datos

- **Fecha:** 2026-11-28
- **Responsable:** Wilson Mirano Ríos (Ingeniería de datos)
- **Procedencia:** corrida `jr_5b9ac1a03fd372b1d5354e56f9941b07438be9d5285054d40e7d343958c84157`
  del job `costagas-gold-conciliacion`, y tres consultas en Athena contra `costagas_gold`,
  workgroup `costagas-wg`, con el perfil `costagas`. Los conteos salen de las consultas que se
  enlazan, no de contar archivos.
- **Cierra** los dos defectos que dejó abiertos [la corrida del 28/11](corrida_gold_2026-11-28.md)
  y que corrigió el commit `2ec71eb`.

## Qué se midió

| Medida | Antes (28/11, 03:45) | Ahora | Consulta |
|---|---:|---:|---|
| Filas de `fact_unidad_mes` | 287 | **287** | `064fd695-6a45-4396-85fb-7f52d4fd5725` |
| Filas de `dim_unidad` | 211 | **221** | la misma |
| Filas huérfanas del hecho | 45 | **0** | [`defecto1_huerfanos_unidad_mes.sql`](../../sql/athena/queries/defecto1_huerfanos_unidad_mes.sql) |
| Unidades huérfanas | 10 | **0** | la misma |
| Rol sin procedencia | — | **0** | [`defecto2_rol_sin_origen.sql`](../../sql/athena/queries/defecto2_rol_sin_origen.sql), `d09b1315-9285-4699-89fd-0868649c4318` |

La dimensión creció en **exactamente 10 placas**, que son las 10 unidades que el hecho nombraba y
ella no conocía. Y el hecho **no creció ni una fila**: el `MERGE` por el grano es idempotente, que
es lo que pide el contrato.

### De dónde sale el rol de cada unidad

| `rol_origen` | `rol` | Unidades |
|---|---|---:|
| `maestro` | reparto | 159 |
| `maestro` | transporte | 24 |
| `movimiento` | reparto | 16 |
| `movimiento` | transporte | 20 |
| nulo | nulo | 2 |

Las 36 unidades con rol deducido del movimiento son las que el maestro no clasifica: su clase y su
uso no nombran el rol, y la fuente en la que aparecen sí lo implica. **Las 2 últimas se quedan sin
rol a propósito**: ni el maestro lo dice ni el movimiento lo implica, así que no son evaluables en
el modelo base. Eso es distinto de elegirles uno.

No hay ninguna unidad con `movimiento_ambiguo`: en esta entrega ninguna placa compró a granel y
vendió por unidad a la vez.

## Un paso que hizo falta y no estaba previsto

La tabla Iceberg `dim_unidad` ya existía con ocho columnas, y `crear_si_no_existe` no toca una
tabla que ya está. El `MERGE` con una columna nueva habría fallado, así que antes de la corrida se
alineó el catálogo con el DDL del repositorio:

```sql
ALTER TABLE costagas_gold.dim_unidad ADD COLUMNS (rol_origen string)
```

Es aditivo y no reescribe datos. **Queda anotado como regla**: cuando un cambio agrega una columna
a una tabla Gold que ya existe, regenerar el DDL no basta; hay que alinear la tabla antes de la
corrida.

## Costo

| Concepto | DPU-segundos | Tarifa | Costo |
|---|---:|---:|---:|
| Corrida útil (`jr_5b9ac1a0…`, 231 s, STANDARD) | 462 | 0.44 | US$ 0.056 |
| Corrida desperdiciada (`jr_393161d2…`, 254 s) | 508 | 0.44 | US$ 0.062 |
| Tres consultas de Athena (3 202 + 3 212 + 424 bytes) | — | 5/TB | US$ 0.000 |

La corrida desperdiciada se explica abajo. Con las dos, el gasto medido del proyecto pasa de
US$ 0.304 (`costos.md`) a **US$ 0.423** de US$ 1.

## Por qué hubo una corrida de más

La primera corrida terminó en `SUCCEEDED` y **no cambió nada**: ejecutó código de la rama
`dev-frank`, que alguien había desplegado a las 18:50, ocho minutos antes y sin pasar por `main`.
El código con la corrección estaba en S3 desde las 18:10 y fue sobrescrito.

Se perdieron US$ 0.062 y media hora. **Regla que el equipo debe sostener: a AWS se despliega solo
desde `main`.** La corrida buena se hizo después de mergear el PR 38 y desplegar una sola vez, con
el trabajo de los dos dentro del mismo paquete.

## Lo que esta corrida no resuelve

- `fact_unidad_mes` sigue con `estado_puntaje = calidad_fuente_bloqueada`: el KPI 4 está bloqueado
  porque `gastos`, `unidades` y `ventas_unidad_mes` no alcanzan `META_PLACA_VALIDA`. Es una
  decisión de equipo, no un defecto de código.
- S7 y S9 siguen sin fuente; S12 no se puntúa hasta el primer `--modo entrenar`.
- Se omitieron 414 filas de `fact_alerta` por `id_alerta` repetido, que el job informa y descarta.
