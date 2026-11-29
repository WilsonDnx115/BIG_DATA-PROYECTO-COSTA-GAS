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

## Corrección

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
