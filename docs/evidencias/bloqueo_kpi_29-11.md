# Qué KPI se publica hoy, y con cuánta cobertura

- **Fecha:** 2026-11-29
- **Responsable:** Oftcher Anghelo Alcántara Pérez (Calidad y documentación)
- **Procedencia:** los 26 archivos de `s3://costagas-trujillo-lake-upao-g4-2026/silver/_control/`,
  leídos con el perfil de gobierno (solo lectura), pasados por `calidad_silver.bloqueos`.
- **Aplica** el [ADR 0033](../adr/0033-cobertura-de-atribucion-no-bloquea.md) y responde lo que
  Ingeniería de datos pidió en [`avance_wilson_2026-11-28.md`](../coordinacion/avance_wilson_2026-11-28.md).

## Las fuentes que no alcanzan su meta

| Tabla | Fuente | Meta | Medido |
|---|---|---|---|
| `gastos` | `gastos_flota_2020` | `META_PLACA_VALIDA` (0.98) | `placa_valida` **0.9469** |
| `unidades` | `relacion_unidades` | `META_PLACA_VALIDA` | `placa_valida` **0.8010** |
| `unidades` | `soat_2020` | `META_PLACA_VALIDA` | `placa_valida` **0.8367** |
| `ventas_unidad_mes` | `ventas_flota_2021` | `META_PLACA_VALIDA` | `kg_con_placa_valida` **0.7368** |
| `pedidos_proveedor` | `pedidos_primax` | `META_KG_EN_RANGO` (0.99) | `kg_positivo` **0.2352** |
| `pedidos_proveedor` | `pedidos_petroperu` | `META_KG_EN_RANGO` | `kg_positivo` **0.5926** |
| `pedidos_proveedor` | `pedidos_solgas` | `META_KG_EN_RANGO` | `kg_positivo` **0.9135** |

`OTROS GASTOS` y `CO01` no aparecen: están declaradas `placa: no_aplica` en el contrato, no tienen
columna de placa y `fuentes_sin_placa()` las exime. Medirlas contra esa meta habría sido un
bloqueo falso, y ya estaba resuelto.

## El resultado por KPI

| KPI | Estado | Cobertura | Por qué |
|---|---|---|---|
| KPI 1 | publicado | — | sus fuentes cumplen |
| KPI 2 | publicado | — | sus fuentes cumplen |
| KPI 3 | **bloqueado** | — | `pedidos_proveedor` incumple `META_KG_EN_RANGO`: el kilaje no se puede usar, y eso no es cobertura |
| KPI 4 | **publicado con cobertura** | **0.7368** | lo limita `ventas_flota_2021`; `gastos` cubre 0.9469 y `unidades` 0.8010 |
| KPI 5 | **publicado con cobertura** | **0.8010** | lo limita `relacion_unidades` |

Antes del ADR 0033 los tres últimos salían igual de bloqueados, y el tablero mostraba «sin dato»
para los tres. Ahora el KPI 3 sigue bloqueado por una razón distinta de los otros dos, y esa
diferencia es el punto: en el KPI 3 falta el dato, en el KPI 4 y el 5 falta cobertura.

## Qué significa cada cobertura

**KPI 4, cobertura 0.7368.** Se calcula sobre las unidades-mes cuya placa se pudo validar. El
26.32 % restante son filas que no se pueden atribuir a una unidad: pasan a nulo y se cuentan, no
se reparten ni se imputan. La cifra que se publique **tiene que ir con esa etiqueta**.

**KPI 5, cobertura 0.8010.** Igual, limitada por las placas de `relacion_unidades`.

## Lo que sube la cobertura

No es trabajo de calidad, es de origen: las placas de `relacion_unidades` (80.10 %), `soat_2020`
(83.67 %) y `ventas_flota_2021` (73.68 %). Cuando mejoren, la etiqueta lo refleja sola, sin tocar
código. Mientras tanto, lo publicado es cierto y dice sobre cuánto.

## Cómo se reproduce

```powershell
aws s3 cp s3://costagas-trujillo-lake-upao-g4-2026/silver/_control/ .\_control\ --recursive --profile costagas-gobierno
```

Y sobre esa carpeta, `calidad_silver.construir` y después `calidad_silver.bloqueos`. En AWS lo
corre el job de Gold, que escribe la tabla `calidad_silver` en Gold (26 filas al 29/11).

## Lo que esto no dice

No dice que el KPI 4 esté bien calculado: dice que **se puede publicar** y con qué cobertura.
Que el número sea correcto lo sostienen la conciliación y las pruebas de Gold, no este documento.
Tampoco dice que las 4 083 alertas de `fact_alerta` sean pérdidas: siguen siendo candidatas a
revisión documental.
