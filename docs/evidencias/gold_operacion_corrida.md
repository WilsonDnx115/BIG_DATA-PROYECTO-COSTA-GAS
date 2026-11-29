# Corrida de Gold en modo `operacion`

- **Fecha:** 2026-11-28, 23:43–23:47 hora local (29/11 04:43 UTC)
- **Autor:** Wilson Mirano Rios
- **Que es:** la corrida del tercer modo del job `costagas-gold-conciliacion`. Los otros dos
  (`evento` y `entrenar`) ya se habian ejecutado; este no, y era el unico que faltaba para que la
  Tabla 4.8e tenga filas medidas en vez de huecos.
- **Capa / tabla:** `costagas_gold.fact_operacion` (Iceberg), escrita por `MERGE`.

## La corrida

| Dato | Valor |
|---|---|
| JobRunId | `jr_8811b1a4c88aeccaa375e7cd74c3f8a28669c76119609ba48bb285aecf435c2f` |
| Modo | `operacion` |
| Clase | **FLEX** |
| Estado | SUCCEEDED |
| Tiempo de ejecucion | 232 s (3 min 59 s de reloj) |
| DPUSeconds | 364 |
| Costo | **US$ 0.029322** (364 x 0.29 / 3 600) |

Se eligio FLEX porque es una corrida de medicion, no de operacion con plazo: a US$ 0.29 por
DPU-hora en vez de US$ 0.44, costo un 34 % menos. Entro dentro de la ventana objetivo de 15 min.

## Lo que escribio

`fact_operacion` quedo con **172 filas**, 3 tramos y 11 medidas. Medido con Athena
(`d58018a5-e1a2-4714-bbf1-fa870e67dec4`, 9 631 B y
`5daa1388-c47f-4204-ad31-18210f4a967f`, 10 691 B), filtrando por las particiones `anio` y `mes`:

| Tramo | Medidas | Filas por medida | Ventana |
|---|---|---:|---|
| `facturas` | `descuadres_misma_carga`, `monto_retenido_soles`, `pagos_retenidos_a_tiempo`, `precision_alertas`, `retenciones_innecesarias`, `tiempo_hasta_alerta_min` | 18 | 2022-02 a 2023-07 |
| `unidades` | `kg_bajo_control`, `kg_en_rojo`, `tiempo_hasta_alerta_min`, `unidades_en_rojo` | 14 | 2020-01 a 2021-02 |
| `clientes` | `kg_ventas_revisadas`, `ventas_revisadas` | 3 | 2020-05 a 2024-04 |

Ninguna fila quedo con `valor` nulo: las 172 tienen medida. 68 llevan `nota`.

**Las tres ventanas son distintas y eso es un resultado, no un defecto.** Cada tramo se mide
sobre la cobertura real de su fuente: el tramo de facturas solo puede medirse donde hay cruce
logistica-tesoreria (2022-02 a 2023-07), el de unidades donde hay serie del detector (el piloto,
2020-01 a 2021-02) y el de clientes solo tiene tres meses con ventas por cliente. **No hay una
ventana comun a los tres**, asi que la Tabla 4.8e no admite una columna «total del periodo».

## Limite

Las cifras de `facturas` se calcularon con las **1 796 alertas S12 historicas**, que son las de
la llave sin canonicalizar. Cuando se ejecute el reemplazo descrito en
[s12_alertas_duplicadas.md](s12_alertas_duplicadas.md) y queden 608, **este tramo cambia y hay
que volver a correr `operacion`**. Las cifras de `unidades` y `clientes` no dependen de S12.

## Como repetirla

```bash
aws glue start-job-run --job-name costagas-gold-conciliacion \
  --execution-class FLEX --arguments '{"--modo":"operacion"}'
```

## Costo acumulado

Esta corrida suma a las 16 que lleva [costos.md](costos.md): **17 corridas, 5 697 DPUSeconds y
US$ 0.603967** de Glue. El tope del proyecto es US$ 1.


---

# Segunda corrida: 29/11/2026, tras el reemplazo de S12

La primera corrida calculo el tramo de facturas con las **1 796 alertas S12 historicas**. Tras
canonizar el proveedor y reemplazarlas, quedan **99**
([s12_alertas_duplicadas.md](s12_alertas_duplicadas.md)), asi que ese tramo habia quedado
obsoleto y se volvio a correr.

| Dato | Primera | **Segunda** |
|---|---|---|
| JobRunId | `jr_8811b1a4…` | `jr_0defa5b9aa271da16ad18b17e19bf879343f276c712cf2b9b93225eda0295a67` |
| Estado | SUCCEEDED | **SUCCEEDED** |
| Clase | FLEX | FLEX |
| DPUSeconds | 364 | **346** |
| Costo | US$ 0.029322 | **US$ 0.027872** |

`fact_operacion` quedo con **172 filas** repartidas asi:

| Tramo | Filas | Con valor |
|---|---:|---:|
| `facturas` | 108 | 108 |
| `unidades` | 56 | 56 |
| `clientes` | 8 | 8 |

Ninguna fila sin medida. Las ventanas de cada tramo siguen siendo distintas por la misma razon
de cobertura que la primera corrida: no hay una ventana comun a los tres.

**Este tramo de facturas ya no depende de las alertas historicas.** Si vuelve a cambiar el
conjunto S12, hay que repetirlo otra vez.

## Valores medidos de la segunda corrida

Tramo `facturas`, sumas de la ventana 2022-02 a 2023-07 (18 meses), consulta agregada en Athena
sobre `costagas_gold.fact_operacion`:

| Medida | Numerador | Denominador | Valor |
|---|---:|---:|---:|
| `descuadres_misma_carga` | 96 | 96 | 1.000 |
| `pagos_retenidos_a_tiempo` | 58 | 95 | 0.611 |
| `retenciones_innecesarias` | 4 | 63 | 0.063 |
| `precision_alertas` | 0 | 0 | sin valor: no hay alertas del modelo, S12 opera por regla |
| `monto_retenido_soles` | — | — | no cubierto: la entrada no trae `monto_soles` de las facturas |
| `tiempo_hasta_alerta_min` | — | — | no cubierto: la entrada no trae el registro de cargas |

Los tramos `unidades` (2 066 460 kg en rojo de 75 295 635 kg bajo control, 2.7 %, y 54
unidades-mes en rojo, 2020-01 a 2021-02) y `clientes` (461 ventas y 331 767 kg revisados) no
dependen de S12 y quedaron iguales.
