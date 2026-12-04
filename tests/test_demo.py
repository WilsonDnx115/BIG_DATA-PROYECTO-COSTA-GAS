"""Demostracion con datos sinteticos (ADR 0034): funciona y no toca el lago de la empresa."""
from __future__ import annotations

import re
from pathlib import Path
from types import SimpleNamespace

import pandas as pd
import pyarrow.parquet as pq
import pytest

from sql.athena import crear_tablas
from src.common import config, entorno, rutas
from src.glue import fact_serie, gold_job, iceberg
from src.ingest import lambda_ingesta as li
from src.portal import estado, firmar, kpis
from src.silver import contratos, procesar
from src.sim import demo

FECHA = "2026-12-02"
LAGO = "s3://costagas-trujillo-lake-prueba"
RAIZ = Path(__file__).resolve().parents[1]


@pytest.fixture(scope="module")
def entregas(tmp_path_factory):
    return demo.generar(tmp_path_factory.mktemp("demo"))


# --- entorno -----------------------------------------------------------------------------
def test_el_lago_decide_el_entorno():
    assert entorno.de_lago(LAGO) == entorno.REAL
    assert entorno.de_lago(entorno.lago(LAGO, "demo")) == entorno.DEMO
    assert entorno.lago(LAGO + "/", "demo") == f"{LAGO}/scaletest"
    assert entorno.lago_de_la_empresa(f"{LAGO}/scaletest") == LAGO
    assert entorno.lago_de_la_empresa(LAGO) == LAGO


def test_un_entorno_desconocido_no_cae_en_el_real():
    for usar in (entorno.validar, entorno.prefijo, kpis.base_de):
        with pytest.raises(ValueError, match="entorno desconocido"):
            usar("pruebas")


def test_las_bases_de_los_dos_entornos_no_se_cruzan():
    real = {entorno.BASES_SILVER["real"], entorno.BASES_GOLD["real"]}
    prueba = {entorno.BASES_SILVER["demo"], entorno.BASES_GOLD["demo"]}
    assert len(real | prueba) == 4


# --- ingesta -----------------------------------------------------------------------------
def _poner(clave: str, origen: Path) -> None:
    destino = Path(rutas.base()) / clave
    destino.parent.mkdir(parents=True, exist_ok=True)
    destino.write_bytes(origen.read_bytes())


def test_la_ingesta_lleva_la_demo_a_su_propio_bronze(lago, entregas):
    libro = entregas[demo.HISTORIA][0]
    clave = f"scaletest/landing/interno/{libro.name}"
    _poner(clave, libro)

    r = li.procesar(clave, FECHA)

    assert r["estado"] == "cargado"
    assert "/scaletest/bronze/interno/" in r["destino"].replace("\\", "/")
    base = Path(rutas.base())
    assert list((base / "scaletest" / "_manifests").rglob("*.json"))
    assert not (base / "bronze").exists() and not (base / "_manifests").exists()


def test_el_lago_real_rechaza_un_libro_sintetico(lago, entregas):
    for libro in [libro for libros in entregas.values() for libro in libros]:
        clave = f"landing/interno/{libro.name}"
        _poner(clave, libro)
        assert li.procesar(clave, FECHA)["estado"] == "sintetico_rechazado"
    assert not (Path(rutas.base()) / "bronze").exists()


def test_un_libro_sin_marca_no_es_sintetico(tmp_path):
    otro = tmp_path / "otro.xlsx"
    pd.DataFrame({"a": [1]}).to_excel(otro, index=False)
    assert not entorno.es_sintetico(otro)
    (tmp_path / "viejo.xls").write_bytes(b"no es un zip")
    assert not entorno.es_sintetico(tmp_path / "viejo.xls")


# --- Silver ------------------------------------------------------------------------------
def test_la_limpieza_escribe_en_el_lago_de_donde_vino_el_archivo(monkeypatch):
    monkeypatch.setattr(rutas, "base", lambda: LAGO)
    assert procesar.lago_de("scaletest/bronze/interno/x.xlsx") == f"{LAGO}/scaletest"
    assert procesar.lago_de("bronze/interno/x.xlsx") == LAGO


@pytest.fixture(scope="module")
def silver(entregas, tmp_path_factory):
    """Silver de cada fase: la historia sola y con cada entrega subida encima de las anteriores."""
    salida, subidos = {}, []
    for fase in demo.HASTA:
        lake = tmp_path_factory.mktemp(fase).as_posix()
        subidos += entregas[fase]
        for libro in subidos:
            estados = {c["estado"] for c in procesar.procesar_archivo(str(libro), lake_uri=lake)}
            # `sin_filas`: hojas de otros proveedores que la entrega sintetica no trae.
            assert "ok" in estados and estados <= {"ok", "sin_filas"}, (libro.name, estados)
        salida[fase] = {
            t: pd.concat([pq.read_table(p).to_pandas() for p in ps], ignore_index=True)
            for t, c in contratos.cargar().items()
            if (ps := sorted(Path(lake).glob(f"silver/{c.dominio}/{t}/*.parquet")))}
    return salida


def test_los_libros_cumplen_los_contratos_de_las_fuentes_reales(silver):
    esperadas = {"compras_glp", "pedidos_proveedor", "ventas_detalle", "ventas_unidad_mes", "unidades"}
    for fase in silver.values():
        assert esperadas <= set(fase)
        assert all(len(df) for df in fase.values())


@pytest.mark.parametrize("anterior, siguiente", [(demo.HISTORIA, demo.NUEVA), (demo.NUEVA, demo.SEGUNDA)])
def test_cada_entrega_contiene_la_anterior(silver, anterior, siguiente):
    """Las entregas son acumulativas: subir la nueva reemplaza el Parquet sin perder meses."""
    columnas = ["documento", "cantidad", "precio_unitario"]
    antes = silver[anterior]["ventas_detalle"][columnas]
    despues = silver[siguiente]["ventas_detalle"][columnas]
    assert len(despues) > len(antes)
    assert set(antes.itertuples(index=False, name=None)) <= set(despues.itertuples(index=False, name=None))


def test_los_libros_solo_traen_identificadores_de_demostracion():
    for f in demo.ventas(10):
        assert f["proyecto"].startswith("DMO-")
        assert "DEMO" in f["cliente_nombre"] and "DEMO" in f["vendedor"]
    assert all(u["placa"].startswith(("DMO-", "DMT-")) for u in demo.unidades())


def test_el_detector_marca_solo_las_unidades_con_perdida(silver):
    # Calibracion de `semana` publicada en gold/_modelos/detector/umbral.json.
    umbral = {"h": 2.5, "k": 0.5, "lambda": 0.2, "L": 3.0, "periodos_base": 4,
              "sigma": {"reparto": 0.0951, "transporte": 0.124}}
    en_rojo = {}
    for fase in demo.HASTA:
        semanas = fact_serie.unidades_semana_pandas(silver[fase]["ventas_detalle"])
        serie = fact_serie.serie_pandas(semanas, umbral)
        ultimo = serie.sort_values("periodo").groupby("entidad_id").tail(1)
        en_rojo[fase] = sorted(ultimo.loc[ultimo["estado"] == "rojo", "entidad_id"])
    assert en_rojo == {demo.HISTORIA: [], demo.NUEVA: ["DMO107"],
                       demo.SEGUNDA: ["DMO104", "DMO107"]}


def test_las_reglas_dan_las_alertas_sembradas(silver, spark):
    from pyspark.sql.pandas.types import from_arrow_schema

    from src.glue import interfaces

    def a_spark(tabla: str, df: pd.DataFrame):
        esquema = contratos.cargar()[tabla].esquema()
        return spark.createDataFrame(df[[c.name for c in esquema]], schema=from_arrow_schema(esquema))

    oficial = spark.createDataFrame(pd.DataFrame(
        [{"fecha": d, "tc_oficial": demo.tipo_cambio(d)}
         for d in pd.date_range("2022-01-03", "2022-08-29", freq="B").date]))
    for fase, esperado in demo.ESPERADAS.items():
        s = silver[fase]
        alertas, _ = gold_job.alertas_de_regla({
            "compras": interfaces.compras(a_spark("compras_glp", s["compras_glp"])),
            "tesoreria": a_spark("pedidos_proveedor", s["pedidos_proveedor"]), "tc": oficial,
            "ventas_detalle": a_spark("ventas_detalle", s["ventas_detalle"])})
        contadas = {r["senal"]: r["count"] for r in alertas.groupBy("senal").count().take(20)}
        assert contadas == esperado, fase


# --- Gold y Athena -----------------------------------------------------------------------
def _args(lago: str, modo: str = "evento"):
    return SimpleNamespace(lake_uri=lago, modo=modo)


def test_el_job_usa_las_bases_de_su_lago_y_las_restaura(monkeypatch):
    vistas = []
    monkeypatch.setitem(gold_job.DESPACHO, "evento", lambda *_: vistas.append(
        (gold_job._base_silver, iceberg.base_activa())) or {})
    gold_job.ejecutar(None, _args(f"{LAGO}/scaletest"))
    gold_job.ejecutar(None, _args(LAGO))
    assert vistas == [("costagas_demo_silver", "costagas_demo_gold"),
                      ("costagas_silver", "costagas_gold")]
    assert iceberg.base_activa() == "costagas_gold"


def test_el_job_restaura_las_bases_aunque_falle(monkeypatch):
    def falla(*_):
        raise RuntimeError("corte")

    monkeypatch.setitem(gold_job.DESPACHO, "evento", falla)
    with pytest.raises(RuntimeError):
        gold_job.ejecutar(None, _args(f"{LAGO}/scaletest"))
    assert (gold_job._base_silver, iceberg.base_activa()) == ("costagas_silver", "costagas_gold")


@pytest.mark.parametrize("modo", ["entrenar", "operacion", "escala"])
def test_la_demo_no_entrena_ni_mide(modo):
    with pytest.raises(ValueError, match="solo corre --modo evento"):
        gold_job.ejecutar(None, _args(f"{LAGO}/scaletest", modo))


def test_los_mismos_ddl_crean_la_demo_sin_nombrar_lo_real(monkeypatch):
    monkeypatch.setattr(config, "LAKE_URI", LAGO)
    archivos = crear_tablas.archivos_a_ejecutar(crear_tablas.DIR, None)
    assert archivos
    for f in archivos:
        sql = crear_tablas.preparar(f, "demo")
        assert not re.search(r"\bcostagas_(silver|gold)\b", sql), f.name
        for ruta in re.findall(re.escape(LAGO) + r"[^'\"]*", sql):
            assert ruta.startswith(f"{LAGO}/scaletest"), (f.name, ruta)
        assert "costagas_demo" not in crear_tablas.preparar(f), f.name


# --- portal ------------------------------------------------------------------------------
def test_el_portal_firma_en_el_prefijo_del_entorno():
    nombre = "COMPRAS MENSUALES.xlsx"
    assert firmar.clave(nombre) == f"landing/interno/{nombre}"
    assert firmar.clave(nombre, "demo") == f"scaletest/landing/interno/{nombre}"
    with pytest.raises(ValueError):
        firmar.clave(nombre, "../otro")


def test_los_kpi_de_la_demo_salen_de_su_base():
    assert "costagas_demo_gold." in kpis.consulta("alertas", donde="demo")
    assert "costagas_demo" not in kpis.consulta("alertas")


def test_el_estado_de_la_demo_informa_el_avance_por_capa(lago):
    base = Path(rutas.base())
    for clave in ("scaletest/landing/interno/a.xlsx", "scaletest/silver/compras/a.parquet",
                  "gold/modelo_factura/real.parquet"):
        (base / clave).parent.mkdir(parents=True, exist_ok=True)
        (base / clave).write_bytes(b"x")
    r = estado.accion({"entorno": "demo"}, {})
    assert r["entorno"] == "demo"
    assert r["avance"]["landing"] and r["avance"]["silver"]
    assert r["avance"]["gold"] is None, "el Gold de la empresa no cuenta como avance de la demostracion"


def test_el_selector_no_se_restaura_al_recargar():
    """El navegador guarda los radios: sin esto la pagina vuelve en «empresa» con «Demostracion» marcado."""
    html = (RAIZ / "portal" / "index.html").read_text(encoding="utf-8")
    radios = re.findall(r'<input type="radio" name="entorno"[^>]*>', html)
    assert len(radios) == 2 and all('autocomplete="off"' in r for r in radios)


# --- reinicio e infraestructura ----------------------------------------------------------
class _Pagina:
    def __init__(self, f):
        self.paginate = f


def test_reiniciar_solo_toca_la_demostracion(monkeypatch):
    monkeypatch.setattr(config, "LAKE_URI", LAGO)
    tablas, claves = [], []
    glue = SimpleNamespace(
        get_paginator=lambda _: _Pagina(lambda DatabaseName: [{"TableList": [{"Name": "t"}]}]),
        delete_table=lambda DatabaseName, Name: tablas.append(DatabaseName))
    s3 = SimpleNamespace(
        get_paginator=lambda _: _Pagina(lambda Bucket, Prefix: [{"Contents": [{"Key": Prefix + "x"}]}]),
        delete_objects=lambda Bucket, Delete: claves.extend(o["Key"] for o in Delete["Objects"]))
    demo.reiniciar(s3, glue)
    assert sorted(tablas) == ["costagas_demo_gold", "costagas_demo_silver"]
    assert len(claves) == len(demo.PARTES) and all(c.startswith("scaletest/") for c in claves)


def test_el_stack_conecta_la_cadena_de_la_demo():
    stack = (RAIZ / "infra" / "cloudformation" / "stack.yaml").read_text(encoding="utf-8")
    for pieza in ("scaletest/landing/", "scaletest/bronze/interno/", "costagas_demo_silver",
                  "costagas_demo_gold", "costagas-flujo-demo", "costagas-silver-demo-actualizado"):
        assert pieza in stack, pieza
