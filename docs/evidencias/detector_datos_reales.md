# Detector sobre datos reales de Gold

**Corte consultado:** 2026-11-29, AWS `us-east-2`, perfil `costagas-titular`, workgroup
`costagas-wg`. Las consultas devuelven únicamente agregados; ninguna devuelve identificadores de
unidad, persona, cliente, placa, RUC o documento.

## Volumen y estados

La tabla Iceberg `costagas_gold.fact_serie` tiene **227 filas**: **156 mensuales** y **71
semanales**. La distribución de estado por granularidad es:

| Granularidad | Estado | Filas | Periodos distintos |
|---|---|---:|---:|
| Mes | No evaluable | 72 | 14 |
| Mes | Rojo | 54 | 10 |
| Mes | Verde | 30 | 10 |
| Semana | No evaluable | 46 | 9 |
| Semana | Rojo | 10 | 4 |
| Semana | Verde | 15 | 5 |

No hay filas ámbar. Al aplicar la regla de la vista `v_semaforo_unidades` y contar solo por
categoría, el resultado es **6 rojas, 18 verdes y 0 ámbar**. El semáforo convierte en verde los
estados distintos de rojo y ámbar, incluidos los no evaluables; por ello la distribución del
semáforo no equivale a la distribución del detector.

## Desvío mensual y umbral

En el intervalo de enero de 2020 a febrero de 2021 hay 14 meses calendario. Diez tienen
observaciones mensuales evaluables (84 observaciones del grupo `reparto`). El mínimo medido es
`|z| = 0.0553088203`; el máximo es `|z| = 52.6200827609`. Para `reparto`, el umbral mensual
calibrado en `gold/_modelos/detector/umbral.json` es `h = 1.1`.

La fórmula implementada es `z = ((valor_real - valor_esperado) / valor_esperado) / sigma`, donde
`sigma = 1.4826 × MAD` del grupo. La comparación se hace con `|z|`; el mínimo está por debajo de
`h`, mientras que la regla de alarma persistente también depende de CUSUM/EWMA. El agregado no
implica por sí solo una alarma.

## Acumulados de la última fila por unidad

La consulta elige una sola fila reciente por unidad, dando prioridad a semana como hace la vista,
y suma los acumulados con signo. Resultados agrupados, sin identificadores:

| Granularidad elegida | Estado | Unidades | Kg acumulados netos | Soles acumulados netos |
|---|---|---:|---:|---:|
| Mes | No evaluable | 6 | 0.00 | 0.00 |
| Mes | Rojo | 2 | 38,724.02 | 81,320.45 |
| Mes | Verde | 1 | -78,187.61 | -164,193.98 |
| Semana | No evaluable | 8 | 0.00 | 0.00 |
| Semana | Rojo | 4 | 19,893.55 | 41,776.45 |
| Semana | Verde | 3 | 0.00 | 0.00 |

Los acumulados tienen signo y se presentan como suma neta de las últimas filas por unidad, no como
volumen total vendido. Las cuatro cifras se reproducen con los SQL de
[`sql/athena/analisis/`](../../sql/athena/analisis/).

## Evidencia de ejecución

| Consulta | Query ID | Estado | Bytes escaneados |
|---|---|---|---:|
| `detector_estados_periodo.sql` | `14997460-c77d-44a4-86cf-6fd352fa8e80` | SUCCEEDED | 4,650 |
| `detector_desvio_minimo_14_meses.sql` | `62382ff4-2850-4b44-bfa1-8cbbc4db82a9` | SUCCEEDED | 6,159 |
| `detector_acumulados_ultima_fila.sql` | `a87694f8-a73a-42b6-ba2b-b46e7152847c` | SUCCEEDED | 10,147 |
| `detector_semaforo_unidades.sql` | `8063de08-441e-47ab-b346-271b873bb340` | SUCCEEDED | 10,452 |

Los SQL filtran las particiones `anio` y `mes`. El primer sondeo de esquema también escaneó 8,648
bytes; se incluye en el costo de Athena, no en las cifras publicadas. La evidencia corresponde a
las instantáneas actuales observadas por Athena en esta sesión.
