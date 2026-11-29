# Tabla 3.10 · Optimizaciones medidas con corridas reales (29/11/2026)

Dos fuentes, ninguna corrida nueva de Glue:

1. **Planes físicos de Spark** del event log de la corrida `evento`
   `jr_d0cb20ab7968cf94b710e592a434380025e5bcfb26e15f30d02cbae130c4e502` (29/11/2026 13:05, STANDARD,
   G.1X × 2), guardado por Glue en `s3://costagas-trujillo-lake-upao-g4-2026/sparkui/spark-application-1795975558987`
   (110.5 MiB). Se leyeron los eventos `SparkListenerSQLExecutionStart` (plan físico de cada
   ejecución SQL) y `SparkListenerTaskEnd` (tiempo de cada tarea).
2. **Bytes escaneados en Athena** (workgroup `costagas-wg`, base `costagas_gold`), que Athena
   informa por consulta en `Statistics.DataScannedInBytes`. Costo: el mínimo facturable de 10 MB
   por consulta, US$ 0.00005 cada una.

## 1. Planes físicos de la corrida `evento`

La corrida ejecutó 43 consultas SQL de Spark.

| Optimización | Qué muestra el plan | Medida |
|---|---|---|
| Broadcast join | `BroadcastHashJoin ... BuildRight` contra las dimensiones y tablas pequeñas: `placa_norm` (maestro de unidades), `unidad_id`, `(anio, mes)`, `fecha` (tipo de cambio), `articulo_codigo` | 18 de 43 ejecuciones usan `BroadcastHashJoin`; 17 usan `SortMergeJoin` para los cruces entre tablas grandes |
| Predicate pushdown | `PushedFilters` no vacío en el `FileScan parquet` de Silver, p. ej. `[IsNotNull(kg), Not(EqualTo(kg,0.0))]` y `[IsNotNull(es_glp), EqualTo(es_glp,true), ...]`; en Iceberg, `BatchScan ... [filters=id_alerta IS NOT NULL ...]` | 19 de 43 ejecuciones bajan al menos un filtro a la lectura |
| Ejecución adaptativa (AQE) y data skew | `AQEShuffleRead coalesced` en las etapas posteriores al shuffle; ninguna etapa activó la división por skew (`skew` no aparece en ningún plan) | De 85 etapas con 4 tareas o más (903 tareas en total), la tarea más lenta tardó 3.4 veces la mediana en la peor etapa (819 ms frente a 244 ms) |
| MapReduce en cuatro etapas | `partial_sum` (combiner), `Exchange hashpartitioning` (shuffle) y `HashAggregate` final | ver `escalabilidad.md`: las cuatro etapas en los seis planes de `--modo escala` |

## 2. Athena sobre Gold

| Técnica | Consulta | Bytes escaneados |
|---|---|---:|
| Partition pruning | `SELECT count(*), sum(kg) FROM fact_alerta` (1 271 filas) | 12 255 |
| | `... WHERE anio = 2020` (423 filas) | 1 203 (9.8 %) |
| | `... WHERE anio = 2020 AND mes = 5` (406 filas) | 883 (7.2 %) |
| Column pruning | `SELECT count(*), sum(kg) FROM modelo_factura` (1 columna) | 4 952 |
| | `SELECT count(*), sum(kg), sum(usd_kg_vs_mediana), sum(desvio_tc) FROM modelo_factura` (3 columnas) | 19 077 |
| Predicate pushdown (estadísticas min/max de Parquet) | `SELECT count(*), sum(kg) FROM modelo_factura WHERE kg > 30000` | 0 |

`fact_alerta` está particionada por `anio` y `mes`; con el filtro, Athena solo abre los
directorios de esa partición. La consulta con `kg > 30000` no leyó ningún bloque: el máximo de
`kg` guardado en los metadatos de cada archivo Parquet está por debajo del umbral, así que todos
se descartan sin abrirse.

## 3. Caché de la tabla de modelado

Medida con dos corridas `entrenar` sobre la misma entrada (ver
[s12_primer_entrenamiento.md](s12_primer_entrenamiento.md)): sin caché, `jr_e10ec121…` agotó los
900 s (1 739 DPU-s); con `cache()` y un solo `count()`, `jr_c54db298…` terminó en 385 s (669 DPU-s).

## 4. Bloques de ≈ 128 MB en GDELT

Los 32 551 archivos de 15 minutos de GDELT 2020 (≈ 95 KB comprimidos cada uno) se cargaron como
145 bloques gzip de ≈ 128 MB sin comprimir, y Spark los leyó con 28 tareas en 96.7 s
([gdelt_2020.md](gdelt_2020.md)). Leídos tal cual, serían 32 551 archivos y una tarea por archivo.

## No cubierto

| Fila de la Tabla 3.10 | Causa |
|---|---|
| Marcadores de trabajo de Glue | no hay una corrida sin marcador sobre la misma entrada para comparar; repetirla cuesta una corrida de Glue |

## Cómo repetir

```bash
aws s3 cp s3://costagas-trujillo-lake-upao-g4-2026/sparkui/spark-application-1795975558987 evento.log
# cada línea es un evento JSON; physicalPlanDescription trae el plan de cada ejecución SQL
grep -c BroadcastHashJoin evento.log
```
