# Cruce S12 y reemplazo de alertas históricas

## Medición base

Antes de normalizar el proveedor, la corrida Glue `jr_d9afdc3e644d8692a24aef7f0abc20ff1bf2140bef9a6bc2a4087ab4bdffd0ea`
dejó 1 796 alertas S12 en `fact_alerta`, con 1 770 `id_alerta` distintos. La consulta Athena
`86515db9-3f52-429a-a32a-0980933a40d8` escaneó 56 790 bytes. Este es el estado anterior al cambio
de llave; las filas no se deben mezclar con el resultado posterior.

## Cruce con proveedor canónico: lo previsto y lo medido

La predicción se hizo con una medición **comunicada de palabra**, sin consulta que la
reprodujera. El reemplazo ya se ejecutó y la corrida `evento` del 29/11/2026 escribió el
resultado real. **No coinciden, y lo medido es mejor**: la canonización del proveedor emparejó
muchas más facturas de las que se esperaba, así que quedan muchos menos huérfanos.

| Clase del cruce | Previsto | **Medido** | Etiqueta S12 |
|---|---:|---:|---:|
| `coincide` | 545 | **525** | 0 |
| `kg_desconocido` | 463 | **457** | nula |
| `kg_distinto` | 21 | **21** | 1 |
| `solo_logistica` | 466 | **37** | 1 |
| `solo_tesoreria` | 121 | **38** | 1 |
| **Filas etiquetadas** | 1 153 | **1 078** | 525 clase 0 / **96** clase 1 |

**Alertas S12 en `fact_alerta`: 99**, no las 608 previstas ni las 1 796 históricas. Medido con
Athena sobre la ventana 2022-02 a 2023-07; no hay ninguna S12 fuera de esa ventana.

### Las 99 alertas sobre 96 facturas

`modelo_factura` tiene **96** filas con `etiqueta_s12 = 1` y `fact_alerta` tiene **99** filas
S12, con 99 `id_alerta` distintos. La diferencia no son alertas huérfanas: se comprobó con un
`LEFT JOIN` que **toda alerta tiene su fila etiquetada**.

Es **una sola factura con cuatro filas**, en cuatro meses seguidos (2022-06, 07, 08 y 09).
`fact_alerta` se particiona por `anio`/`mes` y la llave del `MERGE` los incluye, así que una
factura cuyo cruce cae en varios meses produce una alerta por mes. `deduplicar_facturas`
colapsa por `factura_id`, pero eso ocurre antes de que la fila reciba su mes.

**Queda abierto** si una factura debe dar una alerta o una por mes. Con 1 factura sobre 96 no
cambia ninguna conclusión, pero sí el conteo que se publique: conviene decidirlo y escribirlo
antes del informe, no después.

## Reemplazo: ejecutado el 29/11/2026

Las alertas antiguas usaban la llave sin canonicalizar, asi que el `MERGE` las habria sumado a
las nuevas en vez de reemplazarlas. Se borraron con `DELETE` de Athena sobre la tabla Iceberg,
acotado a `senal = 'S12'` y a la ventana 2022-02 / 2023-07, y se vacio `modelo_factura`, que se
reconstruye entera en cada corrida. Las consultas estan versionadas en
[`sql/athena/analisis/s12_reemplazo_llave_canonica.sql`](../../sql/athena/analisis/s12_reemplazo_llave_canonica.sql),
asi que el procedimiento es reproducible y ya no depende de una cifra comunicada de palabra.

Comprobado despues: **no queda ninguna S12 fuera de la ventana**, y dentro de ella hay 99 filas,
todas `tipo = 'regla'`.

**Lo que esta evidencia todavia no acredita:** el `entrenar` posterior. Al 29/11/2026 por la
tarde seguia en curso, despues de un FAILED, un STOPPED y un TIMEOUT. Mientras no termine, no hay
modelo S12 registrado con comparacion medida, y el detector sigue con `usa_regla = true`.

