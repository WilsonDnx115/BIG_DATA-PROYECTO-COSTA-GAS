"""Seguimiento semanal del KPI 5 (B13 v2) con Athena simulado. Datos sintéticos de prueba."""
import re

import pytest

from src.common import config
from src.reportes import kpi5


class AthenaFalso:
    """Imita start_query_execution / get_query_execution / get_query_results, con paginación."""

    def __init__(self, filas, estados=("RUNNING", "SUCCEEDED"), motivo=None, por_pagina=1000):
        self.filas = filas
        self.estados = list(estados)
        self.motivo = motivo
        self.por_pagina = por_pagina
        self.pedidos = []

    def start_query_execution(self, **kw):
        self.pedidos.append(kw)
        return {"QueryExecutionId": "qid-prueba"}

    def get_query_execution(self, QueryExecutionId):  # noqa: N803
        estado = self.estados.pop(0) if len(self.estados) > 1 else self.estados[0]
        return {"QueryExecution": {"Status": {"State": estado, "StateChangeReason": self.motivo}}}

    def get_query_results(self, QueryExecutionId, MaxResults, NextToken=None):  # noqa: N803
        columnas = ["anio", "mes", "senal", "n_revisadas", "n_confirmadas", "n_pendientes"]
        datos = [[{"VarCharValue": None if f.get(c) is None else str(f[c])} for c in columnas]
                 for f in self.filas]
        inicio = int(NextToken or 0)
        lote = datos[inicio:inicio + self.por_pagina]
        filas = ([{"Data": [{"VarCharValue": c} for c in columnas]}] if inicio == 0 else []) + \
                [{"Data": d} for d in lote]
        r = {"ResultSet": {"Rows": filas}}
        if inicio + self.por_pagina < len(datos):
            r["NextToken"] = str(inicio + self.por_pagina)
        return r


def fila(anio, mes, senal, rev, conf, pend=0):
    return {"anio": anio, "mes": mes, "senal": senal, "n_revisadas": rev, "n_confirmadas": conf,
            "n_pendientes": pend}


FILAS = [
    fila(2020, 12, "S12", 8, 6, 3),
    fila(2020, 12, "S2", 2, 0, 1),
    fila(2020, 11, "S12", 0, 0, 5),       # solo pendientes: KPI 5 «sin revisiones», no 0 %
    fila(2020, 10, "S12", 4, 1),
    fila(2019, 12, "S12", 100, 100),      # fuera de la ventana de 12 meses
]


def test_la_consulta_filtra_por_anio_y_lee_solo_v_kpi_5():
    sql = kpi5.consulta(2020, 12)
    assert "FROM costagas_gold.v_kpi_5" in sql
    assert "WHERE anio BETWEEN 2020 AND 2020" in sql
    assert f"BETWEEN {2020 * 12 + 1} AND {2020 * 12 + 12}" in sql
    assert re.findall(r"costagas_gold\.(\w+)", sql) == ["v_kpi_5"]
    for prohibida in ("puntaje", "probabilidad", "revisor_hash", "nota", "SELECT *"):
        assert prohibida not in sql


def test_la_ventana_cruza_el_anio():
    v = kpi5.ventana(2021, 3)
    assert len(v) == kpi5.VENTANA_MESES == 12
    assert v[0] == (2020, 4) and v[-1] == (2021, 3)
    assert "WHERE anio BETWEEN 2020 AND 2021" in kpi5.consulta(2021, 3)
    with pytest.raises(ValueError):
        kpi5.ventana(2020, 13)


def test_kpi5_es_cociente_de_sumas():
    r = kpi5.resumir(FILAS, 2020, 12)
    assert r["actual"]["revisadas"] == 10 and r["actual"]["confirmadas"] == 6
    assert r["actual"]["kpi5"] == pytest.approx(6 / 10)           # no (6/8 + 0/2) / 2
    assert r["actual"]["pendientes"] == 4
    assert r["por_senal"]["S12"]["kpi5"] == pytest.approx(6 / 8)
    assert r["por_senal"]["S2"]["kpi5"] == 0
    assert r["ventana"]["kpi5"] == pytest.approx(7 / 14)


def test_sin_revisiones_y_sin_fila_no_son_cero():
    r = kpi5.resumir(FILAS, 2020, 12)
    meses = {(t["anio"], t["mes"]): t for t in r["tendencia"]}
    assert meses[(2020, 11)]["kpi5"] is None and meses[(2020, 11)]["pendientes"] == 5
    assert meses[(2020, 1)]["revisadas"] is None and meses[(2020, 1)]["kpi5"] is None
    assert (2019, 12) not in meses


def test_conteos_no_convertibles_pasan_a_nulo_y_se_cuentan():
    r = kpi5.resumir([fila(2020, 12, "S12", "x", 1), fila(2020, 12, "S2", 2, 1)], 2020, 12)
    assert r["filas_no_convertibles"] == 1
    assert r["actual"]["revisadas"] == 2 and r["actual"]["kpi5"] == pytest.approx(0.5)


def test_ejecutar_usa_el_workgroup_y_pagina():
    athena = AthenaFalso(FILAS, por_pagina=2)
    filas, qid = kpi5.ejecutar(kpi5.consulta(2020, 12), athena, dormir=lambda s: None)
    assert qid == "qid-prueba" and len(filas) == len(FILAS)
    assert filas[2]["mes"] == "11"
    pedido = athena.pedidos[0]
    assert pedido["WorkGroup"] == config.ATHENA_WORKGROUP
    assert pedido["QueryExecutionContext"] == {"Database": "costagas_gold"}


def test_ejecutar_falla_si_athena_no_termina_bien():
    athena = AthenaFalso([], estados=("FAILED",), motivo="Table not found")
    with pytest.raises(kpi5.ConsultaFallida, match="Table not found"):
        kpi5.ejecutar("SELECT 1", athena, dormir=lambda s: None)


def test_generar_escribe_la_evidencia(tmp_path):
    athena = AthenaFalso(FILAS)
    texto = kpi5.generar(48, 2020, 12, cliente=athena, destino=tmp_path,
                         ejecutor=lambda sql, c: kpi5.ejecutar(sql, c, dormir=lambda s: None))
    archivo = tmp_path / "semana_48.md"
    assert archivo.read_text(encoding="utf-8") == texto
    assert texto.startswith("# KPI 5 · semana 48")
    for dato in ("qid-prueba", "v_kpi_5", "Fórmula", "Ventana", "| 10 | 6 | 4 | 60.0 % |",
                 "| 2020-11 | 0 | 0 | 5 | sin revisiones |", "| 2020-01 | sin fila |",
                 "no un robo", "```sql"):
        assert dato in texto, dato
    # Ningún mes sin revisiones se pinta como 0 %: solo S2 (2 revisadas, 0 confirmadas) lo es de verdad.
    assert texto.count("| 0.0 % |") == 1 and "| S2 | 2 | 0 | 1 | 0.0 % |" in texto


def test_generar_rechaza_semana_fuera_de_rango(tmp_path):
    with pytest.raises(ValueError):
        kpi5.generar(54, 2020, 12, destino=tmp_path, ejecutor=lambda sql, c: ([], "q"))


def test_el_reporte_no_trae_datos_de_persona(tmp_path):
    filas = [{**fila(2020, 12, "S12", 1, 1), "revisor_hash": "f" * 32, "nota": "texto"}]
    texto = kpi5.generar(1, 2020, 12, destino=tmp_path, ejecutor=lambda sql, c: (filas, "q"))
    assert "f" * 32 not in texto and "texto" not in texto
