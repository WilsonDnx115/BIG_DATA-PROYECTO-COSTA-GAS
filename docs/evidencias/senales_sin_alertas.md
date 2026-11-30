# Las cinco senales que no escriben alertas, y por que

- **Fecha de la medicion:** 2026-11-29, noche.
- **Procedencia:** `costagas_gold.fact_alerta` en Athena, `src/glue/gold_job.py` y
  `src/signals/catalogo.yaml`. **Costo:** menos de US$ 0.000001.
- **Que es:** el catalogo declara doce senales y `fact_alerta` tiene alertas de siete. Esto dice que
  pasa con las otras cinco, con la causa medida de cada una. No son el mismo caso y el informe no
  debe tratarlas igual.

## Lo que hay en Gold

| Senal | Alertas | Grado de evidencia | Puntaje medio |
|---|---:|---|---:|
| S2 | 17 | alto | 1.118 |
| S3 | 79 | medio | 0.170 |
| S5 | 4 | medio | 14.053 |
| S6 | 584 | alto | 0.643 |
| S10 | 457 | medio | 0.205 |
| S11 | 31 | alto | 1.000 |
| S12 | 99 | alto | 0.806 |
| **Total** | **1 271** | | |

## Las cinco que no aparecen

### S8 · no resoluble por diseno

El catalogo la declara `no_resoluble` y la ventana dice «sin ventana comun»: las compras del circuito
SCOP y las ventas no se solapan en el tiempo, asi que no existe periodo donde se pueda afirmar que una
venta no tiene compra que la respalde. **Es un resultado declarado, no una falta de implementacion.**

### S1 y S4 · implementadas y no conectadas al job

`senales_spark.s1` y `senales_spark.s4` existen en el codigo, pero **ninguna de las dos esta en
`ENTRADAS_SENAL`** (`src/glue/gold_job.py`, lineas 34 a 44), que es el diccionario del que
`senales_calculables` saca la lista de lo que el job calcula. El job declara nueve senales: S2, S3,
S5, S6, S7, S9, S10, S11 y S12.

El catalogo declara las dos como `parcial`, y es coherente con lo que el informe ya dice de S1: de las
nueve ordenes con las dos placas, tres tienen la placa cargada distinta de la facturada; la muestra es
minima y S1 queda como indicio, resuelto documentalmente y no por el job.

### S7 y S9 · omitidas por el bloqueo de calidad del KPI 4

Las dos piden la entrada `unidad_mes`: S7 necesita `("unidad_mes", "unidades")` y S9 necesita
`("unidad_mes",)`. En `modo_evento`, esa entrada **solo se agrega cuando el KPI 4 es publicable**:

> si `estado_calidad_kpi4(...)["publicable"]` es falso, el job registra
> `[evento] KPI 4 bloqueado por calidad Silver`, escribe `fact_unidad_mes` con `soles_comb_por_t`
> nulo y `estado_puntaje = 'calidad_fuente_bloqueada'`, y **no pone `unidad_mes` en `entradas`**.

Como la placa valida no alcanza la meta de 98 % —94.69 % en gastos de flota, 80.1 % y 83.67 % en las
fuentes de unidades y 73.68 % de los kg en ventas por unidad de 2021—, `unidad_mes` no entra y
`senales_calculables` omite S7 y S9 con el motivo «falta unidad_mes».

**Es la consecuencia de una regla del proyecto, no un defecto:** no se publica una metrica de Gold
cuando sus fuentes de Silver incumplen las metas del contrato. Lo que corresponde es declararlo, que
es lo que hace este documento, y no bajar `META_PLACA_VALIDA`.

## Consecuencia para el informe

De las doce senales del catalogo: **siete escriben alertas**, **una es no resoluble por diseno**
(S8), **dos estan resueltas documentalmente y no por el job** (S1 y S4, declaradas `parcial`) y **dos
quedan bloqueadas por la calidad de la placa** (S7 y S9), con el mismo bloqueo que impide publicar el
KPI 4. Cada caso se reporta con su causa; ninguno se presenta como cero medido.

## Como repetir la medicion

```sql
SELECT senal, grado_evidencia, count(*) n, round(avg(puntaje), 3) p
FROM costagas_gold.fact_alerta
GROUP BY 1, 2 ORDER BY 1, 2
```

Y en el repositorio, `ENTRADAS_SENAL` de `src/glue/gold_job.py` frente a las claves de
`src/signals/catalogo.yaml`.
