"""Las fórmulas de la página Resumen, conciliadas con Python (B14 v2; CLAUDE.md, «Evidencias»).

`sql/athena/queries/tablero_resumen.sql` repite, texto a texto, las expresiones de los KPI de
`sql/athena/tablero/resumen.sql` (primera prueba) y se ejecuta en SQLite sobre una tabla
pequeña de datos SINTÉTICOS (no son cifras del negocio). El mismo cálculo se hace en pandas de
forma independiente y los dos deben coincidir mes a mes, incluidos los NULL.
"""
import math
import re
import sqlite3
from pathlib import Path

import pandas as pd
import pytest

from src.common import config

RAIZ = Path(__file__).resolve().parents[1]
CONSULTA = RAIZ / "sql" / "athena" / "queries" / "tablero_resumen.sql"
TABLERO = RAIZ / "sql" / "athena" / "tablero" / "resumen.sql"
KPIS = ("kpi1_sin_merma", "kpi1_con_merma", "kpi2_soles", "kpi3_pct", "kpi4_soles_por_t", "kpi5_pct")


def _sin_comentarios(sql: str) -> str:
    return "\n".join(l for l in sql.splitlines() if not l.strip().startswith("--"))


def _expresiones(sql: str) -> dict[str, str]:
    """{alias: expresión normalizada} de cada columna kpi* de la consulta."""
    cuerpo = _sin_comentarios(sql)
    salida = {}
    for kpi in KPIS:
        m = re.search(rf",\s*((?:(?!,\s*\n).)*?)\s+AS\s+{kpi}\b", cuerpo, re.S)
        assert m, f"falta {kpi}"
        salida[kpi] = " ".join(m.group(1).split())
    return salida


def test_las_formulas_son_las_del_tablero():
    """Si resumen.sql cambia una fórmula, esta consulta (y su conciliación) tiene que cambiar."""
    assert _expresiones(CONSULTA.read_text(encoding="utf-8")) == _expresiones(TABLERO.read_text(encoding="utf-8"))


def test_filtra_el_anio_piloto_en_cada_vista():
    cuerpo = _sin_comentarios(CONSULTA.read_text(encoding="utf-8"))
    bloques = re.findall(r"FROM costagas_gold\.(v_kpi_\d)(.*?)GROUP BY", cuerpo, re.S)
    assert sorted(v for v, _ in bloques) == [f"v_kpi_{n}" for n in range(1, 6)]
    for vista, resto in bloques:
        assert f"anio = {config.ANIO_PILOTO}" in resto, vista
    assert "${" not in cuerpo                     # se corre tal cual, sin variables de Grafana


# --- datos sintéticos pequeños ---------------------------------------------------------------

MERMA = config.MERMA_TECNICA_PCT

V_KPI_1 = pd.DataFrame([
    # producto, anio, mes, kg_comprados, kg_vendidos, merma_tecnica_pct
    ("GLP-E", 2020, 1, 1000.0, 950.0, MERMA),
    ("GLP-G", 2020, 1, 3000.0, 2970.0, MERMA),
    ("GLP-E", 2020, 2, 0.0, 10.0, None),          # sin compras: KPI 1 nulo, no infinito
    ("GLP-E", 2020, 3, 500.0, 480.0, MERMA),
    ("GLP-E", 2019, 12, 9999.0, 1.0, MERMA),      # fuera del periodo: no entra
], columns=["producto", "anio", "mes", "kg_comprados", "kg_vendidos", "merma_tecnica_pct"])

V_KPI_2 = pd.DataFrame([
    ("GLP-E", 2020, 1, 120.5), ("GLP-G", 2020, 1, 60.0), ("GLP-E", 2020, 3, -8.0),
    ("GLP-E", 2021, 1, 1e6),
], columns=["producto", "anio", "mes", "valor_diferencia_soles"])

V_KPI_3 = pd.DataFrame([
    (2020, 1, 40, 30), (2020, 2, 0, 0), (2020, 3, 10, 9),
], columns=["anio", "mes", "n_compras", "n_con_segundo_registro"])

V_KPI_4 = pd.DataFrame([
    ("reparto", 2020, 1, 800.0, 20000.0), ("transporte", 2020, 1, 1200.0, 60000.0),
    ("reparto", 2020, 3, 100.0, 0.0),             # kg cero: KPI 4 nulo
], columns=["rol", "anio", "mes", "combustible_soles", "kg"])

V_KPI_5 = pd.DataFrame([
    ("S12", 2020, 1, 8, 6), ("S2", 2020, 1, 2, 0), ("S12", 2020, 4, 0, 0),
], columns=["senal", "anio", "mes", "n_revisadas", "n_confirmadas"])

VISTAS = {"v_kpi_1": V_KPI_1, "v_kpi_2": V_KPI_2, "v_kpi_3": V_KPI_3, "v_kpi_4": V_KPI_4,
          "v_kpi_5": V_KPI_5}


def _resultado_sql() -> pd.DataFrame:
    con = sqlite3.connect(":memory:")
    for nombre, df in VISTAS.items():
        df.to_sql(nombre, con, index=False)
    sql = CONSULTA.read_text(encoding="utf-8").replace("costagas_gold.", "")
    return pd.read_sql_query(sql, con)


def _div(a, b):
    return None if b is None or pd.isna(b) or b == 0 or a is None or pd.isna(a) else a / b


def _resultado_python() -> pd.DataFrame:
    """El mismo cálculo, escrito aparte con pandas: cociente de sumas por mes."""
    def periodo(df):
        return df[df.anio == config.ANIO_PILOTO]

    k1 = periodo(V_KPI_1).groupby(["anio", "mes"]).agg(c=("kg_comprados", "sum"), v=("kg_vendidos", "sum"),
                                                        m=("merma_tecnica_pct", "max"))
    k2 = periodo(V_KPI_2).groupby(["anio", "mes"]).valor_diferencia_soles.sum()
    k3 = periodo(V_KPI_3).groupby(["anio", "mes"]).sum(numeric_only=True)
    k4 = periodo(V_KPI_4).groupby(["anio", "mes"]).sum(numeric_only=True)
    k5 = periodo(V_KPI_5).groupby(["anio", "mes"]).sum(numeric_only=True)
    meses = sorted(set(k1.index) | set(k2.index) | set(k3.index) | set(k4.index) | set(k5.index))

    filas = []
    for clave in meses:
        f = {"anio": clave[0], "mes": clave[1]}
        if clave in k1.index:
            r = k1.loc[clave]
            bruto = _div(r.c - r.v, r.c)
            f["kpi1_sin_merma"] = bruto
            f["kpi1_con_merma"] = None if bruto is None or pd.isna(r.m) else bruto - r.m
        f["kpi2_soles"] = float(k2.loc[clave]) if clave in k2.index else None
        if clave in k3.index:
            f["kpi3_pct"] = _div(k3.loc[clave].n_con_segundo_registro, k3.loc[clave].n_compras)
        if clave in k4.index:
            f["kpi4_soles_por_t"] = _div(k4.loc[clave].combustible_soles, k4.loc[clave].kg / 1000.0)
        if clave in k5.index:
            f["kpi5_pct"] = _div(k5.loc[clave].n_confirmadas, k5.loc[clave].n_revisadas)
        filas.append(f)
    return pd.DataFrame(filas).reindex(columns=["anio", "mes", *KPIS])


def _igual(a, b) -> bool:
    nulo_a = a is None or (isinstance(a, float) and math.isnan(a))
    nulo_b = b is None or (isinstance(b, float) and math.isnan(b))
    if nulo_a or nulo_b:
        return nulo_a and nulo_b
    return math.isclose(float(a), float(b), rel_tol=1e-12, abs_tol=1e-12)


def test_sql_y_python_dan_lo_mismo_mes_a_mes():
    sql, py = _resultado_sql(), _resultado_python()
    assert sql[["anio", "mes"]].values.tolist() == py[["anio", "mes"]].values.tolist()
    for kpi in KPIS:
        for i, (a, b) in enumerate(zip(sql[kpi], py[kpi], strict=True)):
            assert _igual(a, b), f"{kpi} en {sql.anio[i]}-{sql.mes[i]:02d}: SQL={a} Python={b}"


def test_los_casos_borde_quedan_nulos_y_no_en_cero():
    sql = _resultado_sql().set_index("mes")
    assert pd.isna(sql.loc[2, "kpi1_sin_merma"])          # sin compras
    assert pd.isna(sql.loc[2, "kpi3_pct"])                # sin compras con S12
    assert pd.isna(sql.loc[3, "kpi4_soles_por_t"])        # kg cero
    assert pd.isna(sql.loc[4, "kpi5_pct"])                # nada revisado todavía
    assert pd.isna(sql.loc[4, "kpi1_sin_merma"])          # el mes no tiene fila en v_kpi_1
    assert 12 not in sql.index                            # 2019 no entra


def test_cociente_de_sumas_y_no_promedio_de_porcentajes():
    """Enero: dos productos con pesos distintos. El promedio de sus KPI daría otro número."""
    enero = _resultado_sql().set_index("mes").loc[1]
    assert enero.kpi1_sin_merma == pytest.approx((4000 - 3920) / 4000)
    promedio = ((1000 - 950) / 1000 + (3000 - 2970) / 3000) / 2
    assert enero.kpi1_sin_merma != pytest.approx(promedio)
    assert enero.kpi1_con_merma == pytest.approx((4000 - 3920) / 4000 - MERMA)
    assert enero.kpi4_soles_por_t == pytest.approx(2000 / 80)
    assert enero.kpi5_pct == pytest.approx(6 / 10)
