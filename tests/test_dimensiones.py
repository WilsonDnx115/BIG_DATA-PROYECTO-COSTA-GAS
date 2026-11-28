"""W08: las seis dimensiones del modelo estrella, sin datos personales."""
from __future__ import annotations

import pytest

from src.common import config
from src.glue import dimensiones as dim
from src.glue import senales_spark

PROHIBIDAS = ("nombre", "documento", "dni", "ruc", "razon", "apellido", "conductor", "vendedor")
# `documento_hash` y `ruc_valido` son justo las formas seguras: un hash y un
# booleano. Lo que no puede aparecer es la columna con el valor en claro.
SEGURAS = ("_hash", "_valido")


def _columnas_con_identificador(df) -> list[str]:
    return [c for c in df.columns
            if not c.lower().endswith(SEGURAS)
            and any(p in c.lower() for p in PROHIBIDAS)]

ESQUEMA_UNIDADES = ("placa_norm string, empresa string, clase string, uso string, "
                    "marca string, capacidad_glp_kg double, traslada_gas boolean")
ESQUEMA_COMPRAS = "placa_norm string, conductor_hash string"
ESQUEMA_VENTAS = ("placa_norm string, vendedor_hash string, articulo_codigo string, "
                  "articulo string, es_glp boolean")
ESQUEMA_MAESTRO = ("documento_hash string, clase_documento string, ruc string, "
                   "ruc_valido boolean, capacidad_kg double, canal string")

UNIDADES = [
    ("T1A111", "COSTA GAS", "CISTERNA", "TRANSPORTE DE GLP", "VOLVO", 10000.0, True),
    ("R2B222", "COSTA GAS", "CAMION", "REPARTO", "HINO", 3000.0, False),
]
COMPRAS = [("T1A111", "hash-conductor-1"), ("T1A111", None)]
VENTAS = [
    ("R2B222", "hash-vendedor-1", "BL10", "GLP ENVASE DE 10 KLG", True),
    ("R2B222", "hash-vendedor-1", "GRA", "GLP A GRANEL", True),
    ("X9Z999", "hash-vendedor-2", "ARZ", "ARROZ 5 KG", False),
]
MAESTRO = [("hash-doc-1", "RUC", "20123456789", True, 5000.0, "MAYORISTA")]


def test_cada_dimension_declara_su_llave():
    assert set(dim.LLAVES) == {"dim_tiempo", "dim_unidad", "dim_persona",
                               "dim_producto", "dim_contraparte", "dim_senal"}
    assert dim.LLAVES["dim_persona"] == ["persona_hash", "tipo"]


def test_dim_senal_cubre_el_catalogo_de_frank():
    assert len(senales_spark.CATALOGO) == 12
    assert set(senales_spark.CATALOGO) >= {"S1", "S12"}


@pytest.fixture()
def fuentes(spark):
    return {
        "unidades": spark.createDataFrame(UNIDADES, ESQUEMA_UNIDADES),
        "compras": spark.createDataFrame(COMPRAS, ESQUEMA_COMPRAS),
        "ventas": spark.createDataFrame(VENTAS, ESQUEMA_VENTAS),
        "maestro": spark.createDataFrame(MAESTRO, ESQUEMA_MAESTRO),
    }


def test_dim_persona_no_tiene_nombre_ni_documento(spark, fuentes):
    d = dim.dim_persona(fuentes["compras"], fuentes["ventas"])

    assert d.columns == ["persona_hash", "tipo"]
    assert not _columnas_con_identificador(d)
    tipos = {(f.persona_hash, f.tipo) for f in d.take(10)}
    assert tipos == {("hash-conductor-1", "conductor"), ("hash-vendedor-1", "vendedor"),
                     ("hash-vendedor-2", "vendedor")}


def test_ninguna_dimension_publica_datos_personales(spark, fuentes):
    for tabla, d in dim.construir(spark, fuentes).items():
        malas = _columnas_con_identificador(d)
        assert not malas, f"{tabla} expone {malas}"


def test_dim_contraparte_guarda_el_ruc_valido_no_el_ruc(spark, fuentes):
    d = dim.dim_contraparte(fuentes["maestro"])

    assert "ruc" not in d.columns
    assert "ruc_valido" in d.columns
    assert d.take(1)[0]["tipo"] == "RUC"


def test_dim_tiempo_es_generada_y_marca_2020(spark):
    d = dim.dim_tiempo(spark)

    anios = config.ANIO_FIN - config.ANIO_INI + 1
    assert d.count() == anios * 12
    primera = d.take(1)[0]
    assert primera["id_tiempo"] == config.ANIO_INI * 100 + 1
    assert primera["trimestre"] == 1
    pandemia = d.filter("pandemia_2020").take(13)
    assert len(pandemia) == 12
    assert {f.anio for f in pandemia} == {config.ANIO_PILOTO}


def test_dim_unidad_marca_la_placa_que_no_esta_en_el_maestro(spark, fuentes):
    d = {f.placa_norm: f for f in dim.dim_unidad(fuentes["unidades"], fuentes["compras"],
                                                 fuentes["ventas"]).take(10)}

    assert d["T1A111"].rol == "transporte"
    assert d["T1A111"].habilitada_glp is True
    assert d["T1A111"].capacidad_kg == 10000.0
    assert d["R2B222"].rol == "reparto"
    assert d["T1A111"].presente_en_maestro is True
    assert d["X9Z999"].presente_en_maestro is False      # vista en ventas, no en el maestro


def test_dim_producto_separa_envasado_de_granel(spark, fuentes):
    d = {f.articulo_codigo: f for f in dim.dim_producto(fuentes["ventas"]).take(10)}

    assert set(d) == {"BL10", "GRA"}                     # el arroz no entra
    assert (d["BL10"].producto, d["BL10"].presentacion_kg) == ("GLP-E", 10.0)
    assert (d["GRA"].producto, d["GRA"].presentacion_kg) == ("GLP-G", None)
    assert d["BL10"].marca is None                       # sin fuente: nula, no inventada


def test_dim_senal_trae_las_doce_senales(spark):
    """Tabla 4.9: descripcion, resolucion, ventana, estado y grado de evidencia."""
    d = dim.dim_senal(spark)

    assert d.count() == 12
    assert d.columns == ["id_senal", "descripcion", "resolucion",
                         "ventana", "estado", "grado_evidencia"]
    filas = {f.id_senal: f for f in d.take(12)}
    assert filas["S1"]["grado_evidencia"] == "indicio"
    assert filas["S8"]["estado"] == "no_resoluble"       # sin ventana comun
    assert filas["S12"]["resolucion"] == "factura"
    assert all(f["ventana"] for f in filas.values())


def test_dim_senal_deja_nulos_los_campos_del_catalogo_ausente(spark, tmp_path):
    """Sin el YAML no se inventa nada: resolucion, ventana y estado quedan nulas."""
    d = dim.dim_senal(spark, ruta_catalogo=tmp_path / "no_existe.yaml")

    filas = d.take(12)
    assert len(filas) == 12
    assert all(f["descripcion"] for f in filas)          # eso viene del catalogo de Frank
    assert all(f["estado"] is None for f in filas)


def test_construir_y_escribir_deja_las_seis_en_iceberg(spark_iceberg, fuentes_iceberg):
    escritas = dim.construir_y_escribir(spark_iceberg, fuentes_iceberg, base="pruebas")

    assert len(escritas) == 6
    # Idempotencia: una segunda corrida no duplica filas.
    antes = spark_iceberg.table("glue_catalog.pruebas.dim_senal").count()
    dim.construir_y_escribir(spark_iceberg, fuentes_iceberg, base="pruebas")
    assert spark_iceberg.table("glue_catalog.pruebas.dim_senal").count() == antes


@pytest.fixture()
def fuentes_iceberg(spark_iceberg):
    return {
        "unidades": spark_iceberg.createDataFrame(UNIDADES, ESQUEMA_UNIDADES),
        "compras": spark_iceberg.createDataFrame(COMPRAS, ESQUEMA_COMPRAS),
        "ventas": spark_iceberg.createDataFrame(VENTAS, ESQUEMA_VENTAS),
        "maestro": spark_iceberg.createDataFrame(MAESTRO, ESQUEMA_MAESTRO),
    }


# --- Los dos defectos de la corrida del 28/11 ---------------------------------
# Evidencia: docs/evidencias/corrida_gold_2026-11-28.md
#   1. 45 filas de `fact_unidad_mes` (10 unidades) sin pareja en `dim_unidad`.
#   2. 28 placas de 211 sin rol, que no son evaluables en el modelo base.

ESQUEMA_GASTOS = ("placa_norm string, anio int, mes int, monto_soles double, "
                  "es_combustible boolean")
ESQUEMA_VENTAS_UNIDAD_MES = "placa_norm string, anio int, mes int, articulo string, kg double"

# G7H777 solo aparece en gastos: es el caso que dejo las filas huerfanas.
GASTOS = [
    ("G7H777", 2020, 5, 400.0, True),
    ("R2B222", 2020, 5, 150.0, True),
]
VENTAS_UNIDAD_MES = [("R2B222", 2020, 5, "GLP ENVASE DE 10 KLG", 8000.0)]


@pytest.fixture()
def fuentes_completas(spark, fuentes):
    """Las mismas fuentes que le pasa `paso_dimensiones` al job."""
    return {**fuentes,
            "gastos": spark.createDataFrame(GASTOS, ESQUEMA_GASTOS),
            "ventas_unidad_mes": spark.createDataFrame(VENTAS_UNIDAD_MES,
                                                       ESQUEMA_VENTAS_UNIDAD_MES)}


def test_el_esquema_del_productor_es_el_del_ddl():
    """Si se agrega una columna aqui y no en el DDL, el MERGE falla en la corrida."""
    from tests.test_ddl_gold import columnas as columnas_ddl
    from tests.test_ddl_gold import ddl

    assert columnas_ddl(ddl("dim_unidad")) == list(dim.COLUMNAS_UNIDAD)


def test_toda_fuente_de_un_hecho_declara_que_rol_implica():
    """`gastos` aporta la placa sin rol: un gasto de combustible no dice el rol."""
    assert set(dim.ROL_POR_FUENTE) == {"compras", "ventas", "ventas_unidad_mes", "gastos"}
    assert dim.ROL_POR_FUENTE["gastos"] is None
    assert dim.ROL_POR_FUENTE["compras"] == "transporte"


def test_la_placa_que_solo_aparece_en_gastos_entra_a_la_dimension(spark, fuentes_completas):
    """Defecto 1: era la causa de las 45 filas huerfanas de fact_unidad_mes."""
    d = {f.placa_norm: f for f in dim.dim_unidad(
        fuentes_completas["unidades"], fuentes_completas["compras"], fuentes_completas["ventas"],
        gastos=fuentes_completas["gastos"],
        ventas_unidad_mes=fuentes_completas["ventas_unidad_mes"]).take(20)}

    assert "G7H777" in d
    assert d["G7H777"].presente_en_maestro is False
    assert d["G7H777"].rol is None              # un gasto no dice si reparte o transporta
    assert d["G7H777"].rol_origen is None


def test_fact_unidad_mes_no_deja_huerfanos_cuando_la_dimension_ve_las_mismas_fuentes(
        spark, fuentes_completas):
    """La prueba de AR05, pero construyendo las dos tablas desde el mismo Silver.

    Es el defecto 1 en su forma medible: `left_anti` del hecho contra la
    dimension tiene que dar cero filas. Con las fuentes que el job pasaba antes
    (solo maestro, compras y ventas) esta prueba falla.
    """
    from src.glue import unidad_mes

    hecho = unidad_mes.construir(fuentes_completas["ventas_unidad_mes"],
                                 fuentes_completas["gastos"],
                                 fuentes_completas["unidades"])
    dimension = dim.dim_unidad(
        fuentes_completas["unidades"], fuentes_completas["compras"], fuentes_completas["ventas"],
        gastos=fuentes_completas["gastos"],
        ventas_unidad_mes=fuentes_completas["ventas_unidad_mes"])

    placas = dimension.select(dimension.placa_norm.alias("unidad_id")).dropDuplicates()
    huerfanos = hecho.filter("unidad_id is not null").join(placas, "unidad_id", "left_anti")

    assert huerfanos.count() == 0, huerfanos.take(5)


def test_el_rol_se_deduce_del_movimiento_cuando_el_maestro_no_lo_dice(spark, fuentes):
    """Defecto 2: una placa vista solo en ventas es de reparto, y queda dicho."""
    d = {f.placa_norm: f for f in dim.dim_unidad(fuentes["unidades"], fuentes["compras"],
                                                 fuentes["ventas"]).take(20)}

    assert (d["X9Z999"].rol, d["X9Z999"].rol_origen) == ("reparto", "movimiento")
    assert (d["T1A111"].rol, d["T1A111"].rol_origen) == ("transporte", "maestro")


def test_el_maestro_manda_sobre_el_movimiento(spark, fuentes):
    """El maestro es la fuente declarada; el movimiento solo cubre su silencio."""
    d = {f.placa_norm: f for f in dim.dim_unidad(fuentes["unidades"], fuentes["compras"],
                                                 fuentes["ventas"]).take(20)}

    assert d["R2B222"].rol_origen == "maestro"   # vendio, y el maestro ya decia reparto


def test_la_placa_que_compro_y_vendio_queda_sin_rol_y_se_dice(spark):
    """Elegirle un rol seria inventar evidencia; nulo es «no evaluable»."""
    sin_maestro = spark.createDataFrame(
        [("A1B222", "COSTA GAS", None, None, "HINO", None, None)], ESQUEMA_UNIDADES)
    compras = spark.createDataFrame([("A1B222", None)], ESQUEMA_COMPRAS)
    ventas = spark.createDataFrame([("A1B222", None, "GRA", "GLP A GRANEL", True)],
                                   ESQUEMA_VENTAS)

    (fila,) = dim.dim_unidad(sin_maestro, compras, ventas).take(5)

    assert fila.rol is None
    assert fila.rol_origen == "movimiento_ambiguo"
