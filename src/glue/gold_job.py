"""Job de Gold: unico script del trabajo `costagas-gold-conciliacion` (W04).

Tres modos, un solo script, porque Glue cobra por corrida y no por tarea:

  --modo evento      lo normal: puntua lo que llego desde la ultima instantanea
  --modo entrenar    reentrenamiento semanal del clasificador S12 (FLEX)
  --modo operacion   medicion mes a mes sobre el lago `op/` (W18)

El modo evento escribe balance, dimensiones, alertas y hechos unidad-mes en
Iceberg. Las señales sin fuente cubierta se informan con su motivo.

El lago que recibe en `--lake_uri` decide el entorno (ADR 0034): con el lago de la empresa lee
`costagas_silver` y escribe `costagas_gold`; con el de la demostracion (`.../scaletest`), las bases
`costagas_demo_*`. Las bases nunca se pasan por separado.

Uso local (pruebas):
    python -m src.glue.gold_job --modo evento --lake_uri file://data/lake
"""
from __future__ import annotations

import argparse

from src.common import config, entorno
from src.glue import balance, dimensiones, iceberg, interfaces, mapreduce_sql
from src.glue import unidad_mes as hecho_unidad_mes
from src.glue import senales_spark

BASE_SILVER = entorno.BASES_SILVER[entorno.REAL]
_base_silver = BASE_SILVER               # la de esta corrida; la fija `ejecutar`
MODOS = ("evento", "entrenar", "operacion", "escala")

TABLA_ALERTA = "fact_alerta"
LLAVE_ALERTA = ("id_alerta",)

# Que necesita cada senal de regla para poder calcularse (WR06). Las entradas son
# las del WP 0.8 que arma `src/glue/interfaces.py`, mas `tesoreria`, que es Silver
# `pedidos_proveedor`. Una senal cuya entrada falta no se calcula y se dice por
# que: devolver cero alertas seria afirmar que no hay nada que mirar.
ENTRADAS_SENAL = {
    "S2": ("compras",),
    "S3": ("compras",),
    "S6": ("compras", "tc"),
    "S7": ("unidad_mes", "unidades"),
    "S9": ("unidad_mes",),
    "S11": ("produccion",),
    "S12": ("tesoreria", "compras"),
    "S5": ("ventas_detalle", "distribuidores", "puente_clientes"),
    "S10": ("ventas_detalle",),
}

# S5 y S10 corren sobre Silver ventas_detalle (FR16 y FR17), no sobre la muestra antigua
# que leen `senales_spark.s5` y `s10`; las demas se llaman como la senal.
FUNCIONES_SENAL = {"S5": senales_spark.s5_distribuidores, "S10": senales_spark.s10_ventas}

# Por que falta cada entrada que hoy no existe, para que el log lo diga una vez y
# no haya que buscarlo en el repositorio.
MOTIVO_ENTRADA = {
    "tc": "falta la extraccion del BCRP en landing/externo/bcrp/",
    "puente_clientes": "falta Silver clientes o la sal de seudonimizacion (SEUDONIMO_SAL o SSM)",
}

TABLA_OPERACION = "fact_operacion"
LLAVE_OPERACION = ("anio", "mes", "tramo", "medida")

# Pasos que llenan los commits siguientes, en el orden en que corren.
PENDIENTES = {
    # W05-W08 y las señales de regla ya corren; S12 depende del modelo vigente.
    "evento": [],
    # El reentrenamiento corre completo (entrenamiento.entrenar_y_registrar).
    "entrenar": [],
    # fact_operacion se mide sobre las tablas de Gold; las entregas del lago op/ las
    # genera la Lambda costagas-entregas-mensuales.
    "operacion": ["entregas mensuales en op/landing/ (W18)"],
    # Prueba de escalabilidad (Tabla 3.11): MapReduce sobre Silver multiplicado en el clúster.
    "escala": [],
}


def argumentos(argv: list[str] | None = None) -> argparse.Namespace:
    """Argumentos del job. Ignora los que agrega Glue (--JOB_NAME y demas)."""
    p = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    p.add_argument("--modo", choices=MODOS, default="evento")
    p.add_argument("--lake_uri", default=config.LAKE_URI)
    p.add_argument("--catalogo", default=iceberg.CATALOGO)
    p.add_argument("--factores", default="1,10,100,1000",
                   help="solo --modo escala: factores de réplica separados por coma")
    p.add_argument("--trabajadores", type=int, default=0,
                   help="solo --modo escala: NumberOfWorkers de la corrida (0 = contar executors)")
    args, _ = p.parse_known_args(argv)
    return args


def crear_sesion(lake_uri: str | None = None, catalogo: str = iceberg.CATALOGO,
                 almacen: str | None = None, tipo: str | None = None, app: str = "costagas-gold"):
    """Sesion de Spark con el catalogo Iceberg.

    En AWS el catalogo es el de Glue; en las pruebas, un catalogo `hadoop` sobre
    una carpeta temporal.
    """
    from pyspark.sql import SparkSession  # noqa: PLC0415

    uri = lake_uri or config.LAKE_URI
    if tipo is None:
        tipo = "glue" if uri.startswith("s3://") else "hadoop"
    b = (SparkSession.builder.appName(app)
         .config("spark.sql.adaptive.enabled", "true")
         .config("spark.sql.adaptive.coalescePartitions.enabled", "true")
         .config("spark.sql.adaptive.skewJoin.enabled", "true")
         .config("spark.sql.shuffle.partitions", str(config.SPARK_SHUFFLE_PARTITIONS))
         .config("spark.sql.parquet.compression.codec", "snappy")
         .config("spark.sql.session.timeZone", "America/Lima")
         # El lago ya contiene Parquet con fechas escritas antes de Spark 3;
         # LEGACY las rebasa al calendario proleptico al leer y evita perderlas
         # o abortar los MERGE de Iceberg por ambiguedad de calendario.
         .config("spark.sql.parquet.datetimeRebaseModeInRead", "LEGACY")
         .config("spark.sql.parquet.int96RebaseModeInRead", "LEGACY"))
    if not uri.startswith("s3://"):
        b = b.master("local[*]")
    return iceberg.configurar(b, catalogo, almacen or uri, tipo).getOrCreate()


def leer_silver(spark, tabla: str, base: str | None = None):
    """Lee una tabla de Silver por catalogo: el esquema viene del DDL, no se infiere."""
    return spark.table(tabla if "." in tabla else f"{base or _base_silver}.{tabla}")


def _pendiente(modo: str) -> dict:
    for paso in PENDIENTES[modo]:
        print(f"[{modo}] pendiente: {paso}")
    return {"modo": modo, "escrito": [], "pendientes": list(PENDIENTES[modo])}


def paso_mapreduce(spark, args) -> str:
    """W05: balance por producto y mes con el patron MapReduce, hacia gold/mr/."""
    balance = mapreduce_sql.construir(spark, leer_silver(spark, "compras_glp"),
                                      leer_silver(spark, "ventas_detalle"))
    return mapreduce_sql.escribir(balance, args.lake_uri)


def paso_balance(spark, args) -> str:
    """W06: `fact_balance_planta` por producto y mes, en Iceberg.

    Sin fuente de produccion: `delta_stock_kg` queda nulo, que es lo que
    corresponde mientras la entrega no traiga cierres fisicos.
    """
    return balance.construir_y_escribir(spark, leer_silver(spark, "compras_glp"),
                                        leer_silver(spark, "ventas_detalle"))


def senales_calculables(disponibles) -> tuple[list[str], dict[str, str]]:
    """Separa las senales que se pueden calcular de las que no, con el motivo.

    No toca Spark: recibe los nombres de las entradas que hay y decide. Asi la
    regla se puede probar sin una sesion.
    """
    listas, omitidas = [], {}
    for senal, necesita in ENTRADAS_SENAL.items():
        faltan = [e for e in necesita if e not in disponibles]
        if faltan:
            omitidas[senal] = "; ".join(MOTIVO_ENTRADA.get(e, f"falta {e}") for e in faltan)
        else:
            listas.append(senal)
    return listas, omitidas


def entradas_de_senales(spark, args) -> dict:
    """Las entradas del WP 0.8 que hoy se pueden armar desde Silver.

    `tesoreria` es Silver `pedidos_proveedor` tal cual: S12 cruza el documento
    con la misma llave de factura que logistica, no una interfaz aparte.
    """
    silver = {t: leer_silver(spark, t) for t in ("compras_glp", "unidades")}
    try:
        silver["produccion_diaria"] = leer_silver(spark, "produccion_diaria")
    except Exception as e:                  # noqa: BLE001 - S11 se omite si no está catalogada
        print(f"[evento] produccion no disponible: {type(e).__name__}")
    entradas = interfaces.construir(spark, silver, args.lake_uri)
    entradas["tesoreria"] = leer_silver(spark, "pedidos_proveedor")
    entradas["ventas_detalle"] = leer_silver(spark, "ventas_detalle")
    entradas["distribuidores"] = leer_silver(spark, "distribuidores")
    try:
        from src.common import limpieza  # noqa: PLC0415

        entradas["puente_clientes"] = senales_spark.puente_cliente_distribuidor(
            leer_silver(spark, "clientes"), limpieza.obtener_sal())
    except Exception as e:                  # noqa: BLE001 - sin clientes o sin sal: S5 queda sin fuente
        print(f"[evento] puente de clientes no disponible: {type(e).__name__}")
    return entradas


def alertas_de_regla(entradas: dict):
    """Une las alertas de las senales calculables. Devuelve (df | None, omitidas)."""
    from functools import reduce  # noqa: PLC0415

    calculables, omitidas = senales_calculables(set(entradas))
    partes = []
    for senal in calculables:
        funcion = FUNCIONES_SENAL.get(senal) or getattr(senales_spark, senal.lower())
        partes.append(funcion(*[entradas[e] for e in ENTRADAS_SENAL[senal]]))
    if not partes:
        return None, omitidas
    return reduce(lambda a, b: a.unionByName(b), partes), omitidas


def paso_senales(spark, args, entradas: dict | None = None) -> dict:
    """WR06: `fact_alerta` con las alertas de regla, por MERGE sobre `id_alerta`.

    El id es el SHA-256 determinista que arma `senales_spark._alertas`, asi que
    dos corridas sobre el mismo universo dejan una sola fila por alerta.

    `probabilidad` se escribe nula: la pone el modelo S12 en el WR11. La columna
    va aqui porque el DDL de la tabla la declara y el MERGE compara el esquema
    completo; el contrato `fact_alerta_base` sigue siendo el de las senales.
    """
    from pyspark.sql import functions as F  # noqa: PLC0415

    alertas, omitidas = alertas_de_regla(entradas if entradas is not None
                                         else entradas_de_senales(spark, args))
    for senal, motivo in sorted(omitidas.items()):
        print(f"[evento] {senal} sin fuente: {motivo}")
    if alertas is None:
        return {"tabla": None, "senales": [], "omitidas": omitidas, "alertas_df": None}

    alertas = alertas.withColumn("probabilidad", F.lit(None).cast("double"))
    # El grano contractual de fact_alerta es id_alerta. Algunas fuentes pueden
    # producir el mismo evento más de una vez (p. ej. líneas repetidas de una
    # factura), lo que hace que Iceberg rechace el MERGE. Conservamos una sola
    # fila de forma determinista por id; ordenamos por todo el payload para que
    # reejecuciones con los mismos datos elijan siempre la misma representación.
    duplicadas = (alertas.groupBy("id_alerta").count()
                  .filter(F.col("count") > 1)
                  .agg(F.sum(F.col("count") - 1).alias("filas_excedentes"))
                  .first()["filas_excedentes"])
    if duplicadas:
        from pyspark.sql import Window  # noqa: PLC0415
        from pyspark.sql.functions import row_number  # noqa: PLC0415

        orden = Window.partitionBy("id_alerta").orderBy(
            *[F.col(c).cast("string").asc_nulls_first() for c in alertas.columns])
        alertas = (alertas.withColumn("_orden_alerta", row_number().over(orden))
                   .filter(F.col("_orden_alerta") == 1).drop("_orden_alerta"))
        print(f"[evento] fact_alerta: omitidas {duplicadas} filas excedentes por id_alerta repetido")
    tabla = iceberg.escribir_merge(spark, alertas, TABLA_ALERTA, LLAVE_ALERTA)
    return {"tabla": tabla, "senales": sorted(set(ENTRADAS_SENAL) - set(omitidas)),
            "omitidas": omitidas, "alertas_df": alertas}


def paso_unidad_mes(spark, unidad_mes_puntuado, alertas) -> str:
    """W07: añade señales y persiste el hecho unidad-mes en Iceberg."""
    puntuado = unidad_mes_puntuado
    if alertas is None:
        from pyspark.sql import functions as F  # noqa: PLC0415

        puntuado = (puntuado.withColumn("senales", F.array().cast("array<string>"))
                    .withColumn("n_senales", F.lit(0)))
    else:
        puntuado = senales_spark.agregar_senales(puntuado, alertas)
    # `log_combustible_por_t` es una columna de cálculo intermedio, no parte del
    # contrato Gold que consumen las vistas.
    puntuado = puntuado.drop("log_combustible_por_t")
    return iceberg.escribir_merge(spark, puntuado, "fact_unidad_mes",
                                  ("unidad_id", "anio", "mes"))


def umbrales_detector(lake_uri: str) -> dict:
    """Carga la calibración vigente o la calcula solo con el escenario A y la guarda en S3."""
    import json  # noqa: PLC0415
    from urllib.parse import urlparse  # noqa: PLC0415

    from src.models import detector  # noqa: PLC0415

    ruta = urlparse(lake_uri)
    if ruta.scheme != "s3" or not ruta.netloc:
        return detector.calibrar_con_escenario_a()

    import boto3  # noqa: PLC0415
    from botocore.exceptions import ClientError  # noqa: PLC0415

    bucket = ruta.netloc
    key = f"{ruta.path.strip('/')}/gold/_modelos/detector/umbral.json".lstrip("/")
    s3 = boto3.client("s3", region_name=config.AWS_REGION)
    try:
        objeto = s3.get_object(Bucket=bucket, Key=key)
        umbrales = json.loads(objeto["Body"].read().decode("utf-8"))
        if not {"semana", "mes"} <= set(umbrales):
            raise ValueError(f"calibración del detector incompleta en s3://{bucket}/{key}")
        print(f"[fact_serie] umbrales cargados de s3://{bucket}/{key}")
        return umbrales
    except ClientError as exc:
        codigo = exc.response.get("Error", {}).get("Code")
        if codigo not in {"NoSuchKey", "404", "NotFound"}:
            raise

    # `calibrar_con_escenario_a` no importa ni usa el escenario B sellado.
    umbrales = detector.calibrar_con_escenario_a()
    s3.put_object(Bucket=bucket, Key=key, Body=json.dumps(umbrales, ensure_ascii=False).encode("utf-8"),
                  ContentType="application/json", ServerSideEncryption="AES256")
    print(f"[fact_serie] umbrales calibrados con escenario A y guardados en s3://{bucket}/{key}")
    return umbrales


def paso_fact_serie(spark, unidad_mes, ventas_detalle, lake_uri: str) -> str:
    """W09: construye las series mensual y semanal de unidad, calibradas con escenario A."""
    from src.glue import fact_serie  # noqa: PLC0415

    umbrales = umbrales_detector(lake_uri)
    fuentes = (
        ("mes", fact_serie.unidades_mes_spark(unidad_mes)),
        ("semana", fact_serie.unidades_semana_spark(ventas_detalle)),
    )
    series = []
    for granularidad, entrada in fuentes:
        if entrada.limit(1).count() == 0:
            print(f"[fact_serie] sin unidades evaluables para granularidad {granularidad}")
            continue
        serie = fact_serie.construir(entrada, umbrales[granularidad])
        series.append(serie)
        print(f"[fact_serie] serie {granularidad} calculada con h={umbrales[granularidad]['h']}")
    if not series:
        raise ValueError("fact_serie: no hay ventas con placa y volumen para construir el detector")
    salida = series[0]
    for otra in series[1:]:
        salida = salida.unionByName(otra)
    # applyInPandas y el modelo MLlib forman un plan que Spark etiqueta como
    # no determinista, incluso tras cache(). Iceberg no permite usar ese plan
    # directamente como fuente de MERGE; un Parquet temporal en el bucket cifra-
    # do del lago fija la salida y conserva la escritura idempotente por grano.
    import uuid  # noqa: PLC0415
    from urllib.parse import urlparse  # noqa: PLC0415

    ruta_lago = urlparse(lake_uri)
    if ruta_lago.scheme != "s3" or not ruta_lago.netloc:
        raise ValueError("fact_serie necesita un lake_uri s3:// para materializar el MERGE")
    bucket = ruta_lago.netloc
    prefijo = "/".join(p for p in (ruta_lago.path.strip("/"), "gold", "_tmp",
                                    "fact_serie", uuid.uuid4().hex) if p)
    stage_uri = f"s3://{bucket}/{prefijo}"
    s3 = __import__("boto3").client("s3", region_name=config.AWS_REGION)
    try:
        salida.write.mode("overwrite").parquet(stage_uri)
        estable = spark.read.schema(salida.schema).parquet(stage_uri)
        filas = estable.count()
        print(f"[fact_serie] {filas} filas materializadas en staging cifrado")
        return iceberg.escribir_merge(spark, estable, "fact_serie",
                                      ("entidad_tipo", "entidad_id", "granularidad", "periodo"))
    finally:
        try:
            paginas = s3.get_paginator("list_objects_v2").paginate(Bucket=bucket, Prefix=prefijo)
            for pagina in paginas:
                objetos = [{"Key": o["Key"]} for o in pagina.get("Contents", [])]
                if objetos:
                    s3.delete_objects(Bucket=bucket, Delete={"Objects": objetos, "Quiet": True})
        except Exception as exc:  # noqa: BLE001 - el error de limpieza no oculta el resultado Gold
            print(f"[fact_serie] no se pudo borrar el staging {stage_uri}: {type(exc).__name__}")


# Columnas de gold.calidad_silver en el orden del DDL (sql/athena/ddl/gold_calidad_silver.sql).
COLUMNAS_CALIDAD = ("tabla", "fuente", "familia", "generado_utc", "estado", "filas_leidas",
                    "filas_efectivas", "filas_salida", "filas_con_llave_repetida",
                    "columnas_declaradas", "completitud", "unicidad", "filas_descartadas",
                    "filas_corregidas", "placa_valida", "kg_con_placa_valida", "kg_positivo",
                    "scop_presente", "fecha_valida", "documento_presente", "mes_reconocido",
                    "entidad_id_presente", "metas_incumplidas", "cumple")
LLAVE_CALIDAD = ("tabla", "fuente", "generado_utc")


def paso_calidad_silver(spark, args) -> str:
    """Escribe en gold.calidad_silver el control de cada corrida de Silver.

    El job ya calculaba esta calidad para bloquear el KPI 4, pero no la guardaba: la tabla
    quedó vacía y el panel de calidad del tablero mostraba «sin control» (29/11/2026).
    """
    from src.glue import iceberg  # noqa: PLC0415
    from src.quality import calidad_silver  # noqa: PLC0415

    ruta_control = f"{args.lake_uri.rstrip('/')}/silver/_control"
    df = calidad_silver.construir(spark, ruta_control=ruta_control).select(*COLUMNAS_CALIDAD)
    return iceberg.escribir_merge(spark, df, "calidad_silver", LLAVE_CALIDAD)


def estado_calidad_kpi4(spark, args) -> dict:
    """Estado de calidad de las fuentes de KPI 4, a partir de silver/_control/."""
    from src.quality import calidad_silver  # noqa: PLC0415

    ruta_control = f"{args.lake_uri.rstrip('/')}/silver/_control"
    filas = (calidad_silver.construir(spark, ruta_control=ruta_control)
             .select("tabla", "cumple", "metas_incumplidas")
             .take(1000))
    return calidad_silver.bloqueos([fila.asDict(recursive=True) for fila in filas])["kpi_4"]


def paso_dimensiones(spark, args) -> list[str]:
    """W08: las seis dimensiones del modelo estrella, en Iceberg.

    `gastos` y `ventas_unidad_mes` entran aunque ninguna dimension salga de
    ellas: son las fuentes de `fact_unidad_mes`, y si sus placas no estan en
    `dim_unidad` el hecho queda con filas huerfanas (AR05, defecto 1 de la
    corrida del 28/11).
    """
    return dimensiones.construir_y_escribir(spark, {
        "unidades": leer_silver(spark, "unidades"),
        "compras": leer_silver(spark, "compras_glp"),
        "ventas": leer_silver(spark, "ventas_detalle"),
        "gastos": leer_silver(spark, "gastos"),
        "ventas_unidad_mes": leer_silver(spark, "ventas_unidad_mes"),
    })


def resumen_tc(tc) -> str:
    """Filas y rango de fechas de la interfaz `tc`, agregados, para el log del job."""
    if tc is None:
        return "sin interfaz"
    from pyspark.sql import functions as F  # noqa: PLC0415

    (fila,) = tc.agg(F.count("*").alias("n"), F.min("fecha").alias("ini"),
                     F.max("fecha").alias("fin")).take(1)
    return f"{fila['n']} dias, {fila['ini']} a {fila['fin']}"


def tabla_de_modelado(spark, args, fecha_corte: str):
    """gold/modelo_factura a la fecha de corte, con las entradas del WP 0.8 (F07).

    Una fila por `factura_id`, la misma que escribe Gold: el entrenamiento y la puntuación no
    deben ver las repeticiones de llave del cruce (s12_primer_entrenamiento.md).
    """
    from src.glue import modelo_factura  # noqa: PLC0415

    e = entradas_de_senales(spark, args)
    print(f"[modelo_factura] tc: {resumen_tc(e.get('tc'))}")
    return materializar(deduplicar_facturas(modelo_factura.construir(
        e["compras"], e["tesoreria"], fecha_corte, tc=e.get("tc"),
        unidades=leer_silver(spark, "unidades"))))


def materializar(df):
    """Guarda en memoria la tabla de modelado y la calcula una sola vez.

    Son unas mil facturas, pero salen de cruzar Silver, tesorería y el BCRP. La evaluación
    hacia adelante entrena 13 bosques y hace más de cien `count()`/`take()` sobre ella; sin
    caché, Spark recalculaba el cruce completo en cada una y `entrenar` agotaba los 15 min
    (corrida jr_e10ec121…, 29/11/2026).
    """
    df = df.cache()
    print(f"[modelo_factura] {df.count()} facturas materializadas")
    return df


def deduplicar_facturas(facturas):
    """Una sola fila determinista por `factura_id` antes del MERGE de Gold."""
    from pyspark.sql import Window  # noqa: PLC0415
    from pyspark.sql import functions as F  # noqa: PLC0415

    if "factura_id" not in facturas.columns:
        raise ValueError("modelo_factura requiere la llave factura_id")
    orden = Window.partitionBy("factura_id").orderBy(
        *[F.col(c).cast("string").asc_nulls_first() for c in facturas.columns])
    return (facturas.withColumn("_orden_factura", F.row_number().over(orden))
            .filter(F.col("_orden_factura") == 1).drop("_orden_factura"))


def paso_modelo_factura(spark, args, facturas=None, fecha_corte: str | None = None) -> str:
    """Escribe el modelo tabular S12 en Iceberg, deduplicado por su llave natural."""
    import datetime as dt  # noqa: PLC0415

    from src.glue import modelo_factura  # noqa: PLC0415

    base = facturas if facturas is not None else tabla_de_modelado(
        spark, args, fecha_corte or dt.date.today().isoformat())
    estable = deduplicar_facturas(base).select(*modelo_factura.COLUMNAS)
    return iceberg.escribir_merge(spark, estable, "modelo_factura", ("factura_id",))


def paso_modelo_s12(spark, args, facturas=None, fecha_corte: str | None = None) -> dict:
    """WR11: el modelo vigente puntua las facturas y las marcadas entran a fact_alerta por MERGE.

    Sin modelo vigente en el registro (todavia no hubo un `--modo entrenar` que lo
    promoviera) no se puntua y se dice: no hay probabilidad que escribir.
    """
    import datetime as dt  # noqa: PLC0415

    from pyspark.ml import PipelineModel  # noqa: PLC0415

    from src.models import mllib, registro  # noqa: PLC0415

    # El modelo vigente es el entrenado con la historia de la empresa, tambien en la demostracion.
    ficha = registro.vigente(registro.ruta_base(lake_uri=entorno.lago_de_la_empresa(args.lake_uri)))
    if ficha is None:
        print("[evento] S12 sin modelo vigente: se puntua despues del primer --modo entrenar")
        return {"tabla": None, "version": None}
    if ficha.get("metricas", {}).get("usa_regla") is True:
        print("[evento] S12 usa la regla S2+S6: el RF no superó su precisión en la evaluación")
        return {"tabla": None, "version": ficha["version"], "usa_regla": True}
    base = facturas if facturas is not None else tabla_de_modelado(
        spark, args, fecha_corte or dt.date.today().isoformat())
    # La unión tesorería × logística puede traer más de una representación para
    # una factura. Puntuarla sin colapsar causa varias filas S12 con ids distintos,
    # que el MERGE por id_alerta no elimina.
    base = deduplicar_facturas(base)
    # Misma población y mismas variables que en el entrenamiento: solo las facturas que llegan
    # a logística, con el historial de su serie a la fecha de cada una.
    base = mllib.tabla_del_modelo(base)
    puntuadas = mllib.puntuar_s12(base, PipelineModel.load(ficha["ruta"]), ficha["umbral"],
                                  ficha["version"])
    alertas = mllib.alertas_s12(puntuadas, base)
    return {"tabla": iceberg.escribir_merge(spark, alertas, TABLA_ALERTA, LLAVE_ALERTA),
            "version": ficha["version"]}


MAX_FILAS_MODELOS_EVENTO = 100_000


def _muestra_pandas_acotada(df, columnas: list[str], nombre: str,
                            limite: int = MAX_FILAS_MODELOS_EVENTO):
    """Extrae como máximo `limite` filas para ajustes en el driver; nunca materializa sin tope."""
    import pandas as pd  # noqa: PLC0415

    faltan = [c for c in columnas if c not in df.columns]
    if faltan:
        raise ValueError(f"{nombre}: faltan columnas requeridas {faltan}")
    filas = df.select(*columnas).take(limite + 1)
    if len(filas) > limite:
        raise ValueError(f"{nombre}: la muestra excede el límite seguro de {limite:,} filas")
    return pd.DataFrame([r.asDict(recursive=True) for r in filas], columns=columnas)


def _guardar_evidencia_modelo(lake_uri: str, nombre: str, fecha: str, evidencia: dict) -> str:
    """Guarda JSON agregado y cifrado con las métricas de modelos complementarios."""
    from src.common import lake_io  # noqa: PLC0415

    destino = f"{lake_uri.rstrip('/')}/gold/_modelos/{nombre}/corrida={fecha}/evaluacion.json"
    lake_io.escribir_json(evidencia, destino)
    return destino


def _metricas_rareza_spark(puntuado, contamination: float) -> dict:
    """Resumen sin identificadores de los puntajes calculados en executors."""
    from pyspark.sql import functions as F  # noqa: PLC0415

    quantil = max(0.0, min(1.0, 1.0 - float(contamination)))
    r = puntuado.agg(
        F.count("puntaje_rareza").alias("n_puntuados"),
        F.count(F.lit(1)).alias("n_total"),
        F.avg("puntaje_rareza").alias("media"),
        F.expr(f"percentile_approx(puntaje_rareza, {quantil}, 10000)").alias("corte"),
        F.max("puntaje_rareza").alias("maximo"),
    ).take(1)[0]
    corte = r["corte"]
    raras = (puntuado.filter(F.col("puntaje_rareza") >= F.lit(corte)).count()
             if corte is not None else 0)
    return {"n_total": int(r["n_total"] or 0), "n_puntuados": int(r["n_puntuados"] or 0),
            "n_sin_variables": int((r["n_total"] or 0) - (r["n_puntuados"] or 0)),
            "media_puntaje": r["media"], "corte_puntaje": corte,
            "maximo_puntaje": r["maximo"], "n_en_cola_superior": raras,
            "contamination_configurada": float(contamination)}


def paso_modelos_complementarios(spark, args, unidad_mes, facturas, alertas, fecha_corte: str,
                                 fact_serie=None, kpi4_publicable: bool = True) -> dict:
    """P9: conecta regresión, rareza y convergencia sin inventar señales Gold.

    Los modelos sklearn se ajustan con un extracto acotado por `take`; el puntaje
    se calcula en Spark. Solo JSON de métricas agregadas sale del proceso. La
    rareza no se inserta en `fact_alerta` porque el catálogo vigente no define
    una señal para ella.
    """
    import pandas as pd  # noqa: PLC0415
    from pyspark.sql import functions as F  # noqa: PLC0415

    from src.models import convergencia, mllib, rareza

    evidencia = {"fecha": fecha_corte, "limite_muestra_driver": MAX_FILAS_MODELOS_EVENTO}

    # S9: regresión mensual de combustible. Si los datos no permiten una
    # evaluación fuera de pliegue, se deja constancia agregada sin forzar el fit.
    if "n_senales" not in unidad_mes.columns and alertas is not None:
        unidad_mes = senales_spark.agregar_senales(unidad_mes, alertas)
    volumen = F.when(F.col("rol") == "reparto", F.col("kg_vendidos")) \
               .otherwise(F.col("kg_transportados"))
    regresion_input = unidad_mes.withColumn("kg_base_rol", volumen.cast("double"))
    evaluables = regresion_input.filter((F.col("kg_base_rol") > 0)
                                        & (F.col("gasto_combustible") > 0))
    meses_reg = evaluables.select("anio", "mes").distinct().take(1001)
    if not kpi4_publicable:
        evidencia["combustible"] = {"estado": "bloqueado_por_calidad_kpi4",
                                     "meses_evaluables": len(meses_reg),
                                     "filas_evaluables": evaluables.count()}
    elif len(meses_reg) < 2:
        evidencia["combustible"] = {"estado": "no_evaluable_menos_de_dos_meses",
                                     "meses_evaluables": len(meses_reg),
                                     "filas_evaluables": evaluables.count()}
    else:
        r = mllib.regresion_combustible(regresion_input)
        evidencia["combustible"] = {k: v for k, v in r.items() if k != "residuos"}

    # Isolation Forest / LOF por factura: 2020 y 2022 para ajuste, 2023 para
    # selección/evaluación; sin etiqueta suficiente se conservan los defaults
    # bibliográficos descritos en rareza.py.
    cols_fact = [*rareza.VARIABLES_FACTURA, "anio", "etiqueta_s12", "madura"]
    fact_pd = _muestra_pandas_acotada(facturas, cols_fact, "rareza por factura")
    fact_train, fact_val = rareza.particion_factura(fact_pd)
    fact_val = fact_val[fact_val["madura"].fillna(False).astype(bool)
                        & fact_val["etiqueta_s12"].notna()]
    if len(fact_train.dropna(subset=rareza.VARIABLES_FACTURA)) < 2:
        evidencia["rareza_factura"] = {"estado": "no_evaluable_menos_de_dos_filas_de_ajuste",
                                       "n_muestra": len(fact_pd)}
    else:
        fit_fact = rareza.ajustar(fact_train, fact_val, rareza.VARIABLES_FACTURA,
                                  etiqueta="etiqueta_s12")
        puntuado_fact = rareza.puntuar_spark(facturas, fit_fact["modelo"],
                                             rareza.VARIABLES_FACTURA)
        contamination = float(fit_fact["params"].get("contamination", 0.02))
        evidencia["rareza_factura"] = {
            "estado": "evaluado", "modelo": fit_fact["nombre"], "parametros": fit_fact["params"],
            "criterio": fit_fact["criterio"], "rejilla_precision_at_k": fit_fact["tabla"].to_dict("records"),
            **_metricas_rareza_spark(puntuado_fact, contamination)}

    # Isolation Forest por unidad-mes, ajustado con un extracto limitado. Los
    # meses identificados en pandas solo se usan para seleccionar parámetros;
    # el puntaje de las filas lo aplican los workers Spark.
    cols_um = ["unidad_id", "anio", "mes", "kg_base_rol", "soles_comb_por_t", "n_senales"]
    unidad_pd = _muestra_pandas_acotada(regresion_input, cols_um, "rareza por unidad-mes")
    unidad_pd = rareza.preparar_unidad_mes(unidad_pd)
    val_um = unidad_pd.iloc[0:0]
    train_um = unidad_pd
    if len(unidad_pd.dropna(subset=rareza.VARIABLES_UNIDAD_MES)) < 2:
        evidencia["rareza_unidad_mes"] = {"estado": "no_evaluable_menos_de_dos_filas_de_ajuste",
                                          "n_muestra": len(unidad_pd)}
        unidad_puntuada = None
    else:
        fit_um = rareza.ajustar(train_um, val_um, rareza.VARIABLES_UNIDAD_MES)
        unidad_puntuada = rareza.puntuar_spark(regresion_input, fit_um["modelo"],
                                               rareza.VARIABLES_UNIDAD_MES)
        evidencia["rareza_unidad_mes"] = {
            "estado": "evaluado", "modelo": fit_um["nombre"], "parametros": fit_um["params"],
            "criterio": fit_um["criterio"],
            "rejilla_precision_at_k": fit_um["tabla"].to_dict("records"),
            **_metricas_rareza_spark(unidad_puntuada,
                                    float(fit_um["params"].get("contamination", 0.02)))}

    # Convergencia: se opera sobre una muestra segura en memoria y el JSON solo
    # conserva conteos por grupo/fuente, nunca IDs de facturas/unidades/clientes.
    columnas_alerta = [c for c in ("senal", "factura_id", "unidad_id", "rol", "anio", "mes",
                                    "grado_evidencia") if c in alertas.columns]
    alert_pd = _muestra_pandas_acotada(alertas, columnas_alerta, "convergencia: alertas") \
        if columnas_alerta else pd.DataFrame()
    partes = [convergencia.desde_alertas(alert_pd)] if not alert_pd.empty else []
    if fact_serie is not None:
        serie_cols = ["entidad_tipo", "entidad_id", "anio", "mes", "estado"]
        serie_pd = _muestra_pandas_acotada(fact_serie, serie_cols, "convergencia: detector")
        if not serie_pd.empty:
            partes.append(convergencia.desde_detector(serie_pd))
    if unidad_puntuada is not None:
        cols_scores = ["unidad_id", "anio", "mes", "puntaje_rareza"]
        scores = _muestra_pandas_acotada(unidad_puntuada, cols_scores,
                                         "convergencia: rareza unidad-mes")
        if not scores.empty and scores["puntaje_rareza"].notna().any():
            partes.append(convergencia.desde_rareza(scores.dropna(subset=["puntaje_rareza"])))
    eventos = (pd.concat(partes, ignore_index=True) if partes
               else pd.DataFrame(columns=convergencia.COLUMNAS_EVENTO))
    casos = convergencia.puntaje_convergencia(eventos)
    agregados = {}
    for grupo in ("proveedor", "unidad", "cliente"):
        g = casos[casos["grupo"] == grupo]
        agregados[grupo] = {"entidades_periodo": int(len(g)),
                            "probables": int(g["etiqueta_probable"].sum()) if len(g) else 0,
                            "puntaje_medio": float(g["puntaje_convergencia"].mean()) if len(g) else None}
    evidencia["convergencia"] = {"estado": "calculado", "casos_por_grupo": agregados,
                                  "n_eventos": int(len(eventos)),
                                  "n_fuentes": int(eventos["fuente"].nunique()) if len(eventos) else 0}

    # RF riesgo con separación temporal: entrena en meses anteriores y resume
    # solo el mes más reciente. Se omite con causa si falta clase o contexto.
    riesgo = {"estado": "no_evaluable_sin_contexto_temporal"}
    if "unidad" in agregados and len(unidad_pd):
        base_riesgo = unidad_pd[["unidad_id", "anio", "mes", "kg_base_rol"]].copy()
        etiqueta = casos[casos["grupo"] == "unidad"][["entidad_id", "anio", "mes", "etiqueta_probable"]]
        base_riesgo = base_riesgo.merge(etiqueta, left_on=["unidad_id", "anio", "mes"],
                                        right_on=["entidad_id", "anio", "mes"], how="left")
        base_riesgo["etiqueta_probable"] = base_riesgo["etiqueta_probable"].fillna(0).astype(int)
        periodos = sorted(set(zip(base_riesgo.anio.astype(int), base_riesgo.mes.astype(int))))
        if len(periodos) >= 2:
            ultimo = periodos[-1]
            train_pd = base_riesgo[(base_riesgo.anio < ultimo[0])
                                   | ((base_riesgo.anio == ultimo[0]) & (base_riesgo.mes < ultimo[1]))]
            test_pd = base_riesgo[(base_riesgo.anio == ultimo[0]) & (base_riesgo.mes == ultimo[1])]
            if set(train_pd.etiqueta_probable) == {0, 1} and len(test_pd):
                riesgo_df = spark.createDataFrame(pd.concat([train_pd, test_pd], ignore_index=True)
                                                  .rename(columns={"kg_base_rol": "kg"}))
                modelo_riesgo = convergencia.riesgo_rf(riesgo_df, ["kg", "mes"])
                from pyspark.ml.functions import vector_to_array  # noqa: PLC0415

                prueba_riesgo = modelo_riesgo.transform(
                    spark.createDataFrame(test_pd.rename(columns={"kg_base_rol": "kg"}))
                ).select("etiqueta_probable", vector_to_array("probabilidad_riesgo").getItem(1).alias("p"))
                filas_riesgo = prueba_riesgo.take(MAX_FILAS_MODELOS_EVENTO + 1)
                if len(filas_riesgo) > MAX_FILAS_MODELOS_EVENTO:
                    raise ValueError("convergencia: prueba excede el límite seguro")
                probs = [float(f["p"]) for f in filas_riesgo if f["p"] is not None]
                y = [int(f["etiqueta_probable"]) for f in filas_riesgo]
                riesgo = {"estado": "evaluado_temporal", "periodo_prueba": f"{ultimo[0]:04d}-{ultimo[1]:02d}",
                          "n_prueba": len(y), "probabilidad_media": sum(probs) / len(probs) if probs else None,
                          "casos_sobre_umbral_050": sum(p >= 0.5 for p in probs),
                          "positivos_prueba": sum(y)}
            else:
                riesgo = {"estado": "no_evaluable_sin_dos_clases_en_entrenamiento",
                          "periodo_prueba": f"{ultimo[0]:04d}-{ultimo[1]:02d}"}
    evidencia["riesgo_rf"] = riesgo
    destino = {
        "combustible": _guardar_evidencia_modelo(args.lake_uri, "combustible", fecha_corte,
                                                   evidencia["combustible"]),
        "rareza": _guardar_evidencia_modelo(args.lake_uri, "rareza", fecha_corte,
                                             {k: v for k, v in evidencia.items()
                                              if k.startswith("rareza_")}),
        "convergencia": _guardar_evidencia_modelo(args.lake_uri, "convergencia", fecha_corte,
                                                   {k: v for k, v in evidencia.items()
                                                    if k in {"fecha", "limite_muestra_driver",
                                                             "convergencia", "riesgo_rf"}}),
    }
    return {"evidencia": destino, "resumen": {k: v.get("estado", "evaluado")
                                                 for k, v in evidencia.items()
                                                 if isinstance(v, dict)}}


def modo_evento(spark, args) -> dict:
    """Corrida normal por evento: Silver → hechos y dimensiones de Gold."""
    resumen = _pendiente("evento")
    import datetime as dt  # noqa: PLC0415

    resumen["escrito"].append(paso_mapreduce(spark, args))
    resumen["escrito"].extend(paso_dimensiones(spark, args))
    resumen["escrito"].append(paso_balance(spark, args))
    ventas = leer_silver(spark, "ventas_unidad_mes")
    gastos = leer_silver(spark, "gastos")
    unidades = leer_silver(spark, "unidades")
    unidad_mes_base = hecho_unidad_mes.construir(ventas, gastos, unidades)
    entradas = entradas_de_senales(spark, args)
    resumen["escrito"].append(paso_calidad_silver(spark, args))
    calidad_kpi4 = estado_calidad_kpi4(spark, args)
    if calidad_kpi4["publicable"]:
        unidad_mes_puntuado = senales_spark.kpi4(unidad_mes_base)
        entradas["unidad_mes"] = unidad_mes_puntuado
    else:
        from pyspark.sql import functions as F  # noqa: PLC0415

        print(f"[evento] KPI 4 bloqueado por calidad Silver: {calidad_kpi4['motivo']}")
        volumen = F.when(F.col("rol") == "reparto", F.col("kg_vendidos")) \
                   .otherwise(F.col("kg_transportados"))
        unidad_mes_puntuado = (unidad_mes_base
                               .withColumn("kg_base_rol", volumen.cast("double"))
                               .withColumn("soles_comb_por_t", F.lit(None).cast("double"))
                               .withColumn("z", F.lit(None).cast("double"))
                               .withColumn("puntaje", F.lit(None).cast("double"))
                               .withColumn("alerta_base", F.lit(False))
                               .withColumn("estado_puntaje", F.lit("calidad_fuente_bloqueada")))
    senales = paso_senales(spark, args, entradas)
    if senales["tabla"]:
        resumen["escrito"].append(senales["tabla"])
    resumen["senales"] = senales["senales"]
    resumen["senales_sin_fuente"] = senales["omitidas"]
    resumen["kpi_4_publicable"] = calidad_kpi4["publicable"]
    resumen["kpi_4_motivo"] = calidad_kpi4["motivo"]
    alertas_regla = senales.pop("alertas_df")
    resumen["escrito"].append(paso_unidad_mes(spark, unidad_mes_puntuado, alertas_regla))
    resumen["escrito"].append(paso_fact_serie(spark, unidad_mes_puntuado,
                                               entradas["ventas_detalle"], args.lake_uri))
    fecha_corte = dt.date.today().isoformat()
    facturas = tabla_de_modelado(spark, args, fecha_corte)
    resumen["escrito"].append(paso_modelo_factura(spark, args, facturas=facturas))
    modelo = paso_modelo_s12(spark, args, facturas=facturas, fecha_corte=fecha_corte)
    if modelo["tabla"]:
        resumen["escrito"].append(modelo["tabla"])
    resumen["modelo_s12"] = modelo["version"]
    if entorno.de_lago(args.lake_uri) == entorno.DEMO:
        # Regresion, rareza y convergencia solo dejan evidencia agregada: no escriben alertas ni
        # ningun indicador. En la demostracion no hay evidencia que guardar y se ahorra ese tiempo.
        print("[evento] demostracion: sin modelos complementarios (no producen alertas)")
        resumen["modelos_complementarios"] = {"estado": "omitidos_en_demostracion"}
        return resumen
    alertas_gold = leer_gold(spark, TABLA_ALERTA)
    serie_gold = leer_gold(spark, "fact_serie") if iceberg.existe(spark, "fact_serie") else None
    resumen["modelos_complementarios"] = paso_modelos_complementarios(
        spark, args, unidad_mes_puntuado, facturas, alertas_gold, fecha_corte,
        fact_serie=serie_gold, kpi4_publicable=calidad_kpi4["publicable"])
    return resumen


def modo_entrenar(spark, args) -> dict:
    """Reentrena S12, ejecuta la evaluación del informe y guarda evidencia agregada."""
    import datetime as dt  # noqa: PLC0415
    import pandas as pd  # noqa: PLC0415
    from pyspark.sql import functions as F  # noqa: PLC0415

    from src.common import lake_io
    from src.models import entrenamiento, registro

    resumen = _pendiente("entrenar")
    corte = dt.date.today().isoformat()
    base_modelo = registro.ruta_base(lake_uri=args.lake_uri)
    from src.models import mllib  # noqa: PLC0415

    # Población del modelo y historial de la serie (mllib.tabla_del_modelo): se calcula una vez
    # y se guarda en memoria, porque la evaluación la recorre en cada mes y combinación.
    facturas = mllib.tabla_del_modelo(tabla_de_modelado(spark, args, corte)).cache()
    print(f"[entrenar] {facturas.count()} facturas con registro en logística")
    previo = registro.vigente(base_modelo)
    r = entrenamiento.entrenar_y_registrar(facturas, corte, base=base_modelo)
    resumen.update({"estado": r["estado"], "promovido": r["promovido"]})
    if r.get("ficha"):
        resumen["escrito"].append(r["ficha"]["ruta"])
    if r["estado"] == "registrado":
        alertas = (leer_gold(spark, TABLA_ALERTA)
                   .filter(F.col("senal").isin("S2", "S6"))
                   .select("factura_id", "senal").dropDuplicates().take(100_000))
        referencia = pd.DataFrame([a.asDict() for a in alertas], columns=["factura_id", "senal"])
        evaluacion = entrenamiento.evaluar_modelos(facturas, referencia)
        evaluacion["grilla_rf"] = r["ficha"]["metricas"].get("grilla_rf")
        evaluacion["rf_seleccionado"] = {
            "numTrees": r["ficha"]["metricas"].get("rf_num_trees"),
            "maxDepth": r["ficha"]["metricas"].get("rf_max_depth"),
            "umbral": r["ficha"].get("umbral"),
        }
        if r.get("promovido"):
            ficha = r["ficha"]
            ficha["metricas"]["usa_regla"] = evaluacion["usa_regla"]
            lake_io.escribir_json(
                ficha["metricas"],
                f"{registro.ruta_corrida(corte, base=base_modelo)}/metricas.json",
            )
            if evaluacion["usa_regla"]:
                # Paso la validacion pero no supera a la regla hacia adelante: no queda vigente.
                registro.revertir_promocion(previo, base=base_modelo)
                resumen["promovido"] = False
            else:
                lake_io.escribir_json(ficha, registro.ruta_vigente(base=base_modelo))
        resumen["usa_regla"] = evaluacion["usa_regla"]
    else:
        evaluacion = {"estado": r["estado"], "motivo": "no hay entrenamiento evaluable al corte",
                      "usa_regla": True}
        resumen["usa_regla"] = True
    evidencia = f"{registro.ruta_corrida(corte, base=base_modelo)}/evaluacion.json"
    lake_io.escribir_json(evaluacion, evidencia)
    resumen["escrito"].append(evidencia)
    return resumen


def leer_gold(spark, tabla: str):
    return spark.table(iceberg.nombre(tabla))


MESES_CON_VENTAS_POR_CLIENTE = ["2019-09", "2020-05", "2021-02", "2024-04"]   # catalogo, S5 y S10


def modo_operacion(spark, args) -> dict:
    """Tabla 4.8e mes a mes con las tablas de Gold, en gold/fact_operacion por MERGE."""
    import pandas as pd  # noqa: PLC0415

    from src.glue import operacion  # noqa: PLC0415

    resumen = _pendiente("operacion")
    tablas = {"fact_alerta": leer_gold(spark, TABLA_ALERTA),
              "modelo_factura": leer_gold(spark, "modelo_factura")}
    for opcional in ("fact_serie", "fact_balance_planta"):
        if iceberg.existe(spark, opcional):
            tablas[opcional] = leer_gold(spark, opcional)
    partes = [operacion.medir_tramo("facturas", tablas)]
    if "fact_serie" in tablas:
        partes.append(operacion.medir_tramo("unidades", tablas))
    else:
        print("[operacion] tramo de unidades sin fact_serie")
    partes.append(operacion.medir_tramo("clientes", tablas, meses=MESES_CON_VENTAS_POR_CLIENTE))
    medidas = pd.concat(partes, ignore_index=True)
    medidas = pd.concat([medidas, operacion.estabilidad_trimestral(medidas)], ignore_index=True)
    resumen["escrito"].append(iceberg.escribir_merge(spark, operacion.a_spark(spark, medidas),
                                                     TABLA_OPERACION, LLAVE_OPERACION))
    return resumen


def factores_de(texto: str) -> tuple[int, ...]:
    """«1,10,100» -> (1, 10, 100); cada factor debe ser un entero positivo."""
    factores = tuple(int(x) for x in str(texto).split(",") if x.strip())
    if not factores or any(f < 1 for f in factores):
        raise ValueError(f"factores de réplica inválidos: {texto!r}")
    return factores


def modo_escala(spark, args) -> dict:
    """Tabla 3.11: MapReduce SQL y RDD sobre Silver ×factor, con los trabajadores de la corrida."""
    import datetime as dt  # noqa: PLC0415

    from src.common import lake_io, rutas  # noqa: PLC0415
    from src.glue import escalabilidad  # noqa: PLC0415

    resumen = _pendiente("escala")
    r = escalabilidad.medir(spark, leer_silver(spark, "compras_glp"),
                            leer_silver(spark, "ventas_detalle"), factores_de(args.factores))
    trabajadores = args.trabajadores or r["executors"] + 1   # executors más el driver, como Glue
    marca = dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H%M%SZ")
    destino = rutas.ruta("gold", "_escalabilidad", f"trabajadores={trabajadores}",
                         f"corrida={marca}.json", lake_uri=args.lake_uri)
    lake_io.escribir_json({"trabajadores": trabajadores, **r}, destino)
    for m in r["mediciones"]:
        print(f"[escala] x{m['factor']}: pares={m['pares_map']} sql={m['segundos_sql']}s "
              f"rdd={m['segundos_rdd']}s iguales={m['totales_iguales']} etapas={m['etapas_plan']}")
    resumen["escrito"].append(destino)
    return resumen


DESPACHO = {"evento": modo_evento, "entrenar": modo_entrenar, "operacion": modo_operacion,
            "escala": modo_escala}


def ejecutar(spark, args) -> dict:
    """Corre el modo pedido sobre las bases del catalogo que le tocan a su lago (ADR 0034)."""
    global _base_silver                          # noqa: PLW0603
    donde = entorno.de_lago(args.lake_uri)
    if donde == entorno.DEMO and args.modo != "evento":
        raise ValueError(f"la demostracion solo corre --modo evento, no {args.modo}: los datos "
                         "sinteticos no entrenan ni miden nada")
    silver_previa, _base_silver = _base_silver, entorno.BASES_SILVER[donde]
    gold_previa = iceberg.usar_base(entorno.BASES_GOLD[donde])
    print(f"[{args.modo}] entorno {donde}: lee {_base_silver}, escribe {iceberg.base_activa()}")
    try:
        return DESPACHO[args.modo](spark, args)
    finally:
        _base_silver = silver_previa
        iceberg.usar_base(gold_previa)


def main(argv: list[str] | None = None) -> dict:
    args = argumentos(argv)
    spark = crear_sesion(args.lake_uri, args.catalogo)
    try:
        resumen = ejecutar(spark, args)
    finally:
        if not args.lake_uri.startswith("s3://"):
            spark.stop()                 # en Glue la sesion la cierra el servicio
    print(resumen)
    return resumen


if __name__ == "__main__":
    main()
