# S12 · segundo entrenamiento: la población correcta y lo que mide de verdad

- **Corrida:** `jr_324231b0c6e6d39270bb3a16e5701c69937973f14e234d22bf911977ab12c7d4`, modo `entrenar`,
  FLEX, G.1X × 2, 29/11/2026 21:19 (Lima). SUCCEEDED en 556 s, 1 113 DPU-s, **US$ 0.090**.
- **Código:** PR #71 (`mllib.tabla_del_modelo`, `agregar_historial`, `precision_en_top`), desplegado
  por el CD de `main` antes de lanzar la corrida.
- **Artefactos:** `gold/_modelos/s12/corrida=2026-11-30/evaluacion.json` y `metricas.json` (la fecha
  de la carpeta es la de Glue, en UTC).
- **Lo que no cambió:** la partición temporal (entrenamiento, 2 meses de validación y prueba hacia
  adelante de ago-2022 a jul-2023, mes a mes), la grilla de la Tabla 4.6b y la regla de promoción.

## Qué cambió y por qué

1. **Población.** El modelo puntúa la factura cuando llega a logística. Las `solo_tesoreria` nunca
   llegan a logística, pero en la primera corrida entraban con las variables de logística vacías.
2. **Historial de la serie.** Una variable nueva: la proporción de discrepancias y el número de
   facturas previas de la misma serie (proveedor y serie del comprobante), contando solo las
   etiquetas maduras antes de la fecha de cada factura.
3. **Precisión del top mensual.** Se mide también la precisión en las 5 facturas de mayor
   probabilidad de cada mes, sin umbral: es la lista que control interno revisaría antes de pagar.

## La primera corrida tenía una fuga, y está medida

Consulta sobre `costagas_gold.modelo_factura` (facturas con etiqueta y kg):

| Clase | Facturas | Con tipo de cambio de logística | Con mediana de precio |
|---|---:|---:|---:|
| coincide | 525 | 468 | 468 |
| kg_distinto | 21 | 21 | 21 |
| solo_logistica | 37 | 28 | 29 |
| **solo_tesoreria** | **20** | **0** | 3 |

Ninguna `solo_tesoreria` trae tipo de cambio de logística, porque el tipo de cambio sale de la compra
registrada en logística. En la primera corrida `desvio_tc` fue la segunda variable más importante
(0.217): con el centinela, el modelo reconocía esas facturas **por el dato que les falta**, no por su
riesgo. Esa es la parte del 0.247 que no se sostiene: en operación esas facturas no existen en el
momento de puntuar.

## Resultado medido

| Evaluación | Modelo | Precisión | Recall | PR-AUC |
|---|---|---:|---:|---:|
| Hacia adelante, 12 meses, 333 facturas de logística (49 con discrepancia, 0.147) | Random Forest | **0.134** (IC 95 % 0.071 a 0.204) | 0.265 | 0.260 |
| Hacia adelante, mismas facturas | Regla S2 + S6 | **0.278** | 0.408 | |
| Hacia adelante, las 5 de mayor probabilidad de cada mes | Random Forest | **0.246** (14 de 57) | | |
| Inicial: entrena feb-ago 2022, valida set-dic 2022, prueba 2023 (143 facturas) | Random Forest | 0.238 | 0.864 | 0.193 |
| Inicial, mismas facturas | Regla S2 + S6 | 0.300 | 0.545 | |

Importancias del Random Forest: precio frente a la mediana del proveedor 0.276, **tasa de
discrepancia de la serie 0.203**, facturas previas de la serie 0.121, mes 0.112, kg 0.101, desvío del
tipo de cambio 0.090.

**Lectura.** Con la población correcta, el modelo hacia adelante acierta 0.134, por debajo de la
proporción de discrepancias (0.147): no ordena mejor que el azar con su umbral. En la lista de las 5
de mayor riesgo de cada mes sube a 0.246, 1.7 veces la proporción base, pero sigue debajo de la
regla S2 + S6 (0.278). **La regla gana y el sistema la mantiene** (`usa_regla: true`). El historial
de la serie es la segunda variable del modelo, pero con 497 facturas de entrenamiento no basta para
superar a una regla que la empresa entiende.

## El registro no deja vigente un modelo que pierde contra la regla

La corrida promovió el modelo porque pasó la validación (recall 0.73 ≥ 0.50, sin vigente previo), y
solo después la evaluación hacia adelante dijo «usa la regla». El portal (`src/portal/estado.py`)
promete lo contrario: si el RF no supera a S2 + S6, `vigente.json` no existe. Se corrigió en
`gold_job.modo_entrenar` con `registro.revertir_promocion`, que devuelve el registro a su estado
anterior, y se aplicó al lago el mismo efecto: se borró el `vigente.json` de las 21:29, con copia
guardada antes de borrarlo. La corrida por evento no puntúa con ningún modelo y S12 sigue con la
regla, que es lo que ya hacía, porque la ficha traía `usa_regla: true`.

## Cómo reproducirlo

```
aws s3 cp s3://costagas-trujillo-lake-upao-g4-2026/gold/_modelos/s12/corrida=2026-11-30/evaluacion.json -
```

```sql
SELECT clase_s12, count(*), count(kg_logistica), count(desvio_tc), count(usd_kg_vs_mediana)
FROM costagas_gold.modelo_factura
WHERE etiqueta_s12 IS NOT NULL AND kg IS NOT NULL
GROUP BY 1
```
