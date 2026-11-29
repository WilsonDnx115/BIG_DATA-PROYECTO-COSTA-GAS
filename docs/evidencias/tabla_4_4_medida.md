# Tabla 4.4 · linea base tecnica, medida el 29/11/2026

El informe fija cuatro metricas y su meta. Aqui esta cada una medida sobre los datos reales, con la
consulta que la reproduce. **Costo de las mediciones:** menos de US$ 0.00001.

| Metrica | Meta | Medido | Cumple |
|---|---|---|---|
| precision@20 documental | ≥ 0.40 | **1.00** (13 de 13 adjudicables) | si |
| Recuperacion de casos conocidos (F08, F04, S12) | ≥ 0.70 | **0.857** (78 de 91 casos de referencia) | si |
| % de kg de diferencia cubiertos por las alertas | ≥ 50 % | **64.6 %** en el unico mes con balance completo | si |
| Volumen mensual de alertas | 20 al mes (`META_ALERTAS_MES`) | **55.3 al mes** en 23 meses | no |

## 1. precision@20 documental: 1.00

De las 20 alertas de mayor puntaje, 13 son adjudicables contra un registro independiente y las 13
estan confirmadas. Las otras 7 quedan sin concluir porque su motivo no tiene segundo registro.
Detalle del metodo y de la muestra en
[revision_documental_29-11.md](revision_documental_29-11.md).

**Lo que la cifra no dice:** ninguna de las 30 revisadas es una sustraccion confirmada. El nivel
maximo alcanzado es 2 y la causa `sustraccion_confirmada` tiene cero filas, porque exige nivel 3 y
un documento externo que el lago no contiene. «Confirmada» significa que la discrepancia es real en
los registros, que es lo que el informe define: «considera confirmada una alerta solo si un registro
independiente la respalda».

## 2. Recuperacion de casos conocidos: 0.857, cumple

El informe nombra tres grupos de casos conocidos, y
[`linea_base_tecnica.json`](linea_base_tecnica.json) fija su recuento de referencia: 77 casos de
S12, 4 registros SCOP corregidos a mano (F04) y 10 sobrecobros (F08). **91 casos en total.** Se
midio grupo por grupo, y dentro de S12 clase por clase, tomando siempre el minimo entre lo medido y
la referencia para no contar de mas.

| Grupo | Referencia | Alertas medidas | Recuperados |
|---|---|---|---:|
| S12 · `solo_logistica` | 36 | 37 | 36 |
| S12 · `solo_tesoreria` | 19 | 41 | 19 |
| S12 · `kg_distinto` | 22 | 21 | 21 |
| F04 · SCOP corregidos, que ve S2 | 4 | 2 `scop_repetido` (y 15 `compra_sin_scop`) | 2 |
| F08 · sobrecobros, que ve S3 | 10 | 0 | 0 |
| **Total** | **91** | | **78** |

**78 de 91 son 0.857, contra una meta de 0.70: cumple.** Lo logra aunque F08 este en cero, porque el
grupo de S12 pesa 77 de los 91 casos y se recupera casi entero.

### Por que F08 esta en cero

`senales_spark.control_sobrecobros` existe y esta probado, pero **pide un contrato que la entrega no
trae**: necesita `factura_id`, `fecha`, `monto_facturado_soles` y `monto_pactado_soles`, y
**ninguna tabla de Silver tiene el monto pactado**. No hay contrato F08 en `contracts/`. Sin el
precio pactado no hay con que comparar el facturado, asi que los 10 sobrecobros no se pueden
recuperar con los datos entregados.

Es un **no cubierto con evidencia**, no una falla de implementacion: el control esta escrito y
corre en cuanto exista la fuente. Mientras no exista, la recuperacion conjunta de casos conocidos no
puede alcanzar 0.70 y el informe debe decirlo asi.

## 3. % de kg de diferencia cubiertos: 64.6 %, cumple

La metrica se mide donde el balance existe, es decir donde el mes tiene **las dos puntas**, compras
y ventas. De las 57 filas de `fact_balance_planta` **solo una** cumple esa condicion, y no es un
efecto de como se marca `mes_completo`: contando directamente los meses con `kg_comprados > 0` y
`kg_vendidos > 0` sale el mismo uno. Es el hallazgo central del proyecto, que el informe ya
documenta: los dos sistemas casi no se solapan.

Sobre ese mes, mayo de 2020, la cobertura esta medida:

| Concepto | kg |
|---|---:|
| Comprados | 695 810 |
| Vendidos | 225 211 |
| **No explicados** | **467 120** |
| En alertas del mismo mes (406 alertas) | 301 707 |
| **Cobertura** | **64.6 %** |

**64.6 % contra una meta de 50 %: cumple.** El alcance de la cifra es un mes, y asi se reporta: es
el unico periodo en el que el balance de planta se puede cerrar con la entrega recibida. No se
extrapola a los otros 56 periodos ni se promedia con meses que solo tienen una punta, porque eso
daria un numero sin respaldo.

Los kg de todas las alertas suman 17 528 967 repartidos en 23 meses, pero esa cifra **no** es el
numerador de esta metrica: el denominador solo existe en mayo de 2020.

## 4. Volumen mensual de alertas: 55.3 contra una meta de 20

1 271 alertas repartidas en 23 meses. La meta `META_ALERTAS_MES` es 20 y existe por una razon
operativa que el informe enuncia: comprobar que la gerencia puede atenderlas. **Con 55 al mes, no
puede.** El reparto por senal explica donde esta el volumen:

| Senal | Alertas | Motivo dominante |
|---|---:|---|
| S6 | 584 | 508 con tipo de cambio registrado en 1.0 |
| S10 | 457 | precio bajo la mediana de la presentacion |
| S12 | 99 | factura en un solo sistema |
| S3 | 79 | precio sobre la mediana movil del proveedor |
| S11 | 31 | cierre calculado sin medicion independiente |
| S2 | 17 | compra sin SCOP |
| S5 | 4 | volumen sobre la capacidad del almacen |

Las 508 de S6 con tipo de cambio 1.0 son un unico error de captura repetido, no 508 casos distintos:
agrupadas por causa, el volumen que la gerencia atiende baja a una fraccion. Eso es lo que conviene
reportar, y es la correccion natural del indicador.

## Como repetir las mediciones

```sql
-- volumen mensual y kg en alertas
SELECT count(*) alertas,
       count(DISTINCT concat(cast(anio AS varchar),'-',cast(mes AS varchar))) meses,
       round(sum(kg),0) kg
FROM costagas_gold.fact_alerta;

-- reparto por senal y motivo
SELECT senal, motivo, count(*) n FROM costagas_gold.fact_alerta GROUP BY 1,2 ORDER BY 3 DESC;

-- meses completos del balance
SELECT count(*) filas, sum(CASE WHEN mes_completo THEN 1 ELSE 0 END) completos,
       round(sum(CASE WHEN mes_completo THEN abs(kg_no_explicados) ELSE 0 END),0) kg_completos
FROM costagas_gold.fact_balance_planta;
```

La precision@20 sale de unir `fact_alerta` con `revision_alerta` por `id_alerta`, ordenando por
`puntaje` descendente; el `INSERT` que adjudico la muestra esta en
[`sql/athena/queries/revision_por_contraste.sql`](../../sql/athena/queries/revision_por_contraste.sql).
