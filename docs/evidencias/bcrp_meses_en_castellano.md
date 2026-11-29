# Tipo de cambio del BCRP: cobertura histórica y meses en castellano

Fecha: 2026-11-29. Capa: `landing/externo/bcrp/`. Serie `PD04640PD` (TC sistema bancario SBS,
venta), resolución diaria. Consumidores: interfaz `tc` del WP 0.8 (`src/glue/interfaces.py`, S6 y
`desvio_tc` de `modelo_factura`) y `mercado_mes` (`src/glue/externos_job.py`).

## Hallazgos

1. **Cobertura.** Hasta esta fecha el lago tenía una sola extracción, del 21 al 28 de noviembre
   de 2026 (5 periodos). Las ventanas de S6 (feb-2022 a ago-2023) y de S12 (feb-2022 a jul-2023)
   no tenían tipo de cambio oficial: en la corrida `entrenar` del 2026-11-29 la variable `desvio_tc` quedó nula en todas
   las facturas (cortes de deriva con `n = 0`).
2. **Formato.** La API devuelve la fecha con el mes abreviado en castellano: `03.Ene.22`
   (consulta a `.../PD04640PD/json/2022-01-03/2022-01-04`). El patrón `dd.MMM.yy` de Spark solo
   reconoce las abreviaturas inglesas y dejaba nulos enero, abril, agosto, setiembre y diciembre.

3. **Lectura en Glue.** Con el archivo histórico ya en el lago, la corrida `evento`
   `jr_8c4035d43e08d36e8abfd3d55b788d3e7a7efb449d92d6525552dda28e74f643` registró
   `[modelo_factura] tc: 0 dias, None a None` y el aviso de Spark «The directory
   s3://…/bcrp/fecha_carga=2024-12-31/PD04640PD__2016-01-01__2024-12-31.json was not found».
   La ruta con comodín (`bcrp/*/*.json`) se resolvía al archivo y Spark lo listaba como carpeta:
   la lectura devolvía cero filas sin fallar. Las cinco lecturas externas usaban el mismo
   patrón (BCRP dos veces, GDELT, Facilito y YouTube), y por eso `mercado_mes` quedó vacía.
   Tras esa corrida, `modelo_factura` tenía `desvio_tc` en 0 de 621 facturas etiquetadas y S6
   solo disparaba `tipo_cambio_igual_a_1` (508 alertas).

## Corrección

- `externos_job.lector` lee la carpeta de la fuente con `recursiveFileLookup` y filtra el nombre
  con `pathGlobFilter`; lo usan las cinco lecturas. Pruebas:
  `test_lector_recorre_la_carpeta_sin_comodin_en_la_ruta` y
  `test_ninguna_lectura_externa_usa_comodin_en_la_ruta`.

- `externos_job.fecha_bcrp` interpreta `dd.Mmm.yy` con las abreviaturas castellanas e inglesas
  (`MESES_BCRP`); lo que no tiene esa forma, como `n.d.`, queda nulo y se descarta. La usan
  `interfaces.tipo_cambio` y `externos_job.tipo_cambio_mes`. Prueba:
  `test_fecha_bcrp_entiende_los_meses_en_castellano`.
- Extracción histórica con la Lambda `costagas-extractor-bcrp`, evento
  `{"desde": "2016-01-01", "hasta": "2024-12-31"}`. Archivo:
  `landing/externo/bcrp/fecha_carga=2024-12-31/PD04640PD__2016-01-01__2024-12-31.json`, 103 096 bytes.
  La Lambda nombra la partición con la fecha `hasta` del evento.

## Medición del archivo

| Medida | Valor |
|---|---:|
| Periodos | 2 348 |
| Primero y último | 01.Ene.16 y 31.Dic.24 |
| Periodos `n.d.` (sin publicación) | 102 |
| Periodos con mes Ene, Abr, Ago, Set o Dic | 981 |

Con el patrón anterior, esos 981 periodos (41.8 %) se habrían descartado sin aviso.
Periodos por mes: Ene 199, Feb 182, Mar 201, Abr 191, May 201, Jun 193, Jul 197, Ago 202, Set 192,
Oct 198, Nov 195, Dic 197.

## Permiso de lectura de `landing/externo/` (29/11/2026)

Con el comodín ya corregido, la corrida `evento`
`jr_2309be4469ca4059ce658fe29f8fd755273f9616f75cacd2c9a51670056574d5` falló a los 158 s
(317 DPU-s) con `SparkFileNotFoundException: No such file or directory
's3://…/landing/externo/bcrp/fecha_carga=2026-11-29/PD04640PD__2026-11-22__2026-11-29.json'`, y la
de externos `jr_459aa74086c4c530b1b1e9f0a2a262db7ea7c5d89e5df73321723073e2e0ad25` dejó
`sin_cobertura: [..., 'bcrp']` por la misma causa. Los archivos existían (`aws s3 ls`): el rol
`costagas-glue-role` podía listar el lago completo, pero `s3:GetObject` solo cubría
`bronze/externo/*`, y los extractores escriben en `landing/externo/` (`src/extractores/__init__.py`).
El ejecutor recibía 403 y Spark lo informaba como archivo ausente.

Corrección en `infra/cloudformation/stack.yaml` (`RolGlue`): `s3:GetObject` sobre
`landing/externo/*`. Se desplegó con `deploy.sh --revisar`; el change set solo modificó la
política de `RolGlue` (sin reemplazos) y el stack quedó en `UPDATE_COMPLETE`. En el mismo cambio,
`externos_job.argumentos` acepta `--LAKE_URI`, que es como el stack declara el argumento del job;
antes solo leía `--lake_uri` y en Glue caía en el lago local por defecto. Prueba:
`test_argumentos_acepta_lake_uri_en_mayusculas_como_lo_pasa_el_stack`.

| Corrida (29/11/2026) | Id | Estado | DPU-s | Resultado |
|---|---|---|---:|---|
| `evento` | `jr_d0cb20ab…4e502` | SUCCEEDED | 507 | `[modelo_factura] tc: 2250 dias, 2016-01-04 a 2026-11-26` |
| externos (FLEX) | `jr_1dfe868d…8dca` | SUCCEEDED | 205 | `mercado_mes`: 109 meses (ene-2016 a nov-2026) con tipo de cambio promedio entre 3.217 y 4.111 |

Después de la corrida `evento`, consultas en Athena (`costagas_gold`):

- `modelo_factura`: `desvio_tc` en 921 de 1 078 facturas (máximo 0.750).
- `fact_alerta` S6: 508 `tipo_cambio_igual_a_1` y 76 `tipo_cambio_difiere_del_oficial`, que
  antes no podía dispararse.
- `fact_alerta` S10: 457 filas con 457 `id_alerta` distintos. Antes eran 457 filas con 75 ids; se
  borraron con `DELETE FROM fact_alerta WHERE senal = 'S10'` y la corrida las reescribió con la
  procedencia (`origen`, `hoja`, `fila`) dentro del id.

## Fuentes externas no cubiertas

`mercado_mes` tiene solo el tipo de cambio. Las demás columnas quedan nulas por estas causas,
medidas el 29/11/2026:

| Fuente | Evidencia | Consecuencia |
|---|---|---|
| Facilito (Osinergmin) | `costagas-extractor-facilito` devolvió `HTTP Error 404` para `https://www.facilito.gob.pe/facilito/rest/consulta/precios` (request `76b4d925-6422-4ee0-80da-0c55b030109c`) | sin precio de GLP por mes |
| GDELT 2020 | `landing/externo/gdelt/` no existe; la carga anual son ~35 000 zip y la Lambda tiene 900 s de tiempo máximo | sin conteo de eventos por mes |
| YouTube y resoluciones | `landing/externo/youtube/` y `landing/externo/resoluciones/` no existen | sin temas de LDA |

Ninguna de estas fuentes alimenta S1–S12 ni el modelo de S12; el tipo de cambio, que sí los
alimenta, quedó cubierto de 2016 a 2026.
