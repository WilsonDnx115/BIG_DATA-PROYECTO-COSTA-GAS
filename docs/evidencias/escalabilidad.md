# Prueba de escalabilidad · Tabla 3.11 (W24)

Qué mide: hasta dónde llega **una sola máquina** (escalado vertical, Lambda) y
qué gana el **escalado horizontal** (Glue con 2 y con 5 trabajadores) sobre el
mismo universo.

Estado: la mitad de Glue se midió en AWS el 29/11/2026 con `--modo escala` (sección 2). Las
filas de Lambda y de GDELT quedan no cubiertas, con su evidencia en la sección 3. Lo local de
la sección 1 usa la muestra sintética y solo verifica el procedimiento.

## 1. Medido: motor local, 26/11/2026

Corrida real de `python -m src.scaletest.replicar --factores 1 10 100 --motores pandas`
sobre la muestra sintética de `data/sample/entrega` (4 CSV, 9 487 filas, 0.66 MB
en 1×). Máquina: Windows 11, 16 núcleos, Python 3.12.

| factor | motor | mb_entrada | filas | grupos | segundos | memoria_pico_mb |
|---|---|---|---|---|---|---|
| 1 | pandas (vertical) | 0.66 | 9 487 | 4 151 | 0.05 | 2.6 |
| 10 | pandas (vertical) | 6.58 | 94 870 | 4 151 | 0.13 | 15.2 |
| 100 | pandas (vertical) | 65.83 | 948 700 | 4 151 | 0.82 | 142.9 |

Lectura: la memoria pico crece de forma casi lineal con el volumen (2.6 → 15.2 →
142.9 MB, es decir ×55 al multiplicar los datos por 100), que es exactamente el
comportamiento que agota a Lambda cuando el volumen sube. El tiempo crece menos
que el volumen porque el número de grupos no cambia: la agregación se mantiene,
lo que crece es la lectura.

**Lo que esta tabla no es.** Mide el motor sobre la muestra sintética, no la
entrega real de 114 MB de la Tabla 3.11. El 1× del informe son los 35 archivos
de la empresa; aquí el 1× es la muestra de 0.66 MB. No se pueden comparar las
dos escalas ni presentar estas cifras como el resultado de la prueba del
informe: son la verificación de que el procedimiento y la medición funcionan.

## 2. Tabla 3.11 en Glue: medido el 29/11/2026

`gold_job.py --modo escala` (`src/glue/escalabilidad.py`) toma Silver real (`compras_glp`,
1 495 filas, y `ventas_detalle`, 12 011) y la multiplica dentro del clúster con un `crossJoin`
contra `range(factor)`; no escribe copias en el lago. En cada factor corre el balance MapReduce
de `mapreduce_sql` por las dos vías del curso, Spark SQL (`construir`, forzado con el formato
`noop`) y RDD (`mapear_reducir_rdd().count()`), y compara los totales de kg. La salida es
`gold/_escalabilidad/trabajadores=<n>/corrida=<UTC>.json`.

Corridas FLEX, G.1X, lanzadas con
`aws glue start-job-run --job-name costagas-gold-conciliacion --execution-class FLEX --worker-type G.1X --number-of-workers <n> --arguments '{"--modo":"escala","--trabajadores":"<n>","--factores":"1,10,100"}'`:

| Trabajadores | Run ID | Paralelismo | Tiempo de corrida | DPU-s | Costo (US$) |
|---:|---|---:|---:|---:|---:|
| 2 | `jr_db587639a1f778d4869862e61fa502dec5c1b45214b4acfb75284896bdec6c0f` | 4 | 204 s | 283 | 0.022797 |
| 5 | `jr_deef9252c265e5ebf143d59370684ab48f0f929bfde1c83db26d378c5b3f40de` | 16 | 155 s | 457 | 0.036814 |

Segundos de cálculo medidos dentro del job (sin el arranque de FLEX):

| Factor | Pares map | Grupos | SQL · 2 | RDD · 2 | SQL · 5 | RDD · 5 | Totales SQL = RDD |
|---:|---:|---:|---:|---:|---:|---:|---|
| 1× | 12 870 | 57 | 5.15 | 5.46 | 8.44 | 6.66 | sí, en las dos corridas |
| 10× | 128 700 | 57 | 2.38 | 2.99 | 2.84 | 2.82 | sí |
| 100× | 1 287 000 | 57 | 2.58 | 9.12 | 2.39 | 6.57 | sí |

En los seis planes físicos de la vía SQL aparecen las cuatro etapas del patrón: `Project`/`Filter`,
`HashAggregate` parcial (`partial_sum`), `Exchange hashpartitioning` y `HashAggregate` final por
producto (`etapas_plan` del JSON; ADR 0029).

Lectura:

- En 100×, la vía RDD tarda 3.5 veces lo que la vía SQL con 2 trabajadores (9.12 s frente a 2.58 s)
  y 2.7 veces con 5 (6.57 s frente a 2.39 s). Cada fila cruza el intérprete de Python en el `map`
  y en el `reduce`; con DataFrames, Catalyst y Tungsten ejecutan el mismo plan en la JVM.
- Pasar de 2 a 5 trabajadores bajó RDD en 100× un 28 % (9.12 a 6.57 s) y SQL un 7 % (2.58 a
  2.39 s). Con 1.3 millones de pares la vía SQL ya está dominada por la coordinación (Amdahl):
  más ejecutores no la aceleran. La corrida de 5 usó 1.61 veces las DPU-s de la de 2.
- El 1× es el primer cálculo de cada corrida e incluye el calentamiento de la sesión, por eso
  tarda más que 10×.
- El 1× de esta prueba es Silver de compras y ventas detalle, no los 114 MB de la entrega
  completa que nombra la Tabla 3.11.

## 2b. GDELT 2020 real: Lambda frente a Glue (29/11/2026)

Detalle y procedencia en [gdelt_2020.md](gdelt_2020.md). GDELT 2020: 32 551 archivos de 15
minutos, 3.08 GB comprimidos y 18.4 GB sin comprimir, 45 196 684 filas.

| Motor | Resultado | Costo (US$) |
|---|---|---:|
| Lambda, una sola función (2 048 MB) | tiempo agotado a los 900 s con 5 000 de 32 551 archivos (15.4 %, 3.2 GB sin comprimir); usó 376 MB | 0.00 (capa gratuita) |
| Lambda, una función por mes (12 en paralelo, 16 hilos) | los 12 meses en 36.7 a 77.7 s cada uno; 145 bloques gzip de ≈ 128 MB | 0.00 (capa gratuita) |
| Spark en Glue, 5 trabajadores: lectura | 96.7 s para 3.04 GB en gzip, 28 tareas | 0.072178 la corrida |
| Spark en Glue, 5 trabajadores: MapReduce con DataFrames | 4.03 s sobre la caché; 52 597 eventos de Perú | incluido |
| Spark en Glue, 5 trabajadores: misma lógica con RDD | 39.9 s sobre la caché (9.9 veces DataFrames); totales iguales | incluido |

## 3. Filas no cubiertas de la Tabla 3.11

| Fila | Evidencia | Consecuencia |
|---|---|---|
| Internos 1×, 10× y 100× en Lambda | `costagas-bronze-to-silver` no reconoce los nombres de las réplicas (detalle abajo) y no hay una función de medición en el stack | sin punto de quiebre medido de Lambda; la extrapolación de 1 395 MB no entra en la tabla |

### Réplicas en Lambda: intento del 29/11/2026

Se intentó medir Lambda con las réplicas de la muestra subidas al lago. La función de Silver no
las procesa porque sus nombres no coinciden con ningún contrato.

### Lo que si se midio, en local y gratis

| Factor | Entrada | Filas | Pico de memoria | Segundos |
|---|---:|---:|---:|---:|
| 1x | 0.66 MB | 9 487 | 2.6 MB | 0.04 |
| 10x | 6.58 MB | 94 870 | 15.2 MB | 0.11 |
| 100x | 65.83 MB | 948 700 | 142.9 MB | 0.68 |
| 1000x | 658.34 MB | 9 487 000 | 1 419.2 MB | 6.68 |

La razon pico/entrada es **2.16x** y se mantiene estable en tres ordenes de magnitud. De ahi se
sigue que el quiebre de una Lambda de 3 008 MB llegaria cerca de **1 395 MB de entrada**
(factor ~2 120). **Eso es una extrapolacion, no una medicion**, y no entra en la Tabla 3.11.

### Por que no corre en AWS

1. **`costagas-bronze-to-silver` no reconoce las replicas.** Se subieron las cuatro escalas al
   lago (697.5 MB, 16 objetos) y se comprobo contra los contratos: `contratos.fuentes_para`
   devuelve **cero fuentes** para `ABA-02 Ordenes SCOP.csv`, `COM-19 Lineas de venta.csv`,
   `DIS-01 Vehiculos.csv` y `RED-02 Distribuidores.csv`, tambien con extension `.xlsx`. La
   funcion las devolveria como `sin_contrato` sin leer una fila, asi que no mediria nada.
2. **Ningún job de Glue lee `sim/escala/`.** Por eso la mitad de Glue se midió con `--modo
   escala`, que multiplica Silver real dentro del clúster (sección 2).

Las replicas se borraron del lago al terminar la comprobacion, asi que no dejan costo de
almacenamiento. **Costo de este intento: US$ 0.00.** No llego a ejecutarse ninguna funcion ni
ningún job.

## 4. Nota de datos

Las réplicas son datos **sintéticos para medir**, derivados de la muestra: cada
copia desplaza placas y documentos para que las uniones sigan siendo válidas.
No entran a Silver ni a Gold, no se publican como cifras del negocio y se borran
al terminar. La corrida de Glue de la sección 2 no usa estas réplicas: multiplica Silver real
dentro del clúster y no escribe nada salvo el JSON de tiempos.
