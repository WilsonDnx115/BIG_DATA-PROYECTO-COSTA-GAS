# Costos medidos

## Corridas del job `costagas-gold-conciliacion`

Fuente: `aws glue get-job-runs`, región `us-east-2`. El subtotal inicial del plan tenía diez
corridas `evento`; AWS muestra además dos ejecuciones exitosas anteriores a P1 que no figuraban
en ese subtotal, y las corridas P3–P5 de esta sesión. En total: 16 corridas observadas, 9 fallidas y 7
exitosas. Las tarifas del plan son US$ 0.44 por DPU-hora en STANDARD y US$ 0.29 por DPU-hora en
FLEX.

Fórmula: `DPUSeconds × tarifa por DPU-hora / 3 600`.

## Reconciliación posterior del metadato de Glue · 2026-11-29

Consulta de solo lectura con `aws glue get-job-runs --job-name costagas-gold-conciliacion
--max-results 50`, en `us-east-2`. AWS devolvió 27 corridas, desde el 28/11 03:27 hasta el
29/11 01:47 (hora de Lima). La tabla y el acumulado P1–P5 de arriba conservan el corte anterior
de 16 corridas; este corte posterior lo actualiza para seguimiento, sin reescribir su historial.

| Clase | Corridas | DPUSeconds | Tarifa (US$/DPU-h) | Costo estimado (US$) |
|---|---:|---:|---:|---:|
| FLEX | 15 | 5 796 | 0.29 | 0.466900 |
| STANDARD | 12 | 5 355 | 0.44 | 0.654500 |
| **Total del job observado** | **27** | **11 151** | — | **1.121400** |

El cálculo usa `DPUSeconds × tarifa / 3 600`, con las tarifas documentadas arriba. Es una
estimación del consumo de este job basada en metadatos de Glue, no una línea de facturación ni el
costo total de la cuenta; no se consultó Cost Explorer. La estimación del job supera por sí sola
el tope de US$ 1 del proyecto, así que el gasto real y el alcance de ese tope deben reconciliarse
antes de aprobar más corridas.

Estados devueltos por modo: `evento`, 8 SUCCEEDED y 1 FAILED; `entrenar`, 1 SUCCEEDED, 5 FAILED,
1 STOPPED y 1 TIMEOUT; `operacion`, 1 SUCCEEDED; y 9 corridas antiguas sin `--modo`, 2 SUCCEEDED
y 7 FAILED. No se lanzó ninguna corrida durante esta consulta. El conteo no implica que deban
repetirse los modos exitosos; los fallos y el timeout requieren revisar sus causas antes de un
nuevo intento.

| Fecha/hora (Lima) | Run ID | Modo | Clase | Estado | DPUSeconds | Tarifa (US$/DPU-h) | Costo (US$) |
|---|---|---|---|---|---:|---:|---:|
| 2026-11-28 04:37:26 | `jr_e9c9016e33f8f0cb72366974ab536289e1a6f230ce0de914b5efe5a72bd8ecf6` | evento | STANDARD | SUCCEEDED | 403 | 0.44 | 0.049256 |
| 2026-11-28 04:32:35 | `jr_c0a535d4bcd16a81a4fdd1b8f7d22dda78b50fd373095d254ed54e9f43390815` | evento | STANDARD | FAILED | 415 | 0.44 | 0.050722 |
| 2026-11-28 04:26:54 | `jr_a3beb5e8db4259082acdd29205932ab93a8fd51c7f9ffb02927b55c7f6ec031e` | evento | STANDARD | FAILED | 396 | 0.44 | 0.048400 |
| 2026-11-28 04:21:53 | `jr_17205ba38bf0d6602a2919f944287f2ea6011185d47f74e482baff4a3a686c73` | evento | STANDARD | FAILED | 316 | 0.44 | 0.038622 |
| 2026-11-28 04:19:40 | `jr_c1404e75c35b59c6b1a9cce93e7b068ff14d9c9fb5ba3c07050961cdc3a8ebe8` | evento | FLEX | FAILED | 245 | 0.29 | 0.019736 |
| 2026-11-28 03:45:27 | `jr_0a8140c0667d2c7709698b8d8918c9a474210f52667156a80a38779c058fbf11` | evento | FLEX | SUCCEEDED | 340 | 0.29 | 0.027389 |
| 2026-11-28 03:40:54 | `jr_181fef3ae8671b9cd6c8b24bfc0c1b607f87f961d2b3cb805bdd09e2bbb808f7` | evento | FLEX | FAILED | 253 | 0.29 | 0.020381 |
| 2026-11-28 03:37:20 | `jr_08079278dc034c36faf64678d52235a4c0295e1157733f46e784596bc7a500d7` | evento | FLEX | FAILED | 241 | 0.29 | 0.019414 |
| 2026-11-28 03:30:30 | `jr_1e6bf0c627d81ec242b28b0e8f5d70f3c024503df340356af5251e80c35e0329` | evento | FLEX | FAILED | 297 | 0.29 | 0.023925 |
| 2026-11-28 03:27:06 | `jr_c98c361e8b0e06eb814f199c60f1316c5062d8d11708ab73fb283b0360613658` | evento | FLEX | FAILED | 80 | 0.29 | 0.006444 |
| 2026-11-28 19:00:42 | `jr_393161d24d438c8b82df6923271cd27eb9997d98dad8ab7f681068034db0969d` | evento | STANDARD | SUCCEEDED | 508 | 0.44 | 0.062089 |
| 2026-11-28 19:16:37 | `jr_5b9ac1a03fd372b1d5354e56f9941b07438be9d5285054d40e7d343958c84157` | evento | STANDARD | SUCCEEDED | 462 | 0.44 | 0.056467 |
| 2026-11-28 21:44:48 | `jr_d9afdc3e644d8692a24aef7f0abc20ff1bf2140bef9a6bc2a4087ab4bdffd0ea` | evento | STANDARD | SUCCEEDED | 523 | 0.44 | 0.063922 |
| 2026-11-28 22:13:20 | `jr_340008c6e088358dda48ba3beec659f5ca12a33284dafc699c79ca93d15eddfa` | entrenar | FLEX | FAILED | 180 | 0.29 | 0.014500 |
| 2026-11-28 22:33:57 | `jr_66108e73fe8416996062fc3b708998aa5ab4f8b04c51ecd54cffcebd4acd3080` | entrenar | FLEX | SUCCEEDED | 216 | 0.29 | 0.017400 |
| 2026-11-28 22:40:45 | `jr_283f80c554431e13835045d7945662194dbab9acfa33a5426df6efa59769b1dd` | evento | STANDARD | SUCCEEDED | 458 | 0.44 | 0.055978 |

| Clase | DPUSeconds | Costo (US$) |
|---|---:|---:|
| STANDARD | 3 481 | 0.425456 |
| FLEX | 1 852 | 0.149189 |
| **Glue total medido** | **5 333** | **0.574645** |

El subtotal previo de diez corridas fue US$ 0.304289. Las dos ejecuciones observadas antes de P1
aportaron 970 DPUSeconds y US$ 0.118556; P3 aportó 523 DPUSeconds y US$ 0.063922. El total
redondeado a tres decimales es **US$ 0.575**. La suma aplica la tarifa correspondiente a cada clase.

## Costos fuera de Glue

- El 2026-11-28 se invocó una vez `costagas-extractor-bcrp` de forma síncrona. Lambda devolvió
  `StatusCode=200` sin error de función y escribió el objeto bajo `landing/externo/bcrp/`; costo
  marginal esperado: US$ 0.00.
- La consulta Athena del control S12 escaneó 13 265 bytes. Su importe por bytes es US$ 0.000000067;
  aplicando el mínimo facturable de 10 MB a US$ 5/TB, el costo calculado es US$ 0.000050.
- El 2026-11-29 se ejecutaron cuatro consultas agregadas para la evidencia de `fact_serie` y un
  sondeo inicial de esquema. Athena reportó 40 056 bytes escaneados en total (4 650 + 6 159 +
  10 147 + 10 452 + 8 648). Al mínimo facturable de 10 MB por consulta y US$ 5/TB, el costo
  calculado redondea a **US$ 0.000250**; no se obtuvo una línea de facturación de Cost Explorer
  para aislar este importe. IDs: `1a1ab746-d137-410d-9018-
  a474e4687db8` (sondeo), `14997460-c77d-44a4-86cf-6fd352fa8e80`,
  `62382ff4-2850-4b44-bfa1-8cbbc4db82a9`, `a87694f8-a73a-42b6-ba2b-b46e7152847c` y
  `8063de08-441e-47ab-b346-271b873bb340`.
- Las corridas A4–A9 generan los importes individuales que se agregan aquí junto con el costo total
  de Cost Explorer, el costo de operación por entrega y el costo total de desarrollo/pruebas.

## Estado medido del plan P1–P5

| Medida | Resultado | Base |
|---|---:|---|
| Corridas Glue lanzadas en esta sesión | 4 | P3 `evento`, P4 `entrenar` (fallo y éxito) y P5 `evento`, todos medidos. |
| DPUSeconds nuevos de Glue | 1 377 | P3: 523; P4: 180 + 216; P5: 458. |
| Costo nuevo de Glue | US$ 0.151800 | (523 + 458) × 0.44 / 3 600 + (180 + 216) × 0.29 / 3 600. |
| Athena P3 | 7 consultas; 87 006 bytes | Seis consultas escanearon datos; una sobre `calidad_silver` devolvió 0 bytes. |
| Costo calculado Athena P3 | US$ 0.000300 | Seis mínimos de 10 MB × US$ 5/TB. No es una línea de facturación de Cost Explorer. |
| Costo nuevo cuantificado P1–P5 | US$ 0.152400 | Glue P3–P5 + Athena P3 y seis consultas P5. No incluye importes no aislados de CloudFront/S3/Lambda del despliegue. |
| Glue acumulado observado | US$ 0.574645; 5 333 DPUSeconds | 16 corridas observadas; incluye dos corridas exitosas que AWS mostraba y el subtotal de diez del plan. |
| Desarrollo/pruebas cuantificado | US$ 0.575545 | Glue acumulado + Athena previo detallado (US$ 0.000300) + Athena P3 (US$ 0.000300) + Athena P5 (US$ 0.000300). |
| Costo total por entrega | no cubierto | El costo medido del job P3 es US$ 0.063922; el total de Lambda y S3 no se aisló con Cost Explorer. |

P5 verificó S12 con Athena, consulta `3f34ef1e-c141-41e0-a33c-a5ba0a41d3d6`: 4 178 bytes
escaneados, conteo agregado `tipo=regla`: 1 796; no devolvió filas `tipo=modelo` (cero alertas
S12 del modelo vigente). Se hicieron cinco consultas agregadas diagnósticas adicionales, IDs
`ead4b1ac-d1a4-4d46-9bfa-8be3f1edce78`, `e27e2e72-c64a-468b-9f40-772899387614`,
`3efaaa04-22d2-4aa7-9640-44f46c2be105`, `197527ff-a150-4fde-9559-8a389e57c0ce` y
`c0809e24-a8ca-485b-8644-4109bb2cd063`, con 184 050 bytes escaneados en total. Cada una tuvo
el mínimo facturable de 10 MB: importe calculado para las seis consultas P5, US$ 0.000300.

El resumen del plan cifra Athena previo en US$ 0.000250; el detalle existente en este archivo incluye
además US$ 0.000050 por el control S12. El acumulado anterior utiliza el detalle de consultas. No se
ejecutó Cost Explorer para aislar cargos del despliegue.
