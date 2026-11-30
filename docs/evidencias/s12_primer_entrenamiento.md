# S12 · Entrenamiento y evaluación del Random Forest en Glue (29/11/2026)

> **Revisada el 29/11/2026 a las 21:35.** La precisión hacia adelante de 0.247 de esta corrida incluía una fuga: las facturas `solo_tesoreria` entraban sin el tipo de cambio de logística y el modelo las reconocía por ese faltante. La cifra vigente es la del segundo entrenamiento, con la población de logística: [s12_segundo_entrenamiento.md](s12_segundo_entrenamiento.md).

Corrida `entrenar` del job `costagas-gold-conciliacion`, FLEX, G.1X × 2:
`jr_c54db298dd3e98cb3b608898012a27ccaeb5d098b43c586fea47aff1fed614b7`, SUCCEEDED en 385 s,
669 DPU-s. Salidas en el lago:

- `gold/_modelos/s12/corrida=2026-11-29/metricas.json` (ficha del modelo, grilla e importancias)
- `gold/_modelos/s12/corrida=2026-11-29/evaluacion.json` (Tabla 4.7: inicial, hacia adelante y
  comparación con S2+S6)
- `gold/_modelos/s12/corrida=2026-11-29/modelo` (pipeline MLlib)

Resumen del job: `estado: registrado`, `promovido: False`, `usa_regla: True`.

## Entrada

`gold/modelo_factura` en la misma corrida: 1 078 facturas de la ventana de S12 (feb-2022 a
jul-2023), 621 con etiqueta, 96 con discrepancia (15.5 %). El tipo de cambio entró completo
(`[modelo_factura] tc: 2250 dias, 2016-01-04 a 2026-11-26`) y `desvio_tc` tiene valor en 921 de
1 078 facturas. Las facturas sin kg (`solo_tesoreria`) no entran al modelo; la regla las sigue
alertando.

## Defectos corregidos para llegar a esta corrida

| Corrida | Resultado | Causa | Corrección |
|---|---|---|---|
| `jr_e10ec121…59d0a` | TIMEOUT a 900 s, 1 739 DPU-s | la tabla de modelado se recalculaba desde Silver en cada `count()`/`take()` de la evaluación (13 bosques, más de cien acciones) | `gold_job.materializar`: `cache()` y un solo `count()`; prueba `test_materializar_guarda_en_cache_y_cuenta_una_vez` |
| anteriores del 28 y 29/11 | VectorAssembler con nulos, ruta del modelo ya existente, 711 filas en vez de 621 | ver `s12_ventana_modelo_factura.md` | filtro de kg, `write().overwrite()`, deduplicación por `factura_id` |

## Grilla de hiperparámetros (validación temporal, 98 facturas)

| numTrees | maxDepth | Precisión | Recall | Umbral |
|---:|---:|---:|---:|---:|
| 50 | 4 | 1.000 | 0.048 | 0.863 |
| 50 | 6 | 1.000 | 0.048 | 0.863 |
| 50 | 8 | 1.000 | 0.048 | 0.870 |
| 100 | 4 | 1.000 | 0.048 | 0.850 |
| 100 | 6 | 1.000 | 0.048 | 0.820 |
| 100 | 8 | 1.000 | 0.048 | 0.806 |

Ninguna combinación alcanzó el recall mínimo; el criterio del código elige la de mayor recall y,
a igualdad, la más simple: 50 árboles, profundidad 4. Entrenamiento: 523 facturas; validación: 98.

Importancia de variables del RF: `usd_kg_vs_mediana` 0.337, `desvio_tc` 0.217, `proveedor_idx`
0.158, `mes` 0.130, `kg` 0.103, `desvio_tc_conocido` 0.046. `ratio_carga_capacidad` quedó sin
datos (n = 0 en los cortes de deriva) e importancia 0.

## Evaluación (Tabla 4.7)

| Evaluación | Modelo | TP | FP | FN | TN | Precisión | IC 95 % bootstrap | Recall |
|---|---|---:|---:|---:|---:|---:|---|---:|
| Inicial: entrena feb–ago 2022, valida set–dic 2022, prueba 2023 (157; 13 sin kg) | RF | 22 | 50 | 14 | 71 | 0.306 | 0.197 – 0.419 | 0.611 |
| Inicial | Regla S2+S6 | 12 | 28 | 24 | 93 | 0.300 | — | 0.333 |
| Hacia adelante, ago-2022 a jul-2023 (12 meses, 347 facturas) | RF | 20 | 61 | 43 | 223 | 0.247 | 0.150 – 0.345 | 0.317 |
| Hacia adelante | Regla S2+S6 | 20 | 52 | 43 | 232 | 0.278 | — | 0.317 |

PR-AUC de MLlib: 0.455 en la evaluación inicial y 0.314 ponderada por mes hacia adelante.
Precisión promedio: 0.472 y 0.372. Tasa base de la prueba hacia adelante: 63 de 347 (18.2 %).

Ninguna evaluación alcanzó la meta de precisión de 0.70. En la evaluación inicial el RF supera
por poco a la regla (0.306 frente a 0.300, con el doble de recall); hacia adelante no la supera
(0.247 frente a 0.278, con el mismo recall). El registro solo promueve un modelo que supere a la
regla en la evaluación hacia adelante, por eso `promovido: False` y S12 sigue alertando por regla
(99 alertas en `fact_alerta`).

## Comparación con la corrida sin tipo de cambio

La corrida `entrenar` de la madrugada del 29/11 (`evaluacion.json` de las 01:26, antes de que el
tipo de cambio entrara) dio hacia adelante RF 0.169 de precisión y 0.492 de recall, contra la regla
con 0.333 y 0.317. Con `desvio_tc`, la precisión del RF subió de 0.169 a 0.247 y la distancia a la
regla bajó de 0.164 a 0.031.

## Resultado por mes (hacia adelante)

| Mes | n | TP | FP | FN | TN | Umbral |
|---|---:|---:|---:|---:|---:|---:|
| 2022-08 | 60 | 0 | 6 | 7 | 47 | 0.361 |
| 2022-09 | 35 | 1 | 10 | 3 | 21 | 0.033 |
| 2022-10 | 54 | 14 | 39 | 1 | 0 | 0.087 |
| 2022-11 | 31 | 0 | 0 | 0 | 31 | 0.214 |
| 2022-12 | 10 | 1 | 0 | 0 | 9 | 0.196 |
| 2023-01 | 3 | 1 | 0 | 1 | 1 | 0.102 |
| 2023-02 | 12 | 2 | 0 | 0 | 10 | 0.612 |
| 2023-03 | 16 | 0 | 0 | 2 | 14 | 0.418 |
| 2023-04 | 12 | 1 | 6 | 1 | 4 | 0.155 |
| 2023-05 | 18 | 0 | 0 | 7 | 11 | 0.769 |
| 2023-06 | 41 | 0 | 0 | 17 | 24 | 0.899 |
| 2023-07 | 55 | 0 | 0 | 4 | 51 | 0.856 |

El umbral se elige cada mes con los dos meses maduros más recientes (`MESES_VALIDACION = 2`) y
varía de 0.033 a 0.899: con 10 a 60 facturas por mes, la validación es inestable. Octubre de 2022
concentra 39 de los 61 falsos positivos.
