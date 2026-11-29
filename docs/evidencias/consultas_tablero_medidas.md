# Las consultas del tablero, corridas y medidas en Athena

- **Fecha:** 2026-11-28
- **Responsable:** Wilson Mirano Ríos (Ingeniería de datos)
- **Procedencia:** las cuatro consultas de [`sql/athena/tablero/`](../../sql/athena/tablero),
  corridas en el workgroup `costagas-wg` con el perfil `costagas` y las variables de Grafana
  reemplazadas por `anio = 2020`, `mes = 12`, `producto = '__all'`, `rol = '__all'` y
  `umbral_kpi1 = 0.02`.
- **Responde al** requisito del [README del tablero](../../dashboards/grafana/README.md): «antes de
  subir una página, cada consulta se prueba en Athena y se anota el dato escaneado».

Hasta hoy **ninguna página se había probado contra Athena**. Se creía que hacía falta que el
titular aplicara la política de gobierno; resultó que el perfil de ingeniería de datos sí puede
consultar, así que la medición se pudo hacer sin esperar a nadie. Lo que sigue bloqueado para el
perfil de gobierno es otra cosa y no cambia.

## Resultado

| Consulta | Página | Estado | Escaneado |
|---|---|---|---:|
| `balance_unidades.sql` | 02 Balance y unidades (B04) | **SUCCEEDED** | 12 632 B |
| `bandeja.sql` | 03 Bandeja de alertas (B05) | **SUCCEEDED** | 1 485 B |
| `semaforo.sql` | 05 Semáforo de unidades (B07) | **SUCCEEDED** | 16 671 B |
| `resumen.sql` | 01 Resumen (B03) | **FAILED** | 0 B |

`QueryExecutionId`: `d7f4a173-e0b8-49c8-b582-7aad8980b563`,
`aef87b67-6610-46ca-ba4e-5427c509e041`, `a7e8a4c9-06df-4937-b649-fda9d93c6f5d` y
`3f703093-c538-4314-a344-bb143c437adf`.

**El costo está muy por debajo del objetivo.** Las tres que corren escanean 30 788 bytes entre las
tres; el objetivo del README es menos de 1 GB por consulta y el mínimo facturable de Athena son
10 MB. A US$ 5 por TB, las tres juntas redondean a **US$ 0.000**. El filtro por `anio` y `mes`
funciona: la poda de particiones está haciendo su trabajo.

## La que falla, y por qué

```
COLUMN_NOT_FOUND: line 151:27: Column 'dimension' cannot be resolved
```

`resumen.sql` lee `calidad_silver` esperando una forma **larga** —una fila por tabla y dimensión,
con las columnas `tabla, dimension, valor, meta, cumple, fecha_control`— y la tabla real tiene
forma **ancha**: una fila por tabla y corrida, con una columna por dimensión (`completitud`,
`unicidad`, `placa_valida`, `kg_con_placa_valida`, `kg_positivo`, `scop_presente`,
`fecha_valida`, `documento_presente`, `mes_reconocido`, `entidad_id_presente`), más
`metas_incumplidas` y `cumple`.

No es un error de tipeo: la consulta se escribió contra una interfaz que se describió pero nunca
se materializó, y el propio archivo lo dice («Pendiente de confirmar: esas vistas aún no están en
el repositorio»). La fuente de verdad es el contrato de la tabla
([DDL](../../sql/athena/ddl/gold_calidad_silver.sql)), así que **lo que se corrige es la consulta,
no la tabla**.

Hay dos formas de arreglarlo y la decisión es de quien mantiene la página (B03):

1. Desdoblar las columnas en la propia consulta con un `UNPIVOT` o una unión de `SELECT`, y tomar
   las metas de `metas_incumplidas`.
2. Publicar una vista `v_calidad_silver` con la forma larga y que la página la lea. Añade una
   vista que mantener, pero deja la consulta del tablero simple.

Las otras cinco vistas que usa la página —`v_kpi_1` a `v_kpi_5`— **sí existen y responden**: el
bloque de KPI no es el problema.

## Qué queda para Grafana

Medir las consultas era lo único que se podía adelantar sin la cuenta. Sigue faltando, y es del
titular: crear la cuenta de Grafana Cloud, crear la clave de acceso de `svc-dashboard` —que existe
en la cuenta y **no tiene clave**— y configurar el origen de datos de Athena. Hasta entonces los
cuatro JSON del repositorio no se pueden importar a ninguna parte.

---

## Segunda medición: las dos consultas que cambiaron después (28/11/2026)

Bruno reescribió `resumen.sql` (BR03, etiquetas del KPI 1) y `revision_ciega.sql` (BR09, que pasa
a leer la vista `v_revision_ciega`) después de la medición de arriba, así que esas dos filas
quedaron viejas. Se volvieron a correr sobre `main` ya fusionado (`75bafc1`), en el workgroup
`costagas-wg`, con `anio = 2020`, `mes = 12`, `producto = '__all'`, `rol = '__all'` y
`umbral_kpi1 = 0.02`.

Antes hubo que **desplegar las nueve vistas**, porque `v_revision_ciega` no existía en Athena:
`python -m sql.athena.crear_tablas --solo vistas`, las nueve en `SUCCEEDED`; la de
`v_revision_ciega` es `5239e226-da01-4983-a4f6-4b58af8c0c03`. Un `CREATE OR REPLACE VIEW` no
escanea datos: US$ 0.00.

| Consulta | Estado | QueryExecutionId | Escaneado | Tiempo |
|---|---|---|---|---|
| `resumen.sql` (BR03) | SUCCEEDED | `c419dcab-540b-46b6-a34e-903ade76cab5` | 7 244 B | 2 991 ms |
| `revision_ciega.sql` (BR09) | SUCCEEDED | `69b98327-fea8-4c3a-b880-9eb43f34d72e` | 1 295 B | 1 086 ms |

**La revisión ciega es ciega.** Las columnas que devuelve `revision_ciega.sql` son `id_alerta`,
`senal`, `tipo`, `resolucion`, `fecha`, `unidad_id`, `rol`, `factura_id`, `codigo_scop`, `kg`,
`motivo`, `fuentes`, `semana_revision`, `anio` y `mes`: **no vienen `puntaje`, `probabilidad` ni
`grado_evidencia`**, que es lo que pide el protocolo. Lo comprueba también
`tests/test_tablero_paginas.py`.

`resumen.sql` ya devuelve el bloque de calidad en forma larga (`tabla`, `dimension`, `valor`,
`meta`, `cumple`, `fecha_control`) junto con los cinco KPI y las etiquetas de merma y de stock: el
`COLUMN_NOT_FOUND` de la primera medición está resuelto.

**Costo:** las dos consultas juntas escanearon 8 539 B. Athena cobra un mínimo de 10 MB por
consulta, así que son US$ 0.0001 en total.

**Lo que esto no acredita:** que el tablero se vea. Las consultas responden; importar las seis
páginas sigue esperando la cuenta de Grafana Cloud del titular.
