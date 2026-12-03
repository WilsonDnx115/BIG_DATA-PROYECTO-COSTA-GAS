"""W04: esqueleto del job de Gold y MERGE idempotente en Iceberg."""
from __future__ import annotations

from types import SimpleNamespace

import pytest

from src.glue import gold_job, iceberg

LLAVES = ["producto", "anio", "mes"]


class SparkFalso:
    """Solo responde `table()`: basta para comprobar cómo se arma el nombre."""

    def __init__(self):
        self.pedidas = []

    def table(self, nombre):
        self.pedidas.append(nombre)
        return nombre


def test_argumentos_por_defecto_y_los_de_glue():
    a = gold_job.argumentos(["--JOB_NAME", "costagas-gold-conciliacion"])
    assert a.modo == "evento"

    a = gold_job.argumentos(["--modo", "operacion", "--lake_uri", "s3://lago/op"])
    assert (a.modo, a.lake_uri) == ("operacion", "s3://lago/op")


def test_modo_invalido():
    with pytest.raises(SystemExit):
        gold_job.argumentos(["--modo", "otro"])


def test_leer_silver_usa_el_catalogo():
    s = SparkFalso()
    gold_job.leer_silver(s, "compras_glp")
    gold_job.leer_silver(s, "otra_base.ventas_detalle")
    assert s.pedidas == ["costagas_silver.compras_glp", "otra_base.ventas_detalle"]


def test_cada_modo_tiene_su_funcion_y_sus_pendientes():
    assert set(gold_job.DESPACHO) == set(gold_job.MODOS)
    assert gold_job.PENDIENTES["entrenar"] == []          # entrena, registra y promueve
    assert [p for p in gold_job.PENDIENTES["operacion"] if "W18" in p]   # falta la Lambda de entregas
    assert gold_job.LLAVE_OPERACION == ("anio", "mes", "tramo", "medida")


def test_el_modo_evento_ya_no_tiene_pendientes_de_hechos():
    for hecho in ("W05", "W06", "W07"):
        assert not [p for p in gold_job.PENDIENTES["evento"] if hecho in p]


def test_nombre_califica_la_tabla():
    assert iceberg.nombre("fact_alerta") == "glue_catalog.costagas_gold.fact_alerta"
    assert iceberg.nombre("otro.base.tabla") == "otro.base.tabla"


def test_escribir_merge_exige_las_llaves():
    class DF:
        columns = ["producto", "kg"]

    with pytest.raises(ValueError, match="llaves"):
        iceberg.escribir_merge(None, DF(), "fact_balance_planta", ["producto", "anio"])
    with pytest.raises(ValueError, match="al menos una llave"):
        iceberg.escribir_merge(None, DF(), "fact_balance_planta", [])


def _balance(spark, filas):
    return spark.createDataFrame(
        filas, "producto string, anio int, mes int, kg_comprados double"
    )


def test_merge_dos_veces_deja_una_fila_por_llave(spark_iceberg):
    """Idempotencia: reprocesar un mes actualiza su fila, no la duplica."""
    tabla = "fact_balance_planta"
    primera = _balance(spark_iceberg, [("GLP-E", 2020, 1, 100.0), ("GLP-G", 2020, 1, 50.0)])
    iceberg.escribir_merge(spark_iceberg, primera, tabla, LLAVES, base="pruebas")

    segunda = _balance(spark_iceberg, [("GLP-E", 2020, 1, 180.0), ("GLP-E", 2020, 2, 70.0)])
    iceberg.escribir_merge(spark_iceberg, segunda, tabla, LLAVES, base="pruebas")

    completo = iceberg.nombre(tabla, base="pruebas")
    assert spark_iceberg.table(completo).count() == 3          # no se duplico la llave repetida
    fila = (spark_iceberg.table(completo)
            .where("producto = 'GLP-E' AND anio = 2020 AND mes = 1").take(1))
    assert fila[0]["kg_comprados"] == 180.0                    # se actualizo con el valor nuevo


def test_instantanea_actual(spark_iceberg):
    assert iceberg.instantanea_actual(spark_iceberg, "no_existe", base="pruebas") is None
    iceberg.escribir_merge(spark_iceberg, _balance(spark_iceberg, [("GLP-E", 2021, 3, 10.0)]),
                           "fact_instantanea", LLAVES, base="pruebas")
    assert isinstance(iceberg.instantanea_actual(spark_iceberg, "fact_instantanea",
                                                 base="pruebas"), int)


# --- WR06: las senales de regla dentro del job --------------------------------

TODAS = ("compras", "unidades", "tesoreria", "tc", "unidad_mes", "produccion", "ventas_detalle",
         "distribuidores", "puente_clientes")


def test_con_todas_las_entradas_se_calculan_las_siete_senales_de_regla():
    calculables, omitidas = gold_job.senales_calculables(set(TODAS))

    assert calculables == list(gold_job.ENTRADAS_SENAL)
    assert omitidas == {}


def test_ninguna_senal_se_pierde_por_el_camino():
    """O se calcula, o queda omitida con su motivo. Nunca desaparece sin decirlo."""
    for disponibles in ((), ("compras",), ("compras", "tc"), TODAS):
        calculables, omitidas = gold_job.senales_calculables(set(disponibles))

        assert set(calculables) | set(omitidas) == set(gold_job.ENTRADAS_SENAL)
        assert not set(calculables) & set(omitidas)
        assert all(omitidas.values()), "una senal omitida sin motivo"


def test_lo_que_falta_hoy_dice_a_quien_le_toca():
    """S7 y S9 esperan unidad_mes; S11 ya tiene producción Silver."""
    _, omitidas = gold_job.senales_calculables({"compras", "unidades", "tesoreria", "tc", "produccion",
                                                "ventas_detalle", "distribuidores", "puente_clientes"})

    assert set(omitidas) == {"S7", "S9"}
    assert omitidas["S7"] == "falta unidad_mes"
    assert omitidas["S9"] == "falta unidad_mes"
    calculables, omitidas = gold_job.senales_calculables(set(TODAS))
    assert "S11" in calculables and "S11" not in omitidas


def test_cada_senal_declarada_existe_en_senales_spark():
    from src.glue import senales_spark

    for senal in gold_job.ENTRADAS_SENAL:
        assert callable(gold_job.FUNCIONES_SENAL.get(senal) or getattr(senales_spark, senal.lower()))
    # S5 y S10 corren sobre Silver, no sobre la muestra antigua
    assert gold_job.FUNCIONES_SENAL == {"S5": senales_spark.s5_distribuidores, "S10": senales_spark.s10_ventas}


def test_sin_ninguna_entrada_no_se_escribe_una_tabla_vacia():
    """Cero alertas por falta de fuentes se veria igual que cero alertas reales."""
    alertas, omitidas = gold_job.alertas_de_regla({})

    assert alertas is None
    assert set(omitidas) == set(gold_job.ENTRADAS_SENAL)


def test_la_tabla_de_alertas_se_mezcla_por_el_id_y_no_por_la_fecha():
    """Con otra llave, la misma alerta en dos corridas quedaria duplicada."""
    assert gold_job.LLAVE_ALERTA == ("id_alerta",)


def test_lo_que_escribe_el_job_es_el_esquema_del_ddl_de_fact_alerta():
    """El contrato de las senales mas `probabilidad`, que el DDL declara y W11 llena."""
    from src.common import schemas
    from tests.test_ddl_gold import columnas as columnas_ddl
    from tests.test_ddl_gold import ddl

    esperadas = schemas.CONTRATOS["fact_alerta_base"].columnas() + ["probabilidad"]

    assert sorted(columnas_ddl(ddl("fact_alerta"))) == sorted(esperadas)


def test_el_modo_evento_ya_no_tiene_pendiente_el_calculo_de_las_senales():
    pendientes = " ".join(gold_job.PENDIENTES["evento"])

    assert "W12" not in pendientes                 # las alertas de regla ya se escriben
    assert "WR11" not in pendientes                # la probabilidad del modelo ya se escribe
    assert "W07" not in pendientes                 # fact_unidad_mes entro con el PR #32
    assert pendientes == ""                        # al modo evento no le queda ninguno


def test_modelo_factura_se_persiste_con_la_llave_natural(monkeypatch):
    from src.glue import modelo_factura

    class DF:
        columns = list(modelo_factura.COLUMNAS)

        def select(self, *columnas):
            assert list(columnas) == list(modelo_factura.COLUMNAS)
            return self

    entradas = DF()
    llamado = {}
    monkeypatch.setattr(gold_job, "deduplicar_facturas", lambda df: df)
    monkeypatch.setattr(gold_job.iceberg, "escribir_merge",
                        lambda spark, df, tabla, llave: llamado.update(
                            spark=spark, df=df, tabla=tabla, llave=llave) or "tabla")

    assert gold_job.paso_modelo_factura(object(), object(), facturas=entradas) == "tabla"
    assert llamado["tabla"] == "modelo_factura" and llamado["llave"] == ("factura_id",)


def test_tabla_de_modelado_entrega_una_fila_por_factura(monkeypatch):
    """Entrenar y puntuar usan la misma tabla deduplicada que escribe Gold."""
    from src.glue import modelo_factura

    monkeypatch.setattr(gold_job, "entradas_de_senales",
                        lambda spark, args: {"compras": "c", "tesoreria": "t", "tc": "tc"})
    monkeypatch.setattr(gold_job, "leer_silver", lambda spark, tabla: f"silver:{tabla}")
    monkeypatch.setattr(gold_job, "resumen_tc", lambda tc: "diagnostico")
    monkeypatch.setattr(modelo_factura, "construir", lambda *a, **k: ("con_repetidas", a, k))
    monkeypatch.setattr(gold_job, "deduplicar_facturas", lambda df: ("deduplicada", df))
    monkeypatch.setattr(gold_job, "materializar", lambda df: df)
    r = gold_job.tabla_de_modelado(object(), object(), "2026-11-29")
    assert r[0] == "deduplicada" and r[1][0] == "con_repetidas"
    assert r[1][2] == {"tc": "tc", "unidades": "silver:unidades"}


def test_resumen_tc_dice_si_falta_la_interfaz():
    assert gold_job.resumen_tc(None) == "sin interfaz"


def test_resumen_tc_cuenta_dias_y_rango(spark):
    import datetime as dt

    tc = spark.createDataFrame([(dt.date(2022, 1, 3), 3.99), (dt.date(2022, 1, 4), 3.97)],
                               "fecha date, tc_oficial double")
    assert gold_job.resumen_tc(tc) == "2 dias, 2022-01-03 a 2022-01-04"


def test_deduplicar_facturas_conserva_una_fila_determinista_por_llave(spark):
    base = spark.createDataFrame([( "f2", 2), ("f1", 2), ("f1", 1)],
                                 "factura_id string, valor int")
    una = gold_job.deduplicar_facturas(base)
    dos = gold_job.deduplicar_facturas(base)
    a = [(r.factura_id, r.valor) for r in una.orderBy("factura_id").take(10)]
    b = [(r.factura_id, r.valor) for r in dos.orderBy("factura_id").take(10)]

    assert a == b == [("f1", 1), ("f2", 2)]


def test_modelos_complementarios_solo_extraen_muestras_acotadas():
    from types import SimpleNamespace

    class DF:
        columns = ["id", "valor"]

        def select(self, *columnas):
            assert columnas == ("id", "valor")
            return self

        def take(self, limite):
            assert limite == 3
            return [SimpleNamespace(asDict=lambda recursive=True: {"id": "interno", "valor": 1})]

    muestra = gold_job._muestra_pandas_acotada(DF(), ["id", "valor"], "prueba", limite=2)
    assert muestra.to_dict("records") == [{"id": "interno", "valor": 1}]


def test_modelos_complementarios_fallan_si_la_muestra_supera_el_limite():
    from types import SimpleNamespace

    class DF:
        columns = ["id"]

        def select(self, *columnas):
            return self

        def take(self, limite):
            return [SimpleNamespace(asDict=lambda recursive=True: {"id": i}) for i in range(limite)]

    with pytest.raises(ValueError, match="límite seguro"):
        gold_job._muestra_pandas_acotada(DF(), ["id"], "prueba", limite=2)


def test_s12_puntua_facturas_deduplicadas(monkeypatch):
    # Igual que el resto de las pruebas que tocan Spark: sin pyspark se omite,
    # no se rompe. El flujo `cd` no instala requirements-spark.txt y esta prueba
    # lo dejo en rojo el 28/11/2026, con el despliegue detenido detras.
    ml = pytest.importorskip("pyspark.ml",
                             reason="pyspark no instalado (requirements-spark.txt)")
    PipelineModel = ml.PipelineModel
    from src.models import mllib, registro

    original = object()
    deduplicada = object()
    puntuadas = object()
    capturado = {}
    monkeypatch.setattr(registro, "vigente", lambda base=None: {"ruta": "modelo", "umbral": 0.5,
                                                       "version": "s12-test", "metricas": {}})
    monkeypatch.setattr(PipelineModel, "load", staticmethod(lambda _ruta: "pipeline"))
    del_modelo = object()
    monkeypatch.setattr(gold_job, "deduplicar_facturas", lambda df: deduplicada if df is original else df)
    # La población y el historial se arman sobre la tabla ya deduplicada (mllib.tabla_del_modelo).
    monkeypatch.setattr(mllib, "tabla_del_modelo", lambda df: del_modelo if df is deduplicada else df)
    monkeypatch.setattr(mllib, "puntuar_s12",
                        lambda df, *_a: capturado.update(entrada_puntuacion=df) or puntuadas)
    monkeypatch.setattr(mllib, "alertas_s12",
                        lambda p, df: capturado.update(entrada_alertas=df) or "alertas")
    monkeypatch.setattr(iceberg, "escribir_merge", lambda *_a, **_k: "tabla")

    r = gold_job.paso_modelo_s12(object(), SimpleNamespace(lake_uri="s3://lago"), facturas=original)

    assert r["tabla"] == "tabla"
    assert capturado == {"entrada_puntuacion": del_modelo, "entrada_alertas": del_modelo}


FILAS_COMPRAS_WR06 = [
    # Dentro de la ventana de S2 (2020). La primera no trae SCOP: la dispara.
    ("PETROPERU SA", "F001", "0000123", "2020-03-02", "", 9000.0, 4500.0, 3.45, "T1A111"),
    ("PETROPERU SA", "F001", "0000124", "2020-03-09", "SCOP-2", 8000.0, 4000.0, 3.47, "T2B222"),
]
ESQUEMA_COMPRAS_WR06 = ("proveedor string, serie string, numero string, fecha_factura date, "
                        "nro_scop string, kg double, monto_usd double, tipo_cambio double, "
                        "placa_norm string")


@pytest.fixture()
def compras_wr06(spark_iceberg):
    import datetime as dt

    from src.glue import interfaces

    filas = [(p, s, n, dt.date.fromisoformat(f), sc, kg, usd, tc, pl)
             for p, s, n, f, sc, kg, usd, tc, pl in FILAS_COMPRAS_WR06]
    return interfaces.compras(spark_iceberg.createDataFrame(filas, ESQUEMA_COMPRAS_WR06))


def test_dos_corridas_no_duplican_una_alerta(spark_iceberg, compras_wr06, lago):
    """La evidencia del WR06: el id determinista mas el MERGE hacen la corrida idempotente."""
    from pyspark.sql import functions as F

    alertas, omitidas = gold_job.alertas_de_regla({"compras": compras_wr06})
    assert "S2" in set(gold_job.ENTRADAS_SENAL) - set(omitidas)
    alertas = alertas.withColumn("probabilidad", F.lit(None).cast("double"))

    iceberg.escribir_merge(spark_iceberg, alertas, gold_job.TABLA_ALERTA, gold_job.LLAVE_ALERTA)
    tabla = iceberg.escribir_merge(spark_iceberg, alertas, gold_job.TABLA_ALERTA,
                                   gold_job.LLAVE_ALERTA)

    filas = spark_iceberg.table(tabla).take(100)
    assert len(filas) == len({f.id_alerta for f in filas})
    assert {f.senal for f in filas} <= {"S2", "S3"}
    assert all(f.probabilidad is None for f in filas)      # la pone el modelo en WR11
    assert all(f.valor_soles is None for f in filas)        # unos kg no son una perdida


def test_materializar_guarda_en_cache_y_cuenta_una_vez():
    llamadas = []

    class Tabla:
        def cache(self):
            llamadas.append("cache")
            return self

        def count(self):
            llamadas.append("count")
            return 3

    t = Tabla()
    assert gold_job.materializar(t) is t
    assert llamadas == ["cache", "count"]


def test_las_columnas_de_calidad_son_las_del_ddl():
    """El MERGE escribe UPDATE SET *: las columnas tienen que ser las de la tabla, en su orden."""
    import re
    from pathlib import Path

    ddl = Path("sql/athena/ddl/gold_calidad_silver.sql").read_text(encoding="utf-8")
    cuerpo = ddl[ddl.index("(") + 1:ddl.index("LOCATION")]
    columnas = tuple(re.findall(r"^\s*(\w+)\s+(?:string|bigint|int|double|boolean|array)", cuerpo, re.M))
    assert columnas == gold_job.COLUMNAS_CALIDAD
    assert set(gold_job.LLAVE_CALIDAD) <= set(columnas)


def test_paso_calidad_silver_hace_merge_por_corrida(monkeypatch):
    from src.glue import iceberg
    from src.quality import calidad_silver

    class Tabla:
        def select(self, *cols):
            self.cols = cols
            return self

    tabla = Tabla()
    llamado = {}
    monkeypatch.setattr(calidad_silver, "construir", lambda spark, ruta_control: llamado.update(
        ruta=ruta_control) or tabla)
    monkeypatch.setattr(iceberg, "escribir_merge", lambda spark, df, nombre, llaves: llamado.update(
        df=df, nombre=nombre, llaves=llaves) or nombre)

    class Args:
        lake_uri = "s3://lago/"

    assert gold_job.paso_calidad_silver(object(), Args()) == "calidad_silver"
    assert llamado["ruta"] == "s3://lago/silver/_control"
    assert tabla.cols == gold_job.COLUMNAS_CALIDAD
    assert llamado["llaves"] == ("tabla", "fuente", "generado_utc")
