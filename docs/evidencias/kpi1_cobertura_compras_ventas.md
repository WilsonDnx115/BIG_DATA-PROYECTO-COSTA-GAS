# Por que el KPI 1 casi no tiene meses comparables

- **Fecha:** 2026-11-29 (UTC)
- **Autor:** Wilson Mirano Rios
- **Que es:** la causa, medida en Athena, de que el tablero descarte 56 de 57 meses del
  KPI 1 y del KPI 2. **No es un defecto del calculo**: es la cobertura de las dos fuentes.
- **Capa:** `costagas_silver.compras_glp`, `costagas_silver.ventas_detalle` y
  `costagas_gold.fact_balance_planta`.
- **Costo:** US$ 0.00. Cinco consultas agregadas, menos de 31 KB escaneados en total.

## Lo que se vio primero

Con el tablero ya leyendo de Athena, el KPI 1 mostraba **99.5 %** como indicador principal.
Ese valor sale **identico en 56 de 57 meses**, porque no mide nada: es `1 - 0.005`, la merma
tecnica supuesta de `config.py`. Cuando `kg_vendidos = 0`, la diferencia bruta es todo lo
comprado y el cociente se vuelve constante.

| Producto | Meses | Con `kg_vendidos = 0` | `pct_no_explicado` medio | `mes_completo` |
|---|---:|---:|---:|---:|
| GLP-E | 24 | 22 | 0.9950 | 0 |
| GLP-G | 31 | 29 | 0.9842 | 1 |
| NC PRIMAX | 1 | 1 | 0.9950 | 0 |
| SIN_CLASIFICAR | 1 | 1 | 0.9950 | 0 |

Consultas `251deaeb-6c83-4128-bc26-251410406121` y `f695c9fb-0272-4303-be89-e9a556fa7e7d`.

## La causa: las dos fuentes no cubren los mismos anios

| Tabla Silver | Anios con filas |
|---|---|
| `compras_glp` | **2020** (429), **2022** (670), **2023** (396) |
| `ventas_detalle` | **2020** (4 432), **2021** (7 579) |

**El unico anio en que las dos coinciden es 2020.** En 2021 hay ventas sin compras; en 2022 y
2023, compras sin ventas. Un balance de planta necesita los dos lados del mismo mes, asi que
fuera de 2020 **no hay balance posible**, y lo que se publicaba en esos meses era la ausencia
de una fuente presentada como una medicion.

## Y en 2020 tampoco cuadran los universos

| Producto | Anio | kg comprados | kg vendidos | Razon |
|---|---|---:|---:|---:|
| GLP-E | 2020 | 1 886 370 | 455 800 | 4.1x |
| GLP-G | 2020 | 7 821 430 | 225 211 | 34.7x |

Comprar 35 veces lo que se vende, sostenido once meses, no es una perdida: es que las dos
tablas **no miden el mismo universo**. `compras_glp` recoge el abastecimiento de la planta y
`ventas_detalle` sale de las hojas de venta de la flota, que son una parte de la salida. Es
el mismo error de nivel que la regla del proyecto prohibe en las unidades —no restar compras
de cisternas contra ventas de reparto— aplicado aqui a la planta entera.

## Consecuencia

1. **El KPI 1 y el KPI 2 solo podrian calcularse sobre 2020**, y aun ahi harian falta las
   ventas totales de planta, que la entrega no trae separadas de las de flota.
2. El tablero ya no los publica fuera de `mes_completo`
   ([PR #55](https://github.com/WilsonDnx115/BIG_DATA-PROYECTO-COSTA-GAS/pull/55)); con la
   cobertura de hoy eso deja las dos tarjetas en «sin dato», con el motivo escrito en el panel.
3. **Esto no se arregla con codigo.** O aparece una fuente de ventas a nivel de planta, o los
   dos indicadores se declaran no publicables con esta causa.

## Lo que esta medicion no dice

No dice que no haya perdidas. Dice que **el balance de planta no es el instrumento** para
medirlas con las fuentes de esta entrega. El KPI 3 (96.2 %), el semaforo y las senales por
unidad no dependen de este cruce y siguen midiendo sobre cobertura real.

## Como repetirla

```sql
SELECT anio, count(*) FROM costagas_silver.compras_glp   GROUP BY anio ORDER BY anio;
SELECT anio, count(*) FROM costagas_silver.ventas_detalle GROUP BY anio ORDER BY anio;
SELECT producto, anio, sum(kg_comprados), sum(kg_vendidos), count(*)
  FROM costagas_gold.fact_balance_planta
 WHERE anio BETWEEN 2019 AND 2026 GROUP BY producto, anio ORDER BY producto, anio;
```
