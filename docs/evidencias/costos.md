# Costos medidos

## Corridas del job `costagas-gold-conciliacion`

Fuente: `aws glue get-job-runs`, región `us-east-2`, consulta del 2026-11-28. Las diez corridas
son del modo `evento` (predeterminado); ocho fallaron y dos terminaron correctamente. Las tarifas
del plan son US$ 0.44 por DPU-hora en STANDARD y US$ 0.29 por DPU-hora en FLEX.

Fórmula: `DPUSeconds × tarifa por DPU-hora / 3 600`.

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

| Clase | DPUSeconds | Costo (US$) |
|---|---:|---:|
| STANDARD | 1 530 | 0.187000 |
| FLEX | 1 456 | 0.117289 |
| **Glue total medido** | **2 986** | **0.304289** |

El total redondeado a tres decimales es **US$ 0.304**. La suma usa la tarifa de cada clase; aplicar
la tarifa STANDARD a las corridas FLEX sobrestimaría el gasto.

## Costos fuera de Glue

- El 2026-11-28 se invocó una vez `costagas-extractor-bcrp` de forma síncrona. Lambda devolvió
  `StatusCode=200` sin error de función y escribió el objeto bajo `landing/externo/bcrp/`; costo
  marginal esperado: US$ 0.00.
- La consulta Athena del control S12 escaneó 13 265 bytes; a US$ 5/TB, el costo redondea a
  US$ 0.000000.
- El costo real final de Cost Explorer, el costo de operación por entrega y el costo total de
  desarrollo/pruebas se completan al cierre, después de las corridas pendientes. No se estiman
  aquí como mediciones.
