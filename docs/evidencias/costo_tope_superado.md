# El tope de US$ 1 se supero: medicion del 29/11/2026

- **Fecha de la medicion:** 2026-11-29, 13:30 hora local
- **Autor:** Wilson Mirano Rios
- **Que es:** la suma de **todas** las corridas del job `costagas-gold-conciliacion` que AWS
  reporta con `DPUSeconds`, leida con `aws glue get-job-runs`. No es una estimacion.
- **Costo de medirlo:** US$ 0.00.

## La cifra

| Clase | Corridas | DPUSeconds | Tarifa (US$/DPU-h) | Costo (US$) |
|---|---:|---:|---:|---:|
| STANDARD | — | 6 179 | 0.44 | 0.755211 |
| FLEX | — | 5 796 | 0.29 | 0.466900 |
| **Total Glue** | **29** | **11 975** | — | **1.222111** |

**Actualizacion de la misma tarde:** tras tres corridas mas —un `entrenar` en TIMEOUT, el
`entrenar` que por fin termino y la repeticion de `operacion`— el total son **32 corridas y
US$ 1.4440**, un 44 % sobre el tope.

**El tope del proyecto es US$ 1.00.** Se supero en **US$ 0.222**, un 22 % por encima.

## De donde salio

| Estado | Costo (US$) |
|---|---:|
| SUCCEEDED | 0.6490 |
| FAILED | 0.4272 |
| TIMEOUT | 0.1398 |
| STOPPED | 0.0061 |

**16 de las 29 corridas no terminaron bien, y cuestan US$ 0.573 — el 47 % del gasto.** Casi la
mitad del presupuesto del proyecto se fue en corridas que no produjeron nada.

Solo el **29/11** se gastaron **US$ 0.622**, mas de la mitad del total historico, en 13 corridas.
La mas cara fue un `entrenar` en **TIMEOUT con 1 736 DPUSeconds** (US$ 0.1398): agoto los 15
minutos y no dejo modelo.

## Por que no se vio venir

El seguimiento de costo vivia en `docs/evidencias/costos.md`, que se actualiza **a mano y
despues** de cada corrida. Entre la corrida y la anotacion no hay nada que avise, y el dia que se
lanzaron 13 corridas nadie sumo hasta el final. La cifra que la hoja del titular declaraba esa
misma manana era **US$ 0.604**.

No hubo una decision de gastar de mas: hubo trece decisiones pequenas sin un total a la vista.

## Lo que esto cambia

1. **Ninguna corrida nueva de Glue sin acuerdo del equipo.** Cada `evento` cuesta ~US$ 0.06 y
   cada `entrenar` fallido hasta US$ 0.14.
2. **`fact_operacion` se repitio** el 29/11 con las 99 alertas S12 ya corregidas
   (`jr_0defa5b9…`, FLEX, 346 DPUSeconds, US$ 0.027872): el tramo de facturas ya no arrastra las
   1 796 historicas ([gold_operacion_corrida.md](gold_operacion_corrida.md)).
3. **Se declara en el informe.** La restriccion de costo era parte del diseno, y decir que se
   cumplio seria falso. Lo que corresponde es esta cifra, su causa y lo que se aprendio.

## Lo que se aprendio, que vale para el informe

El riesgo no fue el costo unitario, que estaba bien estimado: **US$ 0.44 por DPU-hora es barato y
una corrida buena cuesta centavos**. El riesgo fue **reintentar sin medir**. Un job con
`MaxRetries = 0` y timeout de 15 minutos protege contra el bucle infinito, pero no contra una
persona relanzando a mano trece veces en un dia.

Lo que habria avisado a tiempo es un control que sume el gasto **antes** de lanzar, no despues de
anotarlo.

## Como repetir la medicion

```bash
aws glue get-job-runs --job-name costagas-gold-conciliacion --max-results 100 \
  --query 'JobRuns[].[StartedOn,Arguments."--modo",JobRunState,ExecutionClass,DPUSeconds]' \
  --output text --profile costagas
```

Luego, por clase: `DPUSeconds x tarifa / 3600`, con 0.44 en STANDARD y 0.29 en FLEX.
