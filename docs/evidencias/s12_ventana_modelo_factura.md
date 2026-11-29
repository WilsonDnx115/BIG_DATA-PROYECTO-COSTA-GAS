# Ventana S12 en la tabla de modelado y fecha de emisión de tesorería

Fecha: 2026-11-29. Capa: Gold, `costagas_gold.fact_alerta` y `costagas_gold.modelo_factura`.
Resolución: factura. Ventana del catálogo: feb-2022 a jul-2023 (`src/signals/catalogo.yaml`).
Consultas: [s12_reemplazo_llave_canonica.sql](../../sql/athena/analisis/s12_reemplazo_llave_canonica.sql),
workgroup `costagas-wg`. Todas las cifras son conteos agregados, sin identificadores.

## Defectos corregidos

1. `modelo_factura.construir` llamaba a `cruce_s12` sin la ventana que sí aplica `s12()`. Las
   facturas de logística fuera de la ventana, sin registro de tesorería por falta de cobertura,
   entraban como `solo_logistica` con etiqueta 1. Ahora filtra con `en_ventana("S12")` al final,
   para que la mediana de precio y el plazo de pago sigan usando la historia previa
   (`src/glue/modelo_factura.py`, prueba `test_fuera_de_la_ventana_s12_no_entra_como_anomalia`).
2. `cruce_s12` fechaba las facturas solo de tesorería con la fecha de pago o de vencimiento, y no
   con la de emisión. En Silver `pedidos_proveedor`, 350 de 1 150 filas no tienen ninguna de las
   dos; esas facturas quedaban sin fecha y la ventana las descartaba. La fecha es ahora la de
   logística, luego la de emisión en tesorería, luego pago y vencimiento
   (`src/glue/senales_spark.py`, prueba
   `test_solo_tesoreria_sin_pago_ni_vencimiento_usa_la_fecha_de_emision`).

## Silver `pedidos_proveedor` por año de emisión

| Año de `fecha` | Con pago o vencimiento | Sin pago ni vencimiento |
|---|---:|---:|
| 2021 | 29 | 29 |
| 2022 | 609 | 80 |
| 2023 | 161 | 240 |
| sin fecha | 1 | 1 |

Una fila tiene la fecha de pago o vencimiento en el año 202, error de digitación de la fuente;
queda fuera de la ventana. Dentro de la ventana, por la fecha de emisión, hay 1 041 filas de
tesorería (1 031 llaves distintas; Silver marca 13 filas con `llave_repetida`).

## Reemplazo y corridas

| Paso | `fact_alerta` S12 | `modelo_factura` |
|---|---:|---:|
| Antes (corrida del 28/11, llave sin canonizar) | 1 796 filas, 1 770 ids | 2 606 filas: 1 467 `solo_logistica`, 1 139 `solo_tesoreria` |
| `DELETE` de Iceberg en Athena | 0 | 0 |
| `evento` `jr_785d7329…` con el defecto 2 vivo | 90 | 1 065 |
| `DELETE` de nuevo (cambia la fecha y con ella el `id_alerta`) | 0 | 0 |
| `evento` `jr_ccc3b107…`, 436 DPU-s STANDARD | **99** | **1 078** |

`modelo_factura` tras la última corrida:

| Clase | Filas | Etiqueta |
|---|---:|---:|
| coincide | 525 | 0 |
| kg_distinto | 21 | 1 |
| solo_logistica | 37 | 1 |
| solo_tesoreria | 38 | 1 |
| kg_desconocido | 457 | nula |

621 filas etiquetadas, todas maduras: 525 de clase 0 y 96 de clase 1. Las 1 003 facturas
emparejadas más las 38 solo de tesorería suman las 1 041 filas de tesorería de la ventana.
Cuando las dos fuentes emparejan con kg en ambas, coinciden en 525 de 546 casos con la tolerancia
de 1 kg (`TOL_KG_S12`).

Las alertas S12 son 99 (21 `kg_distinto`, 37 `solo_logistica`, 41 `solo_tesoreria`), todas con
`id_alerta` distinto. Las tres alertas `solo_tesoreria` de más frente a `modelo_factura` son las
llaves repetidas de tesorería: la alerta conserva cada fila y la tabla de modelado deja una por
`factura_id` (`deduplicar_facturas`).
