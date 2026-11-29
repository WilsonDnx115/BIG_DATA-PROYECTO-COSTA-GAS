# Prueba de escalabilidad · Tabla 3.11 (W24)

Qué mide: hasta dónde llega **una sola máquina** (escalado vertical, Lambda) y
qué gana el **escalado horizontal** (Glue con 2 y con 5 trabajadores) sobre el
mismo universo.

Estado: **las filas de AWS están PENDIENTES DE EJECUCIÓN.** Requieren W11 (la
primera corrida real del job de Gold), que a su vez espera W09 y los contratos
de producción y gastos. Lo medido hasta hoy es la parte local, que está abajo
con su fecha. Ninguna celda de este archivo lleva un número estimado: lo que no
se corrió dice «pendiente».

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

## 2. Tabla 3.11 en AWS: no cubierta

La seccion 3 explica por que, con la medicion que lo sostiene.

| Datos | Tamaño | Motor | Resultado | Costo (US$) | Estado |
|---|---|---|---|---|---|
| Internos 1× | 114 MB | Lambda (3 GB) | duración y memoria máxima (línea REPORT) | 0.00 | pendiente |
| Internos 10× | 1.14 GB | Lambda (10 GB) | duración y memoria máxima cerca de 10 240 MB | 0.00 | pendiente |
| Internos 100× | 11.4 GB | Lambda (10 GB) | memoria o tiempo agotado | 0.00 | pendiente |
| Internos 100× | 11.4 GB | Glue (2 y 5 trabajadores) | duración con 2 y con 5 | 0.15 | pendiente |
| GDELT 2020 real | 2 a 7 GB comprimidos | Lambda (una función) | duración o tiempo agotado | 0.00 | pendiente |
| GDELT 2020 real | 2 a 7 GB comprimidos | Spark: MapReduce en DataFrames (Glue, 5) | duración en la Spark UI | incluido | pendiente |
| GDELT 2020 real | 2 a 7 GB comprimidos | Spark: misma lógica con RDD (Glue, 5) | duración frente a DataFrames | incluido | pendiente |

Las dos últimas filas las cubre `src/glue/mapreduce_sql.py`, que ya tiene las
dos versiones (`construir` en SQL y `mapear_reducir_rdd`) y una prueba que
comprueba que dan los mismos totales; en AWS falta medir sus tiempos.

## 3. El procedimiento de AWS no corre: medido el 29/11/2026

Se intento ejecutar la seccion 3 tal como estaba escrita. **No se puede**, y la causa no es de
permisos ni de presupuesto: no existe la pieza que consume las replicas. Esto es un resultado
medido, no un pendiente de esfuerzo.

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
2. **Ningun job de Glue consume `sim/escala/`.** `costagas-gold-conciliacion` lee tablas de
   Silver y Gold por el catalogo; sus tres modos no tienen entrada por ruta. Las dos ultimas
   filas de la tabla (MapReduce en DataFrames frente a RDD) viven en `src/glue/mapreduce_sql.py`,
   que opera sobre Gold, no sobre las replicas.

Las replicas se borraron del lago al terminar la comprobacion, asi que no dejan costo de
almacenamiento. **Costo de este intento: US$ 0.00.** No llego a ejecutarse ninguna funcion ni
ningun job.

### Que haria falta

Un punto de entrada que lea una ruta del lago y corra la misma agregacion que mide
`src/scaletest/replicar.py`, en los dos motores:

- para la mitad de Lambda, una funcion de medicion propia, o que el contrato de la entrega
  acepte los nombres del diccionario que usa la muestra;
- para la mitad de Glue, un script y un `AWS::Glue::Job` en la plantilla con la ruta como
  argumento.

Es trabajo de implementacion, no de corrida, y cuesta aparte de los ~US$ 0.13 que costaria la
medicion en si. **Mientras no exista, la mitad de AWS de la Tabla 3.11 queda no cubierta**, con
esta medicion como evidencia.

## 4. Capturas que faltan adjuntar

Ninguna se puede tomar mientras la seccion 3 siga sin resolverse: son capturas de corridas
que no llegan a ejecutarse.

- `capturas/escala_lambda_1x_report.png` — línea REPORT de la invocación 1×.
- `capturas/escala_lambda_10x_report.png` — ídem 10×, memoria cerca del límite.
- `capturas/escala_lambda_100x_agotada.png` — la invocación que se agota.
- `capturas/escala_glue_2_vs_5.png` — historial del job con las dos corridas.
- `capturas/escala_sparkui_df_vs_rdd.png` — las dos etapas en la Spark UI.

## 5. Nota de datos

Las réplicas son datos **sintéticos para medir**, derivados de la muestra: cada
copia desplaza placas y documentos para que las uniones sigan siendo válidas.
No entran a Silver ni a Gold, no se publican como cifras del negocio y se borran
al terminar. GDELT real sí alimenta el análisis.
