"""Demostracion en vivo del pipeline con datos sinteticos (ADR 0034).

Ninguna fila sale de la empresa: las placas son `DMO-1xx`, los clientes y conductores «DEMO» y
las cantidades las produce un generador con semilla. Lo que se conserva es el **formato**: cada
hoja se arma desde su contrato en `contracts/`, con el nombre de archivo, la hoja, la fila de
encabezado y las columnas que el pipeline exige. Por eso la demostracion recorre el mismo codigo
que una entrega real.

Tres entregas, acumulativas como las de la empresa:

* `1_historia`: ventas y compras de ene-jun 2020 y compras y pagos de feb-jun 2022, sin anomalias.
  Es el punto de partida que deja `preparar`.
* `2_entrega_nueva`: los mismos archivos con dos meses mas (jul-ago 2020) y uno mas (jul 2022), donde
  se sembraron anomalias **contadas** (`ESPERADAS`). Es lo que se sube en vivo desde el portal.
* `3_segunda_entrega`: otros dos meses (set-oct 2020) y otro mas (ago 2022), con mas facturas y otra unidad
  con perdida. Se sube encima de la anterior, sin volver a `preparar`.

Como se sabe cuantas alertas debe dar cada senal, la demostracion tambien comprueba el sistema.
Sus cifras demuestran la funcion: no son resultados del negocio y no van a `docs/evidencias/`.

Uso:
    python -m src.sim.demo generar --destino C:/ruta/demo      # solo escribe los libros
    python -m src.sim.demo preparar                            # deja la demostracion lista en AWS
    python -m src.sim.demo reiniciar                           # la vacia

`preparar` y `reiniciar` solo tocan `scaletest/` y las bases `costagas_demo_*`.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import tempfile
from pathlib import Path

import numpy as np

from src.common import config, entorno

SEMILLA = 2026
UNIDADES = [f"DMO-{101 + i}" for i in range(10)]
# Unidad -> desde cuando declara de menos y que fraccion.
PERDIDAS = {UNIDADES[6]: (dt.date(2020, 7, 6), 0.20), UNIDADES[3]: (dt.date(2020, 9, 7), 0.25)}
KG_SEMANA = 2_400.0
RUIDO = 0.035
PRESENTACIONES = {"GLP ENVASE DE 10 KLG": (10.0, 30.0), "GLP ENVASE DE 45 KLG": (45.0, 130.0)}
PROVEEDORES = ("PETROPERU", "SOLGAS", "PLUSPETROL")
MESES = ("ENERO", "FEBRERO", "MARZO", "ABRIL", "MAYO", "JUNIO", "JULIO", "AGOSTO", "SETIEMBRE",
         "OCTUBRE", "NOVIEMBRE", "DICIEMBRE")
MESES_BCRP = ("Ene", "Feb", "Mar", "Abr", "May", "Jun", "Jul", "Ago", "Set", "Oct", "Nov", "Dic")

HISTORIA = "1_historia"
NUEVA = "2_entrega_nueva"
SEGUNDA = "3_segunda_entrega"
# Ultimo mes de 2020 y de 2022 que trae cada entrega.
HASTA = {HISTORIA: (6, 6), NUEVA: (8, 7), SEGUNDA: (10, 8)}

# Anomalias sembradas: lineas de venta de 2020 bajo su mediana (S10) y posicion de las facturas de 2022.
PRECIO_BAJO = {7: 4, 10: 6}
FACTURAS_MES = {8: 60}               # los demas meses traen 36
SIEMBRA = {
    7: {"kg_de_menos": (4, 13, 22), "sin_llegada": (7, 19), "sin_tesoreria": (28,), "sin_scop": (9, 25),
        "scop_repetido": (31,), "sobreprecio": (11, 23), "tc_uno": (15, 27)},
    8: {"kg_de_menos": (3, 16, 29, 41, 50), "sin_llegada": (6, 20, 45), "sin_tesoreria": (33, 54),
        "sin_scop": (8, 24, 38), "scop_repetido": (52,), "sobreprecio": (12, 27, 48), "tc_uno": (10, 35),
        "tc_desviado": (44,)},
}

# Alertas que deben verse despues de cada entrega, por senal (acumuladas). Las comprueba
# tests/test_demo.py contra las reglas de `senales_spark` y sirven de guion en la demostracion.
ESPERADAS = {HISTORIA: {},
             NUEVA: {"S2": 4, "S3": 2, "S6": 2, "S10": 4, "S12": 6},
             SEGUNDA: {"S2": 9, "S3": 5, "S6": 5, "S10": 10, "S12": 16}}


# --- datos ------------------------------------------------------------------------------
def tipo_cambio(fecha: dt.date) -> float:
    """Tipo de cambio sintetico, cerca de 3.80 y con una oscilacion suave."""
    return round(3.80 + 0.04 * float(np.sin(fecha.toordinal() / 25.0)), 3)


def _habil(fecha: dt.date) -> dt.date:
    """El ultimo dia habil hasta `fecha`: el calendario del tipo de cambio no publica domingos."""
    while fecha.weekday() >= 5:
        fecha -= dt.timedelta(days=1)
    return fecha


def _factor(placa: str, fecha: dt.date) -> float:
    """Fraccion de lo vendido que la unidad declara en esa fecha."""
    inicio, perdida = PERDIDAS.get(placa, (dt.date.max, 0.0))
    return 1.0 - perdida if fecha >= inicio else 1.0


def ventas(hasta_mes: int) -> list[dict]:
    """Lineas de venta de reparto de 2020, de enero a `hasta_mes`."""
    rng = np.random.default_rng(SEMILLA)
    filas, doc = [], 0
    lunes = dt.date(2020, 1, 6)
    # Solo semanas completas: una semana cortada se veria como una caida de todas las unidades.
    while (lunes + dt.timedelta(days=4)).month <= max(hasta_mes, 8):
        comun = 1.0 + 0.05 * float(np.sin(lunes.toordinal() / 40.0))
        for n, placa in enumerate(UNIDADES):
            kg = KG_SEMANA * (0.85 + 0.03 * n) * comun * float(rng.normal(1.0, RUIDO))
            kg *= _factor(placa, lunes)
            for dia in range(5):
                for articulo, (peso, precio) in PRESENTACIONES.items():
                    cuota = 0.7 if peso == 10.0 else 0.3
                    cantidad = max(1, round(kg / 5 * cuota / peso))
                    doc += 1
                    filas.append({
                        "linea": 1, "proyecto": placa, "articulo_codigo": f"BL{int(peso)}",
                        "articulo": articulo, "unidad_medida": "UNIDAD", "cantidad": cantidad,
                        "precio_unitario": round(precio * float(rng.normal(1.0, 0.01)), 2),
                        "fecha": lunes + dt.timedelta(days=dia),
                        "cliente_codigo": f"CDEMO{int(rng.integers(1, 60)):03d}",
                        "indicador": "01", "documento": f"B900-{doc:06d}",
                        "vendedor": f"VENDEDOR DEMO {n + 1:02d}", "kg": cantidad * peso})
        lunes += dt.timedelta(days=7)
    filas = [f for f in filas if f["fecha"].month <= hasta_mes]
    for mes, cuantas in PRECIO_BAJO.items():         # S10: lineas 22 % bajo su mediana
        del_mes = [f for f in filas if f["fecha"].month == mes and f["articulo_codigo"] == "BL10"]
        for f in del_mes[5::37][:cuantas]:
            f["precio_unitario"] = round(30.0 * 0.78, 2)
    for f in filas:
        f["cliente_nombre"] = f"CLIENTE DEMO {f['cliente_codigo'][-3:]}"
        f["importe"] = round(f["cantidad"] * f["precio_unitario"], 2)
    return filas


def ventas_flota(lineas: list[dict]) -> list[dict]:
    """Las mismas ventas, agregadas por mes, unidad y articulo: la hoja de VENTAS FLOTA 2020."""
    grupos: dict[tuple, dict] = {}
    for f in lineas:
        g = grupos.setdefault((f["fecha"].month, f["proyecto"], f["articulo"]),
                              {"cantidad": 0, "importe": 0.0, "kg": 0.0, "vendedor": f["vendedor"]})
        g["cantidad"] += f["cantidad"]
        g["importe"] += f["importe"]
        g["kg"] += f["kg"]
    return [{"mes_texto": MESES[mes - 1], "proyecto": placa, "articulo": articulo, "tipo": "REPARTO",
             "unidad_negocio": "ENVASADO", "unidad_medida": "UNIDAD", "cantidad": g["cantidad"],
             "precio_promedio": round(g["importe"] / g["cantidad"], 2), "vendedor": g["vendedor"],
             "kg": g["kg"], "balones_galones": g["cantidad"]}
            for (mes, placa, articulo), g in sorted(grupos.items())]


def compras_2020(hasta_mes: int) -> dict[str, list[dict]]:
    """Compras de 2020 por hoja (mes): lo que se habria vendido sin perdida, mas 0.6 % de merma."""
    vendido = {m: 0.0 for m in range(1, hasta_mes + 1)}
    for f in ventas(hasta_mes):
        vendido[f["fecha"].month] += f["kg"] / _factor(f["proyecto"], f["fecha"])
    hojas, numero = {}, 5000
    for mes, kg in vendido.items():
        filas = []
        for i in range(12):
            numero += 1
            compra = round(kg * 1.006 / 12, 1)
            filas.append({"nro_scop": f"8020{mes:02d}{numero:05d}", "proveedor": PROVEEDORES[i % 3],
                          "numero": f"F020-{numero}", "fecha_factura": dt.date(2020, mes, 2 + 2 * i),
                          "tipo": "GLP-E", "kg": compra, "placa": "DMT-201",
                          "conductor": "CONDUCTOR DEMO 01", "precio_unitario": 2.1,
                          "estado": "PAGADO", "total": round(compra * 2.1, 2)})
        hojas[MESES[mes - 1]] = filas
    return hojas


def compras_y_pagos_2022(hasta_mes: int) -> tuple[dict[str, list[dict]], dict[str, list[dict]]]:
    """Logistica (por mes) y tesoreria (por proveedor) de feb-2022 a `hasta_mes`.

    Las dos hojas cuentan la misma factura. En los meses de `SIEMBRA` van las anomalias, cada una
    en una factura distinta para que el conteo por senal sea exacto.
    """
    rng = np.random.default_rng(SEMILLA + 1)
    logistica: dict[str, list[dict]] = {}
    tesoreria: dict[str, list[dict]] = {p: [] for p in PROVEEDORES}
    numero = 1000
    for mes in range(2, hasta_mes + 1):
        filas = []
        siembra = {i: tipo for tipo, posiciones in SIEMBRA.get(mes, {}).items() for i in posiciones}
        for i in range(FACTURAS_MES.get(mes, 36)):
            numero += 1
            proveedor = PROVEEDORES[i % 3]
            fecha = _habil(dt.date(2022, mes, 1 + i % 28))
            if fecha.month != mes:
                fecha = dt.date(2022, mes, 3)
            kg = round(float(rng.uniform(18_000, 26_000)), 0)
            precio = 0.62 * float(rng.normal(1.0, 0.008))
            tc = tipo_cambio(fecha)
            f = {"proveedor": proveedor, "codigo_osinergmin": "DEMO", "nro_scop": f"7022{mes:02d}{numero:05d}",
                 "fecha_factura": fecha, "serie": "F900", "numero": str(numero), "kg_glp_e": kg,
                 "kg_glp_g": None, "placa": "DMT-20%d" % (1 + i % 3), "guia": f"G900-{numero}",
                 "monto_usd": round(kg * precio, 2), "tipo_cambio": tc,
                 "monto_pagado": round(kg * precio * tc, 2)}
            pago = {"fecha": fecha, "cantidad": kg, "producto": "GLP", "total": f["monto_usd"],
                    "factura": f"F900-{numero}", "fecha_vence": fecha + dt.timedelta(days=15),
                    "fecha_pago": fecha + dt.timedelta(days=14), "deuda": 0, "pagos": f["monto_usd"],
                    "moneda": "USD", "percepcion": None, "banco": "BANCO DEMO", "modalidad": "TRANSFERENCIA",
                    "grupo": "DEMO", "sede": "DEMO", "nro_scop": f["nro_scop"], "tipo_cambio": tc}
            en_logistica = en_tesoreria = True
            anomalia = siembra.get(i)
            if anomalia == "kg_de_menos":                    # S12: llegaron menos kg de los pagados
                f["kg_glp_e"] = kg - (900 + 150 * (i % 3))
                f["monto_usd"] = round(f["kg_glp_e"] * precio, 2)
            elif anomalia == "sin_llegada":                  # S12: pagada y sin registro de llegada
                en_logistica = False
            elif anomalia == "sin_tesoreria":                # S12: llego y tesoreria no la tiene
                en_tesoreria = False
            elif anomalia == "sin_scop":                     # S2: sin codigo SCOP
                f["nro_scop"] = None
            elif anomalia == "scop_repetido":                # S2: SCOP repetido, dos facturas
                f["nro_scop"] = filas[-1]["nro_scop"]
            elif anomalia == "sobreprecio":                  # S3: 14 % sobre lo habitual
                f["monto_usd"] = round(f["monto_usd"] * 1.14, 2)
                pago["total"] = pago["pagos"] = f["monto_usd"]
            elif anomalia == "tc_uno":                       # S6: tipo de cambio de relleno
                f["tipo_cambio"] = 1.0
            elif anomalia == "tc_desviado":                  # S6: 6 % sobre el oficial del dia
                f["tipo_cambio"] = round(tc * 1.06, 3)
            if en_logistica:
                filas.append(f)
            if en_tesoreria:
                tesoreria[proveedor].append(pago)
        logistica[f"{MESES[mes - 1]} 2022"] = filas
    return logistica, tesoreria


def unidades() -> list[dict]:
    reparto = [{"placa": p, "clase": "CAMION", "marca": "DEMO", "modelo": "REPARTO",
                "anio_fabricacion": 2016} for p in UNIDADES]
    return reparto + [{"placa": f"DMT-20{i}", "clase": "CISTERNA", "marca": "DEMO", "modelo": "TRACTO",
                       "anio_fabricacion": 2015} for i in (1, 2, 3)]


def serie_bcrp() -> dict:
    """Tipo de cambio diario en el formato del BCRP, sintetico, de ene a ago-2022 (dias habiles)."""
    dias = [dt.date(2022, 1, 3) + dt.timedelta(days=i) for i in range(240)]
    return {"config": {"title": entorno.MARCA_SINTETICO},
            "periods": [{"name": f"{d.day:02d}.{MESES_BCRP[d.month - 1]}.{d.year % 100:02d}",
                         "values": [f"{tipo_cambio(d):.3f}"]} for d in dias if d.weekday() < 5]}


# --- libros -----------------------------------------------------------------------------
def _fuente(tabla: str, id_fuente: str):
    from src.silver import contratos  # noqa: PLC0415

    return next(f for f in contratos.cargar()[tabla].fuentes if f.id == id_fuente)


def _hoja(libro, nombre: str, fuente, filas: list[dict]) -> None:
    """Escribe una hoja con el encabezado y en la fila que declara el contrato de su fuente."""
    ws = libro.create_sheet(nombre)
    if fuente.fila_encabezado > 1:
        ws.cell(row=1, column=1, value="DATOS SINTETICOS DE DEMOSTRACION")
    for c, (titulo, estandar) in enumerate(fuente.columnas.items(), start=1):
        ws.cell(row=fuente.fila_encabezado, column=c, value=titulo)
        for i, f in enumerate(filas, start=1):
            ws.cell(row=fuente.fila_encabezado + i, column=c, value=f.get(estandar))


def _libro(destino: Path, nombre: str, hojas: list[tuple]) -> Path:
    from openpyxl import Workbook  # noqa: PLC0415

    libro = Workbook()
    libro.remove(libro.active)
    # La marca que reconoce `entorno.es_sintetico`: la ingesta del lago real rechaza este libro.
    libro.properties.keywords = entorno.MARCA_SINTETICO
    libro.properties.title = "Datos sinteticos de demostracion"
    libro.properties.creator = "src.sim.demo"
    for hoja, fuente, filas in hojas:
        _hoja(libro, hoja, fuente, filas)
    destino.mkdir(parents=True, exist_ok=True)
    ruta = destino / nombre
    libro.save(ruta)
    return ruta


def generar_entrega(destino: Path, hasta_2020: int, hasta_2022: int, maestros: bool) -> list[Path]:
    lineas = ventas(hasta_2020)
    logistica, tesoreria = compras_y_pagos_2022(hasta_2022)
    mensual = _fuente("compras_glp", "compras_mensuales_2022_2023")
    total = _fuente("compras_glp", "compras_total_2020")
    libros = [
        _libro(destino, "COMPRAS MENSUALES.xlsx", [(h, mensual, f) for h, f in logistica.items()]),
        _libro(destino, "1. PEDIDOS GLP.xlsx",
               [(p, _fuente("pedidos_proveedor", f"pedidos_{p.lower()}"), f) for p, f in tesoreria.items()]),
        _libro(destino, "COMPRAS TOTAL 2020.xlsx",
               [(h, total, f) for h, f in compras_2020(hasta_2020).items()]),
        _libro(destino, "Ventas Por Proyecto.xlsx",
               [("Hoja1", _fuente("ventas_detalle", "ventas_por_proyecto"), lineas)]),
        _libro(destino, "VENTAS FLOTA 2020.xlsx",
               [("VENTAS", _fuente("ventas_unidad_mes", "ventas_flota_2020"), ventas_flota(lineas))]),
    ]
    if maestros:
        libros.append(_libro(destino, "RELACION DE UNIDADES 2020-2021.xlsx",
                             [("COSTAGAS TRUJILLO", _fuente("unidades", "relacion_unidades"), unidades())]))
    return libros


def generar(destino: Path) -> dict[str, list[Path]]:
    """Las tres entregas, cada una en su carpeta."""
    return {entrega: generar_entrega(destino / entrega, *hasta, maestros=entrega == HISTORIA)
            for entrega, hasta in HASTA.items()}


# --- AWS --------------------------------------------------------------------------------
PARTES = ("landing/", "bronze/", "silver/", "gold/", "_manifests/")
UMBRAL = "gold/_modelos/detector/umbral.json"
# Tablas de Silver que la entrega sintetica no trae. Su carpeta se crea vacia: el job las lee como
# tablas sin filas en vez de encontrarse con una ruta que no existe.
SILVER_VACIAS = ("gastos/gastos", "produccion/produccion_diaria", "maestros/clientes",
                 "maestros/distribuidores", "compras/scop")


def _bucket() -> str:
    if not config.LAKE_URI.startswith("s3://"):
        raise SystemExit("LAKE_URI debe apuntar al lago de S3")
    if entorno.de_lago(config.LAKE_URI) != entorno.REAL:
        raise SystemExit("LAKE_URI debe ser el lago, no el de la demostracion: el prefijo lo pone este script")
    return config.LAKE_URI[5:].strip("/")


def reiniciar(s3=None, glue=None) -> dict:
    """Vacia la demostracion: sus objetos y las tablas de sus dos bases. Nada fuera de ellas."""
    import boto3  # noqa: PLC0415

    s3 = s3 or boto3.client("s3", region_name=config.AWS_REGION)
    glue = glue or boto3.client("glue", region_name=config.AWS_REGION)
    tablas = objetos = 0
    for base in (entorno.BASES_SILVER[entorno.DEMO], entorno.BASES_GOLD[entorno.DEMO]):
        for pagina in glue.get_paginator("get_tables").paginate(DatabaseName=base):
            for t in pagina["TableList"]:
                glue.delete_table(DatabaseName=base, Name=t["Name"])
                tablas += 1
    for parte in PARTES:
        prefijo = entorno.PREFIJO_DEMO + parte
        for pagina in s3.get_paginator("list_objects_v2").paginate(Bucket=_bucket(), Prefix=prefijo):
            claves = [{"Key": o["Key"]} for o in pagina.get("Contents", [])]
            if claves:
                s3.delete_objects(Bucket=_bucket(), Delete={"Objects": claves, "Quiet": True})
                objetos += len(claves)
    return {"tablas": tablas, "objetos": objetos}


def preparar() -> None:
    """Deja la demostracion con la historia cargada; el pipeline la procesa solo por eventos."""
    import boto3  # noqa: PLC0415

    from sql.athena import crear_tablas  # noqa: PLC0415

    s3 = boto3.client("s3", region_name=config.AWS_REGION)
    bucket = _bucket()
    print("vaciada:", reiniciar(s3))
    cifrado = {"ServerSideEncryption": "AES256"}
    for carpeta in SILVER_VACIAS:
        s3.put_object(Bucket=bucket, Key=f"{entorno.PREFIJO_DEMO}silver/{carpeta}/", **cifrado)
    crear_tablas.main(["--entorno", entorno.DEMO])
    # La calibracion del detector es un parametro, no un dato: se usa la misma que en el lago real.
    s3.copy_object(Bucket=bucket, Key=entorno.PREFIJO_DEMO + UMBRAL,
                   CopySource={"Bucket": bucket, "Key": UMBRAL}, **cifrado)
    s3.put_object(Bucket=bucket, Key=f"{entorno.PREFIJO_DEMO}landing/externo/bcrp/demo/bcrp.json",
                  Body=json.dumps(serie_bcrp()).encode("utf-8"), **cifrado)
    with tempfile.TemporaryDirectory() as tmp:
        for libro in generar(Path(tmp))[HISTORIA]:
            s3.upload_file(str(libro), bucket, f"{entorno.PREFIJO_DEMO}landing/interno/{libro.name}",
                           ExtraArgs=cifrado)
            print("subido:", libro.name)


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Demostracion del pipeline con datos sinteticos.")
    p.add_argument("accion", choices=("generar", "preparar", "reiniciar"))
    p.add_argument("--destino", type=Path, default=Path("data/demo"))
    args = p.parse_args(argv)
    if args.accion == "generar":
        for carpeta, libros in generar(args.destino).items():
            print(carpeta, "->", ", ".join(x.name for x in libros))
    elif args.accion == "preparar":
        preparar()
    else:
        print(reiniciar())


if __name__ == "__main__":
    main()
