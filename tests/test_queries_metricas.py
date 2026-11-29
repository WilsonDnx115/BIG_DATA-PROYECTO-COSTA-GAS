"""Consulta de métricas WP 0.8: particiones, priorización y límites documentales."""
import re
import sqlite3
from pathlib import Path

from src.models import evaluacion_base as ev

RAIZ = Path(__file__).resolve().parents[1]
QUERY = RAIZ / "sql/athena/queries/metricas_modelo.sql"
ANALISIS = RAIZ / "sql/athena/analisis/alertas_por_senal_mes.sql"


def test_consultas_filtran_particiones_y_no_exponen_identificadores():
    sql = QUERY.read_text(encoding="utf-8").lower()
    figura = ANALISIS.read_text(encoding="utf-8").lower()
    for consulta in (sql, figura):
        assert re.search(r"anio\s*=\s*2022", consulta)
        assert re.search(r"mes\s+between\s+1\s+and\s+12", consulta)
        assert "group by anio, mes" in consulta or "partition by" in consulta
    assert "precision_top20_documental" in sql
    assert "cast(null as double)" in sql
    assert "'pendiente" not in sql
    assert "'no cubierto:" in sql
    assert "revisor_hash" not in sql and "nota" not in sql


def test_top20_sql_reconcilia_priorizacion_python_y_no_fabrica_metricas():
    sql = QUERY.read_text(encoding="utf-8")
    con = sqlite3.connect(":memory:")
    con.executescript("""
        CREATE TABLE costagas_gold_fact_alerta (
          id_alerta TEXT, senal TEXT, fecha TEXT, puntaje REAL,
          grado_evidencia TEXT, anio INT, mes INT);
        CREATE TABLE costagas_gold_revision_alerta (
          id_alerta TEXT, estado TEXT, revisado_en TEXT);
    """.replace("costagas_gold_", ""))
    filas = [
        (f"id-{i:02}", "S1" if i % 2 else "S2", f"2023-06-{(i % 28) + 1:02}", float(i % 5),
         ("alto", "medio", "indicio")[i % 3], 2023, 6)
        for i in range(25)
    ]
    con.executemany("INSERT INTO fact_alerta VALUES (?, ?, ?, ?, ?, ?, ?)", filas)
    resultado = con.execute(sql.replace("costagas_gold.", "")).fetchone()
    alertas = __import__("pandas").DataFrame(filas, columns=[
        "id_alerta", "senal", "fecha", "puntaje", "grado_evidencia", "anio", "mes"])
    top_python = ev.priorizar(alertas, k=20).id_alerta.tolist()
    metricas_python = ev.metricas(
        alertas, ev.priorizar(alertas, k=20), [],
        __import__("pandas").DataFrame({"anio": [2023], "mes": [6]}), k=20)
    top_sql = [r[0] for r in con.execute("""
        WITH base AS (
          SELECT id_alerta, senal, fecha, puntaje, grado_evidencia,
                 rank() OVER (PARTITION BY senal ORDER BY puntaje ASC) AS rango_puntaje,
                 count(*) OVER (PARTITION BY senal, puntaje) AS empates,
                 count(*) OVER (PARTITION BY senal) AS n_senal,
                 CASE grado_evidencia WHEN 'alto' THEN 2 WHEN 'medio' THEN 1
                      WHEN 'indicio' THEN 0 END AS grado_orden
          FROM fact_alerta WHERE (anio = 2022 AND mes BETWEEN 1 AND 12)
             OR (anio = 2023 AND mes BETWEEN 1 AND 12)
        ), orden AS (
          SELECT *, (rango_puntaje + (empates - 1) / 2.0) / n_senal AS pct
          FROM base
        )
        SELECT id_alerta FROM orden
        ORDER BY grado_orden DESC, pct DESC, fecha DESC, id_alerta ASC LIMIT 20
    """)]
    assert top_sql == top_python
    assert resultado[0] == 25 and resultado[1] == 20
    assert resultado[2] == 0 and resultado[3] == 0
    assert resultado[4:7] == (None, None, None)
    assert metricas_python["precision@20_documental"] is resultado[4]
    assert metricas_python["tasa_base_control_aleatorio"] is resultado[5]
    assert metricas_python["recuperacion_casos_conocidos"] is resultado[6]
