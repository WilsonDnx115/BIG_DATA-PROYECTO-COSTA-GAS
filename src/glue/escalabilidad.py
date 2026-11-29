"""Prueba de escalabilidad en Glue (informe, 3.7 y Tabla 3.11; ADR 0029).

Mide el patrón MapReduce de `mapreduce_sql` sobre Silver real (`compras_glp` y
`ventas_detalle`) multiplicado dentro de Spark por 1, 10, 100 y 1 000, con las dos
vías del curso: Spark SQL (`construir`) y RDD (`mapear_reducir_rdd`). La misma
corrida se lanza con 2 y con 5 trabajadores G.1X; la diferencia de tiempos es el
escalado horizontal.

La réplica se hace en el clúster con un `crossJoin` contra `range(factor)`: no se
escribe ninguna copia en el lago y Silver no cambia. Cada medición fuerza el
cálculo completo con el formato `noop`, que ejecuta el plan sin escribir.

Salida: un JSON en `gold/_escalabilidad/trabajadores=<n>/corrida=<fecha>.json` con
filas, segundos por vía, igualdad de totales y las cuatro etapas del plan físico.
"""
from __future__ import annotations

import time

FACTORES = (1, 10, 100, 1000)
# Las cuatro etapas del patrón en el plan físico (ADR 0029, CLAUDE.md).
ETAPAS = {
    "map_project_filter": ("Project", "Filter"),
    "combiner_hashaggregate_parcial": ("partial_sum",),
    "shuffle_exchange_hashpartitioning": ("Exchange hashpartitioning",),
    "reduce_hashaggregate_final": ("HashAggregate(keys=[producto",),
}


def replicar(df, factor: int):
    """`df` repetido `factor` veces en el clúster, con sus columnas originales."""
    if factor < 1:
        raise ValueError("el factor de réplica debe ser al menos 1")
    if factor == 1:
        return df
    spark = df.sparkSession
    return df.crossJoin(spark.range(factor).withColumnRenamed("id", "_copia")).drop("_copia")


def etapas_mapreduce(plan: str) -> dict:
    """Qué etapas del patrón aparecen en el texto del plan físico."""
    return {nombre: any(marca in plan for marca in marcas) for nombre, marcas in ETAPAS.items()}


def _plan_fisico(df) -> str:
    return df._jdf.queryExecution().executedPlan().toString()  # noqa: SLF001


def medir_factor(spark, compras, ventas, factor: int) -> dict:
    """Tiempos de la vía SQL y de la vía RDD sobre Silver multiplicado por `factor`."""
    from pyspark.sql import functions as F  # noqa: PLC0415

    from src.glue import mapreduce_sql  # noqa: PLC0415

    c, v = replicar(compras, factor), replicar(ventas, factor)
    pares = mapreduce_sql.mapear(spark, c, v)
    n_pares = pares.count()

    inicio = time.perf_counter()
    balance = mapreduce_sql.construir(spark, c, v)
    balance.write.format("noop").mode("overwrite").save()
    seg_sql = time.perf_counter() - inicio
    plan = _plan_fisico(balance)

    inicio = time.perf_counter()
    rdd = mapreduce_sql.mapear_reducir_rdd(spark, c, v)
    grupos_rdd = rdd.count()
    seg_rdd = time.perf_counter() - inicio

    (total_sql,) = balance.agg(F.sum("kg_neto")).take(1)[0]
    total_rdd = rdd.values().sum()
    return {"factor": factor, "filas_compras": c.count(), "filas_ventas": v.count(),
            "pares_map": n_pares, "grupos_sql": balance.count(), "grupos_rdd": grupos_rdd,
            "segundos_sql": round(seg_sql, 2), "segundos_rdd": round(seg_rdd, 2),
            "totales_iguales": abs((total_sql or 0.0) - (total_rdd or 0.0)) < 1e-6 * max(1.0, abs(total_rdd or 0.0)),
            "etapas_plan": etapas_mapreduce(plan)}


def medir(spark, compras, ventas, factores=FACTORES) -> dict:
    """Todas las mediciones, con el paralelismo del clúster que las hizo."""
    sc = spark.sparkContext
    return {"paralelismo": sc.defaultParallelism,
            "executors": sc._jsc.sc().getExecutorMemoryStatus().size() - 1,  # noqa: SLF001
            "mediciones": [medir_factor(spark, compras, ventas, f) for f in factores]}
