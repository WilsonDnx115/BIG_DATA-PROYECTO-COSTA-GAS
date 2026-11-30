"""Entrenamiento completo del clasificador S12 con registro y cortes de deriva (FR13).

Informe v17, 4.3 («Cómo se usa») y Tabla 4.8b. Cada reentrenamiento hace, en este orden:

  1. separa las etiquetas maduras antes del corte: los MESES_VALIDACION meses más recientes
     validan y los anteriores entrenan (la misma partición que la evaluación hacia adelante);
  2. entrena el Random Forest (`mllib.entrenar_clasificador_s12`) y elige el umbral en la
     validación (`mllib.elegir_umbral`: el menor con precisión ≥ META_PRECISION);
  3. mide en la validación la precisión y el recall con ese umbral y la PR-AUC de MLlib;
  4. guarda los cortes de deciles de cada variable del entrenamiento (`deriva`), que el
     PSI necesita: si se recalculan con los datos nuevos, el PSI sale casi cero siempre;
  5. registra la corrida (`registro.guardar`) y la promueve solo si mejora al vigente
     (`registro.promover_si_mejora`: sube la precisión y el recall alcanza 0.50).

Los cortes viajan dentro de la ficha (`metricas["cortes_deriva"]`), así el vigente.json que
lee la puntuación ya trae lo necesario para medir la deriva de las facturas nuevas.
"""
from __future__ import annotations

import pandas as pd

from src.common import config
from src.models import deriva, metricas, mllib, registro

# Variables cuya deriva se vigila: las numéricas de la Tabla 4.6, en su escala original
# (sin el centinela −1, que movería los deciles).
VARIABLES_DERIVA = ("kg", "usd_kg_vs_mediana", "desvio_tc", "ratio_carga_capacidad")


def particion(modelo_factura, corte: str, meses_validacion: int = config.MESES_VALIDACION):
    """(entrenamiento, validación) con las etiquetas maduras antes de `corte`, o None si no alcanza."""
    from pyspark.sql import functions as F  # noqa: PLC0415

    corte_col = F.lit(str(corte)).cast("date")
    conocidas = modelo_factura.filter((F.col("fecha_madurez") < corte_col) & F.col(mllib.ETIQUETA).isNotNull())
    meses = sorted({(r["anio"], r["mes"]) for r in conocidas.select("anio", "mes").distinct().take(1000)})
    if len(meses) <= meses_validacion:
        return None
    inicio = F.lit(str(mllib._primer_dia(*meses[-meses_validacion]))).cast("date")  # noqa: SLF001
    return conocidas.filter(F.col("fecha") < inicio), conocidas.filter(F.col("fecha") >= inicio)


def _pandas(df, columnas, limite: int = 100_000) -> pd.DataFrame:
    """Muestra acotada con take(), nunca collect(): el entrenamiento son unos cientos de facturas."""
    filas = df.select(*columnas).take(limite)
    return pd.DataFrame([r.asDict() for r in filas], columns=list(columnas))


def evaluar_modelos(modelo_factura, alertas_regla: pd.DataFrame | None = None) -> dict:
    """Evaluación inicial y hacia adelante con matrices, bootstrap, PR-AUC y regla S2+S6."""
    inicial = mllib.evaluar_2022_2023(modelo_factura, alertas_regla=alertas_regla)
    if inicial.get("estado") == "evaluado":
        y, pred = metricas.pares_desde_matriz(**{
            k: int(inicial[k]) for k in ("tp", "fp", "fn", "tn")})
        inicial["precision_ic_bootstrap"] = metricas.bootstrap_precision(y, pred)
    else:
        inicial["precision_ic_bootstrap"] = None
    mensual = mllib.evaluar_s12(modelo_factura, inicio=config.INICIO_EVAL_ADELANTE,
                                fin="2023-07", alertas_regla=alertas_regla)
    acumulado = metricas.acumular(mensual)
    comparacion = metricas.acumular_comparacion(mensual)

    def promedio_ponderado(columna: str):
        pares = [(float(r[columna]), int(r["n_prueba"])) for _, r in mensual.iterrows()
                 if r.get("estado") == "evaluado" and pd.notna(r.get(columna))
                 and int(r.get("n_prueba") or 0) > 0]
        denominador = sum(n for _, n in pares)
        return sum(v * n for v, n in pares) / denominador if denominador else None

    supera = (comparacion or {}).get("modelo_supera_a_la_regla")
    evaluados = mensual[mensual["estado"] == "evaluado"] if "estado" in mensual else mensual.iloc[0:0]
    top_k = int(evaluados["top_k"].sum()) if "top_k" in evaluados else 0
    tp_top = int(evaluados["tp_top_k"].sum()) if "tp_top_k" in evaluados else 0
    return {
        "estado": "evaluado" if acumulado["meses_evaluados"] else "sin_meses_evaluables",
        "evaluacion_2022_2023": inicial,
        "ventana_hacia_adelante": {"inicio": config.INICIO_EVAL_ADELANTE, "fin": "2023-07"},
        "matriz_acumulada": acumulado,
        "comparacion_s2_s6": comparacion,
        "pr_auc_mllib_ponderada": promedio_ponderado("pr_auc_mllib"),
        "precision_promedio_ponderada": promedio_ponderado("precision_promedio"),
        "resultados_mensuales": mensual.to_dict("records"),
        # Las TOP_FACTURAS_MES de mayor probabilidad de cada mes evaluado, sin umbral.
        "top_mensual": {"facturas_por_mes": config.TOP_FACTURAS_MES, "revisadas": top_k,
                        "aciertos": tp_top, "precision": tp_top / top_k if top_k else None},
        "usa_regla": supera is not True,
        "motivo_usa_regla": ("RF no supera la precisión de S2+S6 o la comparación no es evaluable"
                             if supera is not True else None),
    }


def entrenar(modelo_factura, corte: str) -> dict:
    """Pasos 1 a 4. Devuelve el modelo, el umbral, las métricas de validación y los cortes."""
    from pyspark.sql import functions as F  # noqa: PLC0415

    partes = particion(modelo_factura, corte)
    if partes is None:
        return {"estado": "no_evaluable_sin_meses_suficientes", "corte": str(corte)}
    entrenamiento, validacion = partes
    clases = {r[mllib.ETIQUETA] for r in entrenamiento.select(mllib.ETIQUETA).distinct().take(3)}
    if clases != {0.0, 1.0}:
        return {"estado": "no_evaluable_entrenamiento_sin_dos_clases", "corte": str(corte)}

    grilla = mllib.elegir_hiperparametros(entrenamiento, validacion)
    if grilla["elegida"] is None:
        return {"estado": "no_evaluable_grilla_vacia", "corte": str(corte), "grilla": grilla}
    elegido = grilla["elegida"]
    modelo = mllib.entrenar_clasificador_s12(entrenamiento.withColumn("madura", F.lit(True)),
                                            elegido["numTrees"], elegido["maxDepth"])
    referencias = mllib.entrenar_referencias(entrenamiento.withColumn("madura", F.lit(True)))
    pares = mllib._probabilidades(modelo, validacion)  # noqa: SLF001
    umbral = mllib.elegir_umbral(pares)
    pr_auc = metricas.pr_auc_mllib(modelo.transform(mllib.preparar_variables(validacion)))
    cortes = deriva.deciles_entrenamiento(_pandas(entrenamiento, VARIABLES_DERIVA), VARIABLES_DERIVA)
    return {"estado": "entrenado", "corte": str(corte), "modelo": modelo, "umbral": umbral["umbral"],
            "grilla": grilla,
            "metricas": {"precision": umbral["precision"], "recall": umbral["recall"],
                         "cumple_meta": umbral["cumple_meta"], "pr_auc": pr_auc,
                         "umbral": umbral["umbral"], "n_entrenamiento": entrenamiento.count(),
                         "n_validacion": validacion.count(), "cortes_deriva": cortes,
                         "rf_num_trees": elegido["numTrees"],
                         "rf_max_depth": elegido["maxDepth"],
                         "importancias_rf": mllib.importancias(modelo),
                         "reglas_arbol": mllib.reglas(referencias["arbol"]),
                         "importancias_arbol": mllib.importancias(referencias["arbol"])}}


def entrenar_y_registrar(modelo_factura, corte: str, base: str | None = None,
                         actual: dict | None = None) -> dict:
    """Pasos 1 a 5: entrena, registra la corrida con fecha `corte` y decide la promoción."""
    resultado = entrenar(modelo_factura, corte)
    if resultado["estado"] != "entrenado":
        return {**resultado, "promovido": False}
    metricas_registro = {**resultado["metricas"], "grilla_rf": resultado.get("grilla")}
    ficha = registro.guardar(resultado["modelo"], metricas_registro, base=base, fecha=str(corte),
                             umbral=resultado["umbral"])
    promovido = registro.promover_si_mejora(ficha, actual=actual, base=base)
    return {"estado": "registrado", "ficha": ficha, "promovido": promovido}


def deriva_de_nuevas(pdf_nuevas: pd.DataFrame, ficha: dict) -> dict:
    """PSI de las facturas nuevas contra los cortes que guardó el modelo vigente."""
    resultado = deriva.evaluar(pdf_nuevas, ficha["metricas"]["cortes_deriva"])
    return {**resultado, "requiere_reentreno": deriva.requiere_reentreno(resultado)}
