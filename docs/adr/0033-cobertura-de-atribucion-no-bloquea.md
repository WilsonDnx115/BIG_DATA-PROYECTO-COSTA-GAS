# 0033 · La cobertura de atribución se declara, no bloquea el KPI

- **Fecha:** 2026-11-29
- **Estado:** aceptada
- **Responsable:** Oftcher Anghelo Alcántara Pérez (Calidad y documentación)
- **Responde a** la pregunta que Ingeniería de datos dejó abierta en
  [`avance_wilson_2026-11-28.md`](../coordinacion/avance_wilson_2026-11-28.md): si el KPI 4 se
  corrige en Silver o se declara no publicable. Ninguna de las dos: se publica con su cobertura.

## Contexto

La primera corrida de Gold dejó las **296 filas** de `fact_unidad_mes` con
`estado_puntaje = calidad_fuente_bloqueada` y `alerta_base = false`. No es un fallo del job: es
`calidad_silver.bloqueos` aplicando la regla de `CLAUDE.md` de no publicar una métrica de Gold
cuando su fuente Silver incumple una meta de la Tabla 3.7.

Las metas que lo bloquean son de placa. Medidas sobre la carga real
([`calidad_carga_inicial.md`](../evidencias/calidad_carga_inicial.md)):

- `gastos` → `GASTOS FLOTA`: `placa_valida` **0.9469**
- `unidades` → `relacion_unidades` **0.8010**, `soat_2020` **0.8367**
- `ventas_unidad_mes` → `ventas_flota_2021`: `kg_con_placa_valida` **0.7368**

Dos de las tres hojas de gasto ya estaban resueltas antes: `OTROS GASTOS` y `CO01` **no tienen
columna de placa**, se declaran `placa: no_aplica` en el contrato y `fuentes_sin_placa()` las
exime. Lo que queda es real: hay filas cuya placa no se puede validar.

## El problema con bloquear

Una placa que falta o que no encaja con el patrón no es un valor equivocado que contamine el
cálculo: es una fila que **no se puede atribuir a una unidad**. Y esa fila ya tiene su tratamiento,
el que manda `CLAUDE.md`: pasa a nulo y se cuenta. Cuando el KPI 4 se calcula, esas filas **ya
están fuera**.

Bloquear además el KPI aplica dos veces el mismo descuento, y el efecto práctico es peor que el
problema: el tablero muestra «sin dato» donde hay una medición buena sobre el 94.69 % de los
gastos de flota. Eso no es prudencia, es esconder un resultado. El propio `CLAUDE.md` pide lo
contrario cuando dice que se reporte la **cobertura de kg atribuibles** junto con la cifra.

Es distinto de un valor malo. `kg_positivo` en `pedidos_proveedor` (0.2352 en PRIMAX) no habla de
atribución: dice que el kilaje de esas filas no se puede usar para comparar. Ahí sí falta el dato
que el KPI necesita, y el bloqueo se mantiene.

## Decisión

`calidad_silver` separa las metas en dos clases:

- **De atribución** (`placa_valida`, `kg_con_placa_valida`): el KPI pasa al estado
  `publicado_con_cobertura`, publicable, con la **cobertura medida** y las tablas que la limitan.
  La cobertura del KPI es la **peor de sus fuentes**, porque al juntarlas lo atribuible es lo que
  cubre la más floja.
- **De validez** (`kg_positivo`, `scop_presente`): sin cambios, siguen bloqueando.

Con un piso: por debajo de **`META_KG_CUBIERTOS` (0.50)** el KPI vuelve a `bloqueado`, ahora por
cobertura. No es un umbral nuevo; es el mismo de la Tabla 4.7 para los kg atribuibles, ya en
`src/common/config.py`. Y si la tasa no se midió, tampoco se publica: no se etiqueta una cifra con
una cobertura que nadie midió.

## Consecuencia

Con la calidad medida el 29/11/2026 sobre `silver/_control/`:

| KPI | Antes | Ahora | Cobertura |
|---|---|---|---|
| KPI 1, KPI 2 | publicado | publicado | — |
| **KPI 3** | bloqueado | **bloqueado** | `kg_positivo` es validez, no cobertura |
| **KPI 4** | bloqueado | **publicado con cobertura** | **0.7368** |
| **KPI 5** | bloqueado | **publicado con cobertura** | **0.8010** |

Quien publique el KPI 4 o el KPI 5 **tiene que mostrar su cobertura al lado de la cifra**. Un
tablero que enseñe el KPI 4 sin decir que cubre el 73.68 % de lo atribuible está afirmando más de
lo medido, y eso es exactamente lo que este ADR evita. El panel del tablero y el informe lo
etiquetan.

Subir la cobertura sigue siendo trabajo pendiente de Ingeniería de datos sobre las placas de
`relacion_unidades`, `soat_2020` y `ventas_flota_2021`; cuando suba, la etiqueta lo refleja sola.

## Alternativas descartadas

1. **Bajar `META_PLACA_VALIDA` de 0.98 hasta que pase.** Descartada: cambia el contrato de calidad
   para que deje de avisar, y la meta de la Tabla 3.7 tiene su fuente.
2. **Declarar el KPI 4 no publicable.** Descartada: hay una medición real sobre la parte
   atribuible, y `CLAUDE.md` pide publicarla con su cobertura, no callarla.
3. **Imputar la unidad de las filas sin placa.** Descartada de plano: sería inventar datos.
