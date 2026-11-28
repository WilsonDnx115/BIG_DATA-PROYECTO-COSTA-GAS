"""Dimensiones del modelo estrella de Gold (W08, informe Tabla 4.9).

Seis dimensiones, todas en Iceberg y sin datos personales: de las personas y de
las contrapartes solo viaja el hash que ya trae Silver, nunca el nombre, el DNI
ni el RUC (`dim_contraparte` guarda si el RUC es valido, no el RUC).

Ninguna dimension se particiona: son tablas chicas y el particionado solo
tendria sentido en los hechos.
"""
from __future__ import annotations

from pathlib import Path

from src.common import config, limpieza
from src.glue import iceberg, senales_spark

# Unidad de transporte si su clase o su uso la nombran; si no, de reparto.
PATRON_TRANSPORTE = "CISTERNA|TRACTO|GRANELERO|REMOLQUE|SEMIRREMOLQUE"

# Fuentes de movimiento que aportan placas al universo de `dim_unidad`, y que rol
# implica haber visto la placa en cada una. La regla es la de CLAUDE.md: las
# compras de GLP a granel las hacen cisternas (transporte) y las ventas por
# unidad son reparto. Un gasto de combustible no dice el rol: dice que la unidad
# existe, y por eso `gastos` aporta la placa con rol nulo.
#
# Que esten TODAS las fuentes que usan los hechos es lo que mantiene la
# integridad referencial de AR05: la corrida del 28/11 dejo 45 filas de
# `fact_unidad_mes` sin pareja porque `gastos` y `ventas_unidad_mes` no entraban
# aqui (evidencia: docs/evidencias/corrida_gold_2026-11-28.md).
ROL_POR_FUENTE = {
    "compras": "transporte",
    "ventas": "reparto",
    "ventas_unidad_mes": "reparto",
    "gastos": None,
}

# Columnas de `dim_unidad`, en el orden del DDL. Fuente unica del esquema: si
# cambia esta tupla hay que regenerar `sql/athena/ddl/gold_dim_unidad.sql` en el
# mismo cambio, y `tests/test_dimensiones.py` lo exige.
COLUMNAS_UNIDAD = ("placa_norm", "empresa", "marca", "clase", "capacidad_kg",
                   "habilitada_glp", "rol", "rol_origen", "presente_en_maestro")
PATRON_PRESENTACION = limpieza._RE_PRESENTACION.pattern   # noqa: SLF001
PATRON_DIGITOS = "([0-9]+)"

LLAVES: dict[str, list[str]] = {
    "dim_tiempo": ["id_tiempo"],
    "dim_unidad": ["placa_norm"],
    "dim_persona": ["persona_hash", "tipo"],
    "dim_producto": ["articulo_codigo"],
    "dim_contraparte": ["documento_hash"],
    "dim_senal": ["id_senal"],
}


def dim_tiempo(spark, anio_ini: int | None = None, anio_fin: int | None = None):
    """Generada, no leida: un mes por fila, con la ventana de analisis y 2020."""
    from pyspark.sql import functions as F  # noqa: PLC0415

    ini, fin = anio_ini or config.ANIO_INI, anio_fin or config.ANIO_FIN
    anios = spark.range(ini, fin + 1).withColumnRenamed("id", "anio")
    meses = spark.range(1, 13).withColumnRenamed("id", "mes")
    return (anios.crossJoin(meses)
            .withColumn("anio", F.col("anio").cast("int"))
            .withColumn("mes", F.col("mes").cast("int"))
            .withColumn("id_tiempo", F.col("anio") * 100 + F.col("mes"))
            .withColumn("trimestre", ((F.col("mes") - 1) / 3 + 1).cast("int"))
            .withColumn("en_ventana_analisis",
                        (F.col("anio") >= config.ANIO_INI) & (F.col("anio") <= config.ANIO_FIN))
            .withColumn("pandemia_2020", F.col("anio") == F.lit(config.ANIO_PILOTO))
            .select("id_tiempo", "anio", "mes", "trimestre",
                    "en_ventana_analisis", "pandemia_2020")
            .orderBy("id_tiempo"))


def placas_vistas(fuentes: dict):
    """Placas vistas en los movimientos, con los roles que implican sus fuentes.

    Devuelve una fila por placa con `roles_vistos`, el conjunto de roles que las
    fuentes implican. `collect_set` descarta los nulos, asi que una placa que
    solo aparece en `gastos` llega con el conjunto vacio: entra al universo sin
    que nadie le atribuya un rol.
    """
    from functools import reduce  # noqa: PLC0415

    from pyspark.sql import functions as F  # noqa: PLC0415

    partes = []
    for nombre, df in fuentes.items():
        if df is None or "placa_norm" not in df.columns:
            continue
        rol = ROL_POR_FUENTE[nombre]
        partes.append(df.select(
            "placa_norm",
            (F.lit(rol) if rol else F.lit(None).cast("string")).alias("rol_visto"),
        ).filter(F.col("placa_norm").isNotNull()).distinct())
    if not partes:
        return None
    todas = reduce(lambda a, b: a.unionByName(b), partes)
    return (todas.groupBy("placa_norm")
            .agg(F.array_sort(F.collect_set("rol_visto")).alias("roles_vistos")))


def dim_unidad(unidades, compras=None, ventas=None, gastos=None, ventas_unidad_mes=None):
    """Una fila por placa: rol, capacidad, habilitacion GLP, empresa y si esta en el maestro.

    El universo son las placas vistas en los movimientos mas las del maestro de
    vehiculos; `presente_en_maestro` dice si la placa figura en el maestro, que
    es justo lo que miran S4 y S7. **Toda fuente que alimente un hecho tiene que
    entrar aqui**, o el hecho queda con filas huerfanas que desaparecen del
    tablero sin avisar (AR05).

    El rol sale del maestro cuando su clase o su uso lo nombran. Cuando el
    maestro no lo dice, se deduce del movimiento, y `rol_origen` deja escrito de
    donde vino: `maestro`, `movimiento` o `movimiento_ambiguo` cuando la misma
    placa compro a granel y vendio por unidad. En ese caso el rol queda **nulo**:
    la unidad no es evaluable en el modelo base, que es distinto de elegirle uno.
    """
    from pyspark.sql import functions as F  # noqa: PLC0415

    texto = F.upper(F.concat_ws(" ", F.coalesce(F.col("clase"), F.lit("")),
                                F.coalesce(F.col("uso"), F.lit(""))))
    maestro = (unidades
               .filter(F.col("placa_norm").isNotNull())
               .withColumn("texto", texto)
               .withColumn("rol",
                           F.when(F.col("texto").rlike(PATRON_TRANSPORTE), F.lit("transporte"))
                           .when(F.length(F.trim(F.col("texto"))) > 0, F.lit("reparto")))
               .groupBy("placa_norm")
               .agg(F.max("empresa").alias("empresa"),
                    F.max("marca").alias("marca"),
                    F.max("clase").alias("clase"),
                    F.max("capacidad_glp_kg").alias("capacidad_kg"),
                    F.max(F.col("traslada_gas").cast("int")).cast("boolean").alias("habilitada_glp"),
                    F.max("rol").alias("rol"))
               .withColumn("presente_en_maestro", F.lit(True)))

    vistos = placas_vistas({"compras": compras, "ventas": ventas, "gastos": gastos,
                            "ventas_unidad_mes": ventas_unidad_mes})
    vacio = F.array().cast("array<string>")

    universo = maestro.select("placa_norm")
    if vistos is not None:
        universo = universo.unionByName(vistos.select("placa_norm"))
    salida = universo.distinct().join(F.broadcast(maestro), "placa_norm", "left_outer")
    salida = (salida.join(vistos, "placa_norm", "left_outer") if vistos is not None
              else salida.withColumn("roles_vistos", vacio))

    roles = F.coalesce(F.col("roles_vistos"), vacio)
    del_movimiento = F.when(F.size(roles) == 1, F.element_at(roles, 1))
    return (salida
            .withColumn("presente_en_maestro",
                        F.coalesce(F.col("presente_en_maestro"), F.lit(False)))
            .withColumn("rol_origen",
                        F.when(F.col("rol").isNotNull(), F.lit("maestro"))
                        .when(del_movimiento.isNotNull(), F.lit("movimiento"))
                        .when(F.size(roles) > 1, F.lit("movimiento_ambiguo")))
            .withColumn("rol", F.coalesce(F.col("rol"), del_movimiento))
            .select(*COLUMNAS_UNIDAD))


def dim_persona(compras=None, ventas=None):
    """Solo el hash y el tipo. Ninguna columna de nombre ni de documento."""
    from pyspark.sql import functions as F  # noqa: PLC0415

    partes = []
    if compras is not None and "conductor_hash" in compras.columns:
        partes.append(compras.select(F.col("conductor_hash").alias("persona_hash"))
                      .withColumn("tipo", F.lit("conductor")))
    if ventas is not None and "vendedor_hash" in ventas.columns:
        partes.append(ventas.select(F.col("vendedor_hash").alias("persona_hash"))
                      .withColumn("tipo", F.lit("vendedor")))
    if not partes:
        return None
    df = partes[0]
    for otro in partes[1:]:
        df = df.unionByName(otro)
    return df.filter(F.col("persona_hash").isNotNull()).distinct()


def dim_producto(ventas):
    """Presentacion en kg, GLP-E o GLP-G y marca (sin fuente todavia: queda nula)."""
    from pyspark.sql import functions as F  # noqa: PLC0415

    presentacion = F.regexp_extract(F.upper(F.col("articulo")), PATRON_PRESENTACION, 0)
    return (ventas.filter(F.col("es_glp"))
            .select("articulo_codigo", "articulo")
            .distinct()
            .withColumn("coincidencia", presentacion)
            .withColumn("presentacion_kg",
                        F.when(F.col("coincidencia") != "",
                               F.regexp_extract(F.col("coincidencia"),
                                                PATRON_DIGITOS, 1).cast("double")))
            .withColumn("producto", F.when(F.col("presentacion_kg").isNotNull(), F.lit("GLP-E"))
                        .otherwise(F.lit("GLP-G")))
            # La entrega no trae marca comercial por articulo: se declara nula,
            # no se inventa. Se llena cuando la empresa entregue ese maestro.
            .withColumn("marca", F.lit(None).cast("string"))
            .drop("coincidencia"))


def dim_contraparte(maestro):
    """Hash, tipo, si el RUC es valido y capacidad. El RUC no se publica."""
    from pyspark.sql import functions as F  # noqa: PLC0415

    if maestro is None:
        return None
    columnas = [F.col("documento_hash"),
                F.col("clase_documento").alias("tipo"),
                F.col("ruc_valido"),
                F.col("capacidad_kg")]
    for opcional in ("estado", "canal"):
        if opcional in maestro.columns:
            columnas.append(F.col(opcional))
    return maestro.select(*columnas).filter(F.col("documento_hash").isNotNull()).distinct()


CATALOGO_YAML = Path(__file__).resolve().parents[1] / "signals" / "catalogo.yaml"
ESQUEMA_SENAL = ("id_senal string, descripcion string, resolucion string, "
                 "ventana string, estado string, grado_evidencia string")


def _catalogo_yaml(ruta: Path | None = None) -> dict:
    """Resolucion, ventana y estado de cada senal, del catalogo S1-S12.

    La Tabla 4.9 pide esos tres campos en `dim_senal` y solo viven en el
    catalogo YAML; si falta el archivo quedan nulos, nunca inventados.
    """
    import yaml  # noqa: PLC0415

    if ruta is not None:
        if not ruta.exists():
            return {}
        contenido = ruta.read_text(encoding="utf-8")
    else:
        from importlib.resources import files  # noqa: PLC0415

        contenido = files("src.signals").joinpath("catalogo.yaml").read_text(encoding="utf-8")
    datos = yaml.safe_load(contenido) or {}
    return datos.get("senales", {})


def dim_senal(spark, ruta_catalogo: Path | None = None):
    """Catalogo S1-S12: descripcion, resolucion, ventana, estado y evidencia (Tabla 4.9).

    La descripcion y el grado de evidencia salen del catalogo de Frank
    (`senales_spark.CATALOGO`), que es el que usa el detector; la resolucion, la
    ventana y el estado salen del YAML, que es donde se declaran.
    """
    detalle = _catalogo_yaml(ruta_catalogo)
    filas = []
    for codigo, (descripcion, grado) in sorted(senales_spark.CATALOGO.items(),
                                               key=lambda kv: int(kv[0][1:])):
        d = detalle.get(codigo, {})
        filas.append((codigo, descripcion, d.get("resolucion"), d.get("ventana"),
                      d.get("estado"), grado))
    return spark.createDataFrame(filas, ESQUEMA_SENAL)


def construir(spark, fuentes: dict) -> dict:
    """Las seis dimensiones. Las que todavia no tienen fuente no se devuelven."""
    salida = {
        "dim_tiempo": dim_tiempo(spark),
        "dim_senal": dim_senal(spark),
        "dim_persona": dim_persona(fuentes.get("compras"), fuentes.get("ventas")),
        "dim_contraparte": dim_contraparte(fuentes.get("maestro")),
    }
    if fuentes.get("unidades") is not None:
        salida["dim_unidad"] = dim_unidad(
            fuentes["unidades"], fuentes.get("compras"), fuentes.get("ventas"),
            gastos=fuentes.get("gastos"),
            ventas_unidad_mes=fuentes.get("ventas_unidad_mes"))
    if fuentes.get("ventas") is not None:
        salida["dim_producto"] = dim_producto(fuentes["ventas"])
    return {k: v for k, v in salida.items() if v is not None}


def construir_y_escribir(spark, fuentes: dict, base: str = iceberg.BASE_GOLD) -> list[str]:
    """MERGE de cada dimension en su tabla Iceberg, sin particionar."""
    escritas = []
    for tabla, df in construir(spark, fuentes).items():
        iceberg.crear_si_no_existe(spark, df, tabla, particiones=(), base=base)
        escritas.append(iceberg.escribir_merge(spark, df, tabla, LLAVES[tabla], base=base))
    return escritas
