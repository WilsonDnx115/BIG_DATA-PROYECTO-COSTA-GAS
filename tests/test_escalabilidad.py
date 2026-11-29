"""Prueba de escalabilidad (Tabla 3.11): réplica en el clúster, plan físico y modo del job."""
import pandas as pd
import pytest

from src.glue import escalabilidad, gold_job

PLAN = """AdaptiveSparkPlan isFinalPlan=true
+- HashAggregate(keys=[producto#1, anio#2, mes#3], functions=[sum(kg_firmado#4)])
   +- Exchange hashpartitioning(producto#1, anio#2, mes#3, 8)
      +- HashAggregate(keys=[producto#1, anio#2, mes#3], functions=[partial_sum(kg_firmado#4)])
         +- Project [producto#1, anio#2, mes#3, kg_firmado#4]
            +- Filter isnotnull(kg#5)"""


def test_etapas_mapreduce_reconoce_las_cuatro():
    assert escalabilidad.etapas_mapreduce(PLAN) == dict.fromkeys(escalabilidad.ETAPAS, True)


def test_etapas_mapreduce_sin_shuffle():
    etapas = escalabilidad.etapas_mapreduce("HashAggregate(keys=[producto#1], functions=[sum(x)])")
    assert etapas["shuffle_exchange_hashpartitioning"] is False


def test_factores_de_valida():
    assert gold_job.factores_de("1,10, 100") == (1, 10, 100)
    for malo in ("", "0,10", "-1"):
        with pytest.raises(ValueError):
            gold_job.factores_de(malo)


def test_modo_escala_esta_en_el_despacho_y_los_argumentos():
    assert "escala" in gold_job.MODOS and gold_job.DESPACHO["escala"] is gold_job.modo_escala
    a = gold_job.argumentos(["--modo", "escala", "--factores", "1,10", "--trabajadores", "5"])
    assert (a.modo, a.factores, a.trabajadores) == ("escala", "1,10", 5)


def test_replicar_multiplica_las_filas_sin_columnas_nuevas(spark):
    df = spark.createDataFrame(pd.DataFrame({"a": [1, 2, 3]}))
    r = escalabilidad.replicar(df, 10)
    assert r.count() == 30 and r.columns == ["a"]
    assert escalabilidad.replicar(df, 1) is df
    with pytest.raises(ValueError):
        escalabilidad.replicar(df, 0)


def test_medir_sql_y_rdd_dan_los_mismos_totales_y_el_plan_trae_las_cuatro_etapas(spark):
    c = spark.createDataFrame([(100.0, 50.0, None, None, 2020, 1), (None, None, 30.0, "GLP-G", 2020, 2)],
                              "kg_glp_e double, kg_glp_g double, kg double, tipo string, anio int, mes int")
    v = spark.createDataFrame([("GLP 10 KG", True, 10.0, 2020, 1), ("GRANEL", True, 5.0, 2020, 2)],
                              "articulo string, es_glp boolean, kg double, anio int, mes int")
    r = escalabilidad.medir(spark, c, v, (1, 10))
    uno, diez = r["mediciones"]
    assert (uno["pares_map"], diez["pares_map"]) == (5, 50)
    assert uno["totales_iguales"] and diez["totales_iguales"]
    assert uno["grupos_sql"] == uno["grupos_rdd"] == diez["grupos_sql"]
    assert all(uno["etapas_plan"].values())
