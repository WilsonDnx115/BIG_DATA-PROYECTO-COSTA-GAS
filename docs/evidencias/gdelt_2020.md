# GDELT 2020 completo: carga, punto de quiebre de Lambda y MapReduce en Glue (29/11/2026)

Fuente: archivos `export` de GDELT 2.0 (eventos cada 15 minutos), públicos y sin clave. Datos
de contexto a nivel de país y mes; no señalan personas ni vehículos.

## 1. Volumen medido

| Medida | Valor | Cómo se obtuvo |
|---|---:|---|
| Archivos `export` de 2020 en el índice | 32 551 | `masterfilelist.txt` de GDELT, líneas `2020*.export.CSV.zip` |
| Tamaño comprimido según el índice | 3.08 GB | suma de la primera columna del índice |
| Archivos que GDELT ya no sirve | 1 (`20201214121500.export.CSV.zip`, HTTP 404) | registro de la Lambda |
| Tamaño sin comprimir | 18 431.7 MB | suma de los 12 registros `[gdelt] … MB sin comprimir` |
| Bloques gzip escritos en `landing/externo/gdelt/` | 145, 3.04 GB | `aws s3 ls --recursive --summarize` |
| Filas leídas por Spark | 45 196 684 | etapa 0 del event log de Glue (abajo) |

## 2. Carga: una Lambda por mes

`costagas-extractor-gdelt` (2 048 MB, 900 s) con el evento `{"anio": 2020, "mes": m, "hilos": 16}`,
doce invocaciones en paralelo. Cada una baja los zip del mes con 16 hilos, los descomprime en
memoria, los concatena en bloques de ≈ 128 MB sin comprimir y escribe cada bloque en gzip. El zip
no se guarda.

| Mes (archivos) | MB sin comprimir | Bloques | Segundos | Memoria máxima |
|---|---:|---:|---:|---:|
| Rango de los 12 meses | 982.4 a 1 910.4 | 8 a 15 | 36.7 a 77.7 | 830 a 1 538 MB |
| Total | 18 431.7 | 145 | — | — |

Ningún mes pasó de 80 s ni de 1 538 MB, dentro de la capa gratuita de Lambda.

## 3. Punto de quiebre: una sola Lambda con el año completo

Evento `{"anio": 2020, "medir": true}`: la misma función recorre los 32 551 archivos en orden, sin
hilos y sin escribir, e imprime el avance cada 500.

| Archivos | MB sin comprimir | Segundos |
|---:|---:|---:|
| 1 000 | 630.6 | 196.8 |
| 3 000 | 1 929.1 | 529.4 |
| 5 000 | 3 223.6 | 862.3 |
| — | — | 900.0: `Status: timeout` |

Una sola función procesa unos 5.8 archivos por segundo y agota sus 900 s con el 15.4 % del año
(5 000 de 32 551, 3.2 de 18.4 GB). La memoria no fue el límite (376 MB usados de 2 048): el
límite es el tiempo. A ese ritmo el año completo pediría unos 5 600 s, más de seis veces el
máximo de Lambda. Por eso la carga se reparte en una función por mes y el conteo va a Spark.

## 4. Conteo con el patrón MapReduce en Glue

Job `costagas-externos`, corrida `jr_383a35c071f7c6a3d69288bc17593834aab7e6b0972240c3fb9fec377f8bd19c`,
FLEX, G.1X × 5, `--medir_mapreduce si`: SUCCEEDED en 242 s, 896 DPU-s (US$ 0.072178). Tiempos de
las etapas tomados del event log de Spark
(`sparkui/spark-application-1795980539489`):

| Paso | Tareas | Segundos | Detalle |
|---|---:|---:|---|
| Lectura de los 145 bloques gzip (5 columnas a caché) | 28 | 96.7 | 3.04 GB leídos, 45 196 684 filas |
| Conteo con DataFrames (Spark SQL: map, combiner, shuffle y reduce) | 28 | 4.03 | sobre la caché |
| El mismo conteo con RDD (`flatMap` + `reduceByKey` en Python) | 28 | 39.9 | sobre la caché |
| Totales | — | — | 52 597 eventos con acción en Perú, iguales por las dos vías; 379 grupos año-mes-código |

Con los datos ya en memoria, la vía RDD tardó 9.9 veces lo que DataFrames: cada una de las 45
millones de filas cruza el intérprete de Python, mientras Catalyst y Tungsten resuelven el mismo
plan en la JVM.

Los 32 551 archivos de 15 minutos quedaron en 145 bloques y Spark los leyó con 28 tareas. Leídos
tal cual, serían 32 551 tareas de lectura de unos 95 KB comprimidos cada una.

Una primera corrida (`jr_d4ae6727…`, 328 DPU-s, US$ 0.026422) no leyó nada: un despliegue del
stack desde `main` a las 18:47 UTC, anterior a la fusión del PR #61, había devuelto el rol de Glue
a la política sin `landing/externo/*`. Se volvió a desplegar el change set de `RolGlue` y la
corrida siguiente leyó todo.

La medida `segundos_lectura` que imprimió esa corrida (1.81 s) no es la lectura: la llamada a
`eventos.rdd` disparó la carga de la caché antes del cronómetro. La lectura es la etapa 0 del event
log (96.7 s), y el código ya mide el `count()` antes de pedir el RDD.

## 5. Resultado en Gold

- `gold/mr/gdelt_eventos/` (Parquet particionado por `anio` y `mes`).
- `mercado_mes`: después de la corrida, 30 meses con eventos de GDELT. GDELT 2020 trae eventos
  fechados fuera del año: 51 501 en 2020, 496 en 2019 (publicados tarde), 21 en 2010 y 579 con
  fecha 1920, que es una fecha anómala de la fuente. Las 6 filas anteriores a 2016 quedaban fuera
  del alcance 2016-2024 y se borraron con `DELETE FROM mercado_mes WHERE anio < 2016` (Athena,
  Iceberg); el mapa de GDELT filtra ahora por `config.ANIO_INI` y `config.ANIO_FIN`
  (`test_el_mapa_de_gdelt_se_limita_al_alcance_del_proyecto`).
- Estado final de `mercado_mes`: 109 meses (ene-2016 a nov-2026), los 109 con tipo de cambio y 24
  con eventos de GDELT (2019 y 2020), 51 997 eventos.

Consulta: `SELECT count(*), count(n_eventos_gdelt), sum(n_eventos_gdelt), count(tipo_cambio_promedio)
FROM mercado_mes`.

## 6. Retención

Los bloques de `landing/externo/gdelt/` (3.04 GB) se borran después del filtrado, como manda el
diseño; lo que queda es el conteo en Gold.
