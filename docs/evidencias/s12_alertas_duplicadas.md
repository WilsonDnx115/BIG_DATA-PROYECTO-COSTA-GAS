# Cruce S12 y reemplazo de alertas históricas

## Medición base

Antes de normalizar el proveedor, la corrida Glue `jr_d9afdc3e644d8692a24aef7f0abc20ff1bf2140bef9a6bc2a4087ab4bdffd0ea`
dejó 1 796 alertas S12 en `fact_alerta`, con 1 770 `id_alerta` distintos. La consulta Athena
`86515db9-3f52-429a-a32a-0980933a40d8` escaneó 56 790 bytes. Este es el estado anterior al cambio
de llave; las filas no se deben mezclar con el resultado posterior.

## Cruce con proveedor canónico

La definición de la evidencia es **llaves distintas** por proveedor canónico, serie y número. La
medición Athena sobre Silver completo, comunicada por el responsable del proyecto el 2026-11-28,
reporta 1 029 filas de join, 1 003 llaves emparejadas distintas. Las 26 filas adicionales son
repeticiones de llaves ya emparejadas. Las 1 003 llaves emparejadas caen en la ventana
2022-02 a 2023-07; no hay emparejamientos del piloto 2020.

| Clase del cruce | Llaves distintas | Etiqueta S12 | En entrenamiento |
|---|---:|---:|---|
| coincide | 545 | 0 | sí |
| kg_desconocido | 463 | nula | no |
| kg_distinto | 21 | 1 | sí |
| solo_logistica | 466 | 1 | sí |
| solo_tesoreria | 121 | 1 | sí |
| **Total etiquetado** | **1 153** | 545 clase 0 / 608 clase 1 | sí |

Resultado esperado después de regenerar S12: **608 alertas de regla**, en lugar de las 1 796
históricas. Se conservan los 463 casos sin kg comparable en el cruce y con etiqueta nula; no se
entrenan ni se convierten en alertas.

## Reemplazo controlado

Las alertas antiguas usan la llave sin canonicalizar, por lo que `MERGE` no las reemplaza. Antes
de la corrida `evento` se eliminarán únicamente las filas cuyo `senal = 'S12'` y cuya fecha esté
entre `2022-02-01` y `2023-07-31`, mediante `DELETE` de Athena sobre la tabla Iceberg
`costagas_gold.fact_alerta`. Se verificará el conteo acotado antes y después; no se borrarán otras
señales ni filas fuera de esa ventana. Luego `evento` escribirá el conjunto de 608 alertas con las
llaves corregidas. La eliminación todavía no se ha ejecutado.

Tras el evento se ejecutará `entrenar`. El resultado de evaluación debe dejar `usa_regla = true`
si el RF no supera S2+S6; el caso esperado es un modelo registrado con comparación medida, no
`no_evaluable_entrenamiento_sin_dos_clases`.
