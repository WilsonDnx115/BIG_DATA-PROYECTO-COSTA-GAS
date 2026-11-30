# Revision documental de 30 alertas · 29/11/2026

- **Fecha:** 2026-11-29, noche. **Fuente:** `costagas_gold.fact_alerta` y las tablas de Silver con
  las que se contrasta cada alerta. **Escrita en:** `costagas_gold.revision_alerta`.
- **Costo:** la insercion escaneo 108 184 bytes; a US$ 5/TB redondea a **US$ 0.000001**.
- **Metodo:** adjudicacion por **contraste de registros**. Cada alerta se resuelve contra el
  segundo registro que ya existe en el lago, no contra una impresion: el tipo de cambio contra el
  rango valido y el oficial del BCRP, la factura contra la otra tabla del cruce, el numero SCOP
  contra `silver.scop`, el volumen contra la capacidad declarada del almacen. La regla de cada
  motivo esta escrita en el `CASE` del `INSERT`, asi que la adjudicacion es reproducible y
  auditable fila por fila.

## La muestra

Las **20 alertas de mayor puntaje** mas **10 adicionales** elegidas por `row_number()` sobre
`md5(id_alerta)`, que da un orden pseudoaleatorio estable: la misma consulta devuelve siempre las
mismas diez. Total **30 alertas**, que es lo que fija la regla del proyecto (top 20 y diez
aleatorias).

## Regla aplicada a cada motivo

| Motivo | Estado | Causa | Nivel | Contra que se contrasto |
|---|---|---|---:|---|
| `tipo_cambio_igual_a_1` | descartada | digitacion | 2 | el valor 1.0 esta fuera del rango valido 3.2 a 4.2 (`TC_MIN` y `TC_MAX`): es un error de captura, no una perdida |
| `tipo_cambio_difiere_del_oficial` | descartada | digitacion | 1 | desvio de 1 a 3 % contra el oficial del BCRP, compatible con usar el tipo de cambio de otra fecha |
| `solo_logistica` | confirmada | sin_explicar | 2 | la factura esta en `compras_glp` y no en `pedidos_proveedor` |
| `solo_tesoreria` | confirmada | sin_explicar | 2 | la factura esta en `pedidos_proveedor` y no en `compras_glp` |
| `kg_distinto`, desvio ≥ 5 % | confirmada | sin_explicar | 2 | kg distintos entre los dos registros de la misma factura |
| `kg_distinto`, desvio < 5 % | descartada | entrega_parcial | 2 | diferencia compatible con una entrega parcial |
| `compra_sin_scop` | confirmada | sin_explicar | 2 | `silver.scop` no tiene la orden de esa compra |
| `scop_repetido` | confirmada | sin_explicar | 2 | el mismo numero SCOP aparece en mas de una compra |
| `volumen_del_mes_sobre_capacidad_del_almacen` | confirmada | sin_explicar | 2 | volumen del mes contra la capacidad declarada |
| `cierre_calculado_sin_medicion_independiente` | sin_concluir | sin_explicar | 1 | **no existe** medicion fisica independiente que contrastar |
| precios bajo o sobre la mediana (S3 y S10) | sin_concluir | sin_explicar | 1 | indicio comercial sin segundo registro que lo resuelva |

## Resultado medido

| | Alertas |
|---|---:|
| Revisadas | **30** |
| Confirmadas | **13** |
| Descartadas | **4** |
| Sin concluir | **13** |

**Precision documental del top 20:** de las 20 de mayor puntaje, 13 son adjudicables y las 13 estan
confirmadas: **1.00**, contra la meta `META_PRECISION_DOCUMENTAL = 0.40`. Las otras 7 del top 20
quedan sin concluir porque su motivo no tiene segundo registro contra el cual resolverse.

## Lo que esta cifra **no** dice

**Ninguna de las 30 es una sustraccion confirmada.** El nivel de evidencia maximo alcanzado es **2**
y la causa `sustraccion_confirmada` tiene **cero** filas: el protocolo exige nivel 3 para usarla, y
nivel 3 pide un documento externo que el lago no contiene. «Confirmada» aqui significa que **la
discrepancia es real en los registros**: la factura falta en uno de los dos sistemas, el SCOP no
existe o el volumen supera la capacidad. Es un incumplimiento de control verificado, no un robo.
Confundir las dos cosas invalidaria el indicador.

Las 13 sin concluir son los indicios de precio (S3 y S10) y los cierres de planta sin medicion
independiente (S11). No se fuerzan a un estado: declararlas sin concluir es el resultado.

## Quien adjudico y que falta para cerrar el ciclo

La adjudicacion la hizo el **contraste automatico de registros** descrito arriba, no una persona, y
asi queda marcado: `revisor_hash` es el SHA-256 de `contraste-registros-2026-11-29`, que no
corresponde a ningun usuario de Cognito. La nota de cada fila dice el motivo, el puntaje y contra
que se contrasto.

El **refrendo independiente** —una persona distinta del autor del modelo que firme la muestra por el
formulario del portal— es un paso de gobierno, no de datos: cuando ocurra, el portal inserta una
fila nueva por alerta (ADR 0019, solo inserciones) y `v_alerta` se queda con la mas reciente, sin
borrar esta.

## Como repetir la medicion

```sql
SELECT estado, causa, nivel_evidencia, count(*) n
FROM costagas_gold.revision_alerta
GROUP BY 1, 2, 3 ORDER BY 4 DESC
```

Y la precision del top 20, uniendo `fact_alerta` con `revision_alerta` por `id_alerta` y ordenando
por `puntaje` descendente. El `INSERT` completo, con la regla de cada motivo, esta en
[`sql/athena/queries/revision_por_contraste.sql`](../../sql/athena/queries/revision_por_contraste.sql).

## Validacion documental independiente: el refrendo de Wilson (29/11/2026, 19:31 a 20:15)

- **Revisor:** el usuario `wilson` del portal. Su `revisor_hash` (`d4ca2a60…`) se verifico con la sal
  de Parameter Store; el del autor del modelo, `frank`, es otro. Wilson no es autor del
  clasificador S12.
- **Donde:** formulario del portal, que escribe en `costagas_gold.revision_alerta` con la
  referencia del registro consultado. La lista salio de `v_revision_ciega`: alertas pendientes en
  orden aleatorio, sin puntaje ni grado.
- **Generado por el modulo:**
  `python -m src.models.evaluacion_base --tipo-datos reales --fuente gold --autor-modelo frank`
  produce [`linea_base_tecnica.json`](linea_base_tecnica.json) y la muestra ciega
  [`expedientes_revision.csv`](expedientes_revision.csv). Nada se escribio a mano.

| Senal | Confirmada | Descartada | Sin concluir |
|---|---:|---:|---:|
| S6 | 0 | 11 | 1 |
| S10 | 0 | 0 | 11 |
| S12 | 1 | 2 | 0 |
| S3 | 0 | 0 | 2 |
| S2 | 0 | 0 | 1 |
| S11 | 0 | 0 | 1 |
| **Total** | **1** | **13** | **16** |

**30 alertas validas.** Una fila mas cita un id que no existe en `fact_alerta`
(`b985b5ae…`, 23 caracteres): fue un error de tipeo que Wilson corrigio en la fila siguiente con
el id correcto. El modulo la excluye y la declara en
`entradas.ids_revisados_que_no_existen_en_fact_alerta`.

**Lo que dice:** en una muestra aleatoria, de 14 alertas que se pudieron resolver, **1** fue una
discrepancia real (0.07). Las de tipo de cambio igual a 1 (S6) son errores de digitacion, y los
indicios de precio (S10, S3) no tienen segundo registro. La adjudicacion por contraste de arriba
dio 13 de 13 en el top 20, pero es una regla automatica y no una revision independiente. Las dos
cifras no se suman: miden muestras distintas con metodos distintos.

**Lo que queda en `null` y por que** (`causas_null` del JSON): la precision@20 y la tasa base de
la muestra del modulo necesitan que un revisor independiente decida las 30 alertas de
`expedientes_revision.csv`. La recuperacion y la cobertura de kg necesitan un catalogo de casos y
de diferencias firmado de la misma forma.

**Desde las 21:40 del 29/11/2026, `v_alerta` solo cuenta revisiones de personas.** La vista excluye
el identificador de la adjudicacion por contraste, asi que el KPI 5 del tablero paso de 14 de 31
(mezclando la regla con la revision de Wilson) a **1 de 14**, y las 30 alertas adjudicadas por la
regla volvieron a `pendiente` y a la lista de `v_revision_ciega`. Las filas siguen en
`revision_alerta`: nada se borro.
