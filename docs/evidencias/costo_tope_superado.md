# El tope de US$ 1 se supero: medicion de cierre del 29/11/2026

- **Fecha de la medicion:** 2026-11-29, 21:35 (Lima). La corrida 36 del job de Gold es la de la
  cadena por evento (535 DPU-s, STANDARD, US$ 0.065; [cadena_por_evento.md](cadena_por_evento.md)) y
  la 37, el segundo `entrenar` del S12 (FLEX, US$ 0.090;
  [s12_segundo_entrenamiento.md](s12_segundo_entrenamiento.md)). Mediciones anteriores de la misma
  noche: 35 corridas y US$ 1.669; 36 y US$ 1.735. Sustituye a la medicion de las 13:30 del mismo dia,
  que daba 32 corridas y US$ 1.4440: despues hubo mas corridas.
- **Que es:** la suma de **todas** las corridas de los dos jobs de Glue que AWS reporta con
  `DPUSeconds`, leida con `aws glue get-job-runs`. **No es una estimacion.**
- **Formula:** `DPUSeconds x tarifa por DPU-hora / 3 600`. Tarifas del plan: STANDARD US$ 0.44,
  FLEX US$ 0.29.
- **Costo de medirlo:** US$ 0.00.

## La cifra de cierre

| Job | Corridas | STANDARD (DPU-s) | FLEX (DPU-s) | Costo (US$) |
|---|---:|---:|---:|---:|
| `costagas-gold-conciliacion` | 37 | 6 714 | 10 779 | 1.689 |
| `costagas-externos` | 4 | 0 | 1 577 | 0.127 |
| **Total Glue medido** | **41** | **6 714** | **12 356** | **1.816** |

De las 37 corridas del job de Gold, **17 no terminaron en SUCCEEDED** (14 fallos, dos TIMEOUT y una
detenida). Esas corridas cuestan lo mismo que las buenas y son la mayor parte del exceso.

**El tope del proyecto es US$ 1.00.** Se supero en **US$ 0.816**, un **82 % por encima**.

## Las dos cifras que pide el informe

El gasto total no es el costo del sistema: mezcla desarrollo con operacion. Se reportan separadas.

### Costo de operacion: lo que cuesta procesar una entrega

Una corrida del modo `evento`, que es lo que ejecuta el sistema cuando llega una entrega nueva.
Medido sobre las corridas `evento` que terminaron bien: entre 436 y 523 DPU-segundos en clase
STANDARD.

| Concepto | Medida | Costo (US$) |
|---|---:|---:|
| Una corrida `evento` (480 DPU-s, STANDARD) | 480 DPU-s | **0.059** |
| Lambda de ingesta y limpieza | dentro de la capa gratuita | 0.000 |
| S3 y Athena de la corrida | pocos MB, consultas filtradas por particion | menos de 0.001 |
| **Costo de operacion por entrega** | | **≈ US$ 0.06** |

### Costo de desarrollo y pruebas: el total real

**US$ 1.816** en Glue, mas las consultas de Athena de las mediciones, que suman centavos de centavo
porque todas filtran por `anio` y `mes`. Incluye las 17 corridas que no terminaron bien, los dos
TIMEOUT del entrenamiento y las repeticiones que exigieron los dos defectos del cruce S12.

## Por que se supero, sin adornos

1. **El cruce S12 no emparejaba ninguna factura.** La llave incluia el nombre del proveedor y cada
   fuente lo escribe distinto, asi que todo caia en `solo_logistica` o `solo_tesoreria` y el
   clasificador no tenia clase negativa. Descubrirlo y corregirlo costo varias corridas de
   `entrenar` que no podian terminar.
2. **La tabla de modelado no aplicaba la ventana de S12**, asi que entraba el piloto 2020, donde
   tesoreria no tiene datos, con unas 464 etiquetas positivas falsas.
3. **Dos TIMEOUT del modo `entrenar`** de 1 736 y 1 739 DPU-segundos, que juntos valen US$ 0.28.

## Como se interpreta

El riesgo **«El gasto en AWS supera US$ 1»** esta previsto en la tabla de riesgos del informe con
probabilidad media. Se materializo. La regla del proyecto sigue siendo gastar lo minimo posible, y lo
que el sistema cuesta operar son **US$ 0.06 por entrega**: el exceso es el precio de encontrar y
corregir dos defectos de modelado que, sin estas corridas, habrian llegado a la sustentacion.

## Como repetir la medicion

```
aws glue get-job-runs --job-name costagas-gold-conciliacion --profile costagas-titular \
  --region us-east-2 --max-items 100 --query 'JobRuns[].[ExecutionClass,DPUSeconds,JobRunState]'
```

Lo mismo con `costagas-externos`, y se suma por clase con su tarifa.
