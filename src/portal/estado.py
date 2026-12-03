"""Estado del lago para el portal (W22, M9).

Responde lo que el operador necesita ver despues de una carga, sin abrir la
consola de AWS:

* cuantas entradas de manifiesto hay por fecha de carga (`_manifests/`), que es
  el recuento de archivos que de verdad entraron a Bronze;
* el ultimo control de calidad por tabla (`silver/_control/`), con su fecha;
* el resultado del ultimo entrenamiento de S12 (`gold/_modelos/s12/`), para que
  el portal muestre lo que midio esa corrida y no un conteo de filas.

Con `entorno: demo` responde lo mismo del lago de la demostracion (`scaletest/`, ADR 0034) y agrega
`avance`: la hora de la ultima escritura de cada capa, para seguir en vivo el recorrido de la entrega
sintetica hasta Gold.

No lee Bronze ni los archivos crudos: solo manifiestos y control de calidad, que
no llevan datos personales. Los conteos salen de listar claves, asi que la
funcion no descarga ningun objeto del lago.
"""
from __future__ import annotations

import json
import os
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from src.common import config, entorno, rutas
from src.portal import manejar

PREFIJO_MANIFIESTOS = "_manifests/"
PREFIJO_CONTROL = "silver/_control/"
PREFIJO_MODELOS = "gold/_modelos/s12/"
VIGENTE = "vigente.json"
MAXIMO_CLAVES = 10_000


def _bucket() -> str:
    return os.environ.get("LAKE_BUCKET", config.BUCKET)


def claves(prefijo: str, cliente=None) -> list[str]:
    """Claves bajo un prefijo, en S3 o en el lago local de las pruebas."""
    if rutas.es_s3():
        import boto3  # noqa: PLC0415

        s3 = cliente or boto3.client("s3")
        pag = s3.get_paginator("list_objects_v2")
        salida = []
        for pagina in pag.paginate(Bucket=_bucket(), Prefix=prefijo):
            salida.extend(o["Key"] for o in pagina.get("Contents", []))
            if len(salida) >= MAXIMO_CLAVES:
                break
        return salida[:MAXIMO_CLAVES]
    raiz = Path(rutas.base())
    carpeta = raiz / prefijo
    if not carpeta.exists():
        return []
    return sorted(p.relative_to(raiz).as_posix() for p in carpeta.rglob("*") if p.is_file())


# Prefijos cuya ultima escritura marca el paso por cada capa. Gold se mira en `modelo_factura`, la
# ultima tabla que escribe `--modo evento`: si esta al dia, las demas tambien.
AVANCE = {"landing": "landing/interno/", "bronze": "bronze/interno/", "silver": "silver/",
          "gold": "gold/modelo_factura/"}


def ultima_escritura(prefijo: str, cliente=None) -> str | None:
    """Hora (ISO, UTC) del objeto mas reciente bajo un prefijo, o None si no hay ninguno.

    Los marcadores de carpeta (claves que terminan en `/`) no son una escritura de datos.
    """
    if not rutas.es_s3():
        carpeta = Path(rutas.base()) / prefijo
        horas = [datetime.fromtimestamp(p.stat().st_mtime, timezone.utc)
                 for p in carpeta.rglob("*") if p.is_file()] if carpeta.exists() else []
        return max(horas).isoformat(timespec="seconds") if horas else None
    import boto3  # noqa: PLC0415

    s3 = cliente or boto3.client("s3")
    horas = [o["LastModified"]
             for pagina in s3.get_paginator("list_objects_v2").paginate(Bucket=_bucket(), Prefix=prefijo)
             for o in pagina.get("Contents", []) if not o["Key"].endswith("/")]
    return max(horas).isoformat(timespec="seconds") if horas else None


def avance(donde: str | None, cliente=None) -> dict[str, str | None]:
    """Ultima escritura de cada capa del entorno."""
    return {capa: ultima_escritura(entorno.prefijo(donde) + p, cliente) for capa, p in AVANCE.items()}


def cargas_por_fecha(cliente=None, donde: str | None = None) -> dict[str, int]:
    """`{fecha_carga: archivos}` leyendo solo los nombres de los manifiestos."""
    cuenta: Counter[str] = Counter()
    for k in claves(entorno.prefijo(donde) + PREFIJO_MANIFIESTOS, cliente):
        partes = [p for p in k.split("/") if p.startswith("fecha_carga=")]
        if partes and k.endswith(".json"):
            cuenta[partes[0].split("=", 1)[1]] += 1
    return dict(sorted(cuenta.items()))


def calidad_por_tabla(cliente=None, donde: str | None = None) -> dict[str, dict]:
    """Ultimo control de calidad de cada tabla de Silver, con su fecha."""
    salida: dict[str, dict] = {}
    for k in sorted(claves(entorno.prefijo(donde) + PREFIJO_CONTROL, cliente)):
        if not k.endswith(".json"):
            continue
        tabla = Path(k).stem
        try:
            if rutas.es_s3():
                import boto3  # noqa: PLC0415

                s3 = cliente or boto3.client("s3")
                crudo = s3.get_object(Bucket=_bucket(), Key=k)["Body"].read()
            else:
                crudo = (Path(rutas.base()) / k).read_bytes()
            salida[tabla] = json.loads(crudo.decode("utf-8"))
        except Exception as e:                  # noqa: BLE001, PERF203
            # Un control ilegible no tumba el portal: se informa y se sigue.
            print(f"[portal] control de calidad ilegible en {k}: {type(e).__name__}")
            salida[tabla] = {"error": "no se pudo leer el control de calidad"}
    return salida


def _leer_json(clave: str, cliente=None) -> dict | None:
    """Un JSON del lago, o None si no esta. No lanza: el portal no se cae por esto."""
    try:
        if rutas.es_s3():
            import boto3  # noqa: PLC0415

            s3 = cliente or boto3.client("s3")
            crudo = s3.get_object(Bucket=_bucket(), Key=clave)["Body"].read()
        else:
            crudo = (Path(rutas.base()) / clave).read_bytes()
        return json.loads(crudo.decode("utf-8"))
    except Exception as e:                      # noqa: BLE001
        print(f"[portal] no se pudo leer {clave}: {type(e).__name__}")
        return None


def _numero(valor):
    """Descarta NaN e infinitos: en JSON no son validos y el panel los pintaria mal."""
    if isinstance(valor, bool) or not isinstance(valor, (int, float)):
        return None
    return valor if float(valor) == float(valor) and abs(float(valor)) != float("inf") else None


def corridas_con_artefactos(cliente=None) -> list[str]:
    """Carpetas `corrida=...` que de verdad tienen JSON, en orden.

    S3 no tiene carpetas: al crear una por consola queda una clave vacia terminada
    en `_$folder$`. Esa clave empieza por `corrida=` igual que la carpeta real y,
    al ordenar, **gana**, porque `_` va despues del fin de la cadena. El portal
    armaba la ruta con el marcador y no encontraba nada, asi que mostraba «sin
    dato» teniendo la corrida completa al lado. Se exige el separador `/` y al
    menos un JSON dentro.
    """
    reales = set()
    for k in claves(PREFIJO_MODELOS, cliente):
        resto = k[len(PREFIJO_MODELOS):]
        if not resto.startswith("corrida=") or "/" not in resto:
            continue                      # marcador de carpeta o archivo suelto
        seg = resto.split("/", 1)[0]
        if "$folder$" not in seg:
            reales.add(seg)
    return sorted(reales)


def _metricas_de(crudo: dict | None) -> dict:
    """`metricas.json` llega envuelto o plano; las dos formas se leen igual.

    `registro.guardar` escribe la ficha entera, con las metricas bajo la clave
    `metricas`. Cuando el modelo se promueve, el job sobrescribe el archivo con
    las metricas solas. Si el lector esperara una sola forma, la tarjeta quedaria
    vacia justo cuando hay un modelo en produccion.
    """
    if not isinstance(crudo, dict):
        return {}
    envuelto = crudo.get("metricas")
    return envuelto if isinstance(envuelto, dict) else crudo


def _es_la_promovida(vigente: dict | None, corrida: str, ficha: dict) -> bool:
    """Que exista `vigente.json` no dice que sea **esta** corrida la promovida.

    Se compara primero por la fecha de la corrida y, si la ficha no la trae, por
    la version del modelo. Sin ninguna de las dos no se afirma: se responde que
    no, porque anunciar en produccion un modelo que quedo descartado es peor que
    quedarse corto.
    """
    if not isinstance(vigente, dict):
        return False
    marca = vigente.get("corrida") or vigente.get("fecha")
    if marca:
        return str(marca) == corrida.replace("corrida=", "")
    version, suya = vigente.get("version"), ficha.get("version")
    if version and suya:
        return version == suya
    return True        # no hay con que desmentirlo: hay modelo vigente y es la corrida mostrada


def modelo_s12(cliente=None) -> dict:
    """Lo que dejo el ultimo `--modo entrenar`, leido de su propia corrida.

    Devuelve siempre las mismas claves. `promovido` dice si ese modelo quedo
    vigente: **que se entrene no significa que se use**. Cuando el RF no supera a
    la regla S2+S6, `gold/_modelos/s12/vigente.json` no se escribe y el detector
    sigue con la regla; el portal tiene que decir eso, no el numero del modelo
    descartado como si estuviera en produccion.
    """
    corridas = corridas_con_artefactos(cliente)
    if not corridas:
        return {"estado": "sin_entrenamiento",
                "motivo": "no hay ninguna corrida con artefactos en gold/_modelos/s12/"}

    ultima = corridas[-1]
    base = f"{PREFIJO_MODELOS}{ultima}/"
    ficha = _leer_json(base + "metricas.json", cliente) or {}
    metricas = _metricas_de(ficha)
    # Sin evaluacion.json la corrida existe pero no se evaluo: el estado lo dice con su
    # nombre y las cifras salen nulas, que no es lo mismo que no haber entrenado nunca.
    evaluacion = _leer_json(base + "evaluacion.json", cliente) or {}
    acumulada = evaluacion.get("matriz_acumulada") or {}
    vigente = _leer_json(PREFIJO_MODELOS + VIGENTE, cliente)
    promovido = _es_la_promovida(vigente, ultima, ficha)

    return {
        "estado": evaluacion.get("estado", "sin_evaluacion"),
        "corrida": ultima.replace("corrida=", ""),
        "promovido": promovido,
        "usa_regla": evaluacion.get("usa_regla"),
        "motivo_usa_regla": evaluacion.get("motivo_usa_regla"),
        "ventana": evaluacion.get("ventana_hacia_adelante"),
        "meses_evaluados": acumulada.get("meses_evaluados"),
        # De la evaluacion hacia adelante, que es la que vale: la del
        # entrenamiento mide sobre lo que el modelo ya vio.
        "precision": _numero(acumulada.get("precision")),
        "recall": _numero(acumulada.get("recall")),
        "tp": acumulada.get("tp"), "fp": acumulada.get("fp"),
        "fn": acumulada.get("fn"), "tn": acumulada.get("tn"),
        "pr_auc": _numero(evaluacion.get("pr_auc_mllib_ponderada")),
        "supera_a_la_regla": (evaluacion.get("comparacion_s2_s6") or {})
                             .get("modelo_supera_a_la_regla"),
        "n_entrenamiento": metricas.get("n_entrenamiento"),
        "n_validacion": metricas.get("n_validacion"),
    }


def accion(cuerpo: dict, claims: dict) -> dict:  # noqa: ARG001
    donde = entorno.validar(cuerpo.get("entorno"))
    if donde == entorno.DEMO:
        cargas = cargas_por_fecha(donde=donde)
        return {"entorno": donde, "cargas_por_fecha": cargas,
                "archivos_en_manifiesto": sum(cargas.values()),
                "calidad_silver": calidad_por_tabla(donde=donde), "avance": avance(donde)}
    cargas = cargas_por_fecha()
    return {"cargas_por_fecha": cargas,
            "archivos_en_manifiesto": sum(cargas.values()),
            "calidad_silver": calidad_por_tabla(),
            "modelo_s12": modelo_s12()}


def lambda_handler(event: dict, context=None) -> dict:  # noqa: ARG001
    return manejar(event, accion)
