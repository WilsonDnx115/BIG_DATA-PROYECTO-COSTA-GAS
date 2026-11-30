"""Línea base desde Gold (evaluacion_base --fuente gold), con alertas y revisiones sintéticas.

Las alertas y los revisores son de prueba: no son de la empresa ni del equipo.
"""
import json

import pandas as pd
import pytest

from src.models import evaluacion_base as ev
from src.portal.revision import revisor_hash

SAL = "sal-de-prueba"


def alertas(n=40):
    return pd.DataFrame({
        "id_alerta": [f"a{i:03d}" for i in range(n)],
        "senal": ["S6" if i % 2 else "S12" for i in range(n)],
        "resolucion": "factura", "fecha": pd.date_range("2022-02-01", periods=n, freq="7D"),
        "unidad_id": "PLACA0", "rol": "transporte", "factura_id": [f"P|F1|{i}" for i in range(n)],
        "codigo_scop": None, "kg": 20_000.0, "motivo": "m", "fuentes": "f",
        "puntaje": [float(i) for i in range(n)], "grado_evidencia": ["alto" if i < 10 else "medio" for i in range(n)],
        "anio": [2022] * n, "mes": [1 + (i // 5) % 12 for i in range(n)],
    })


def revision(id_alerta, estado, revisor, ref="doc", minuto=0):
    return {"id_alerta": id_alerta, "estado": estado, "evidencia_ref": ref if estado != "sin_concluir" else None,
            "revisor_hash": revisor, "revisado_en": f"2026-11-30T01:{minuto:02d}:00+00:00"}


def test_la_revision_independiente_entra_y_la_adjudicacion_automatica_no(tmp_path):
    wilson = revisor_hash("wilson", sal=SAL)
    tabla = pd.DataFrame([
        revision("a039", "confirmada", wilson),
        revision("a001", "descartada", wilson),
        revision("a003", "sin_concluir", wilson),
        revision("a00x", "confirmada", wilson),                           # id mal escrito
        revision("a005", "confirmada", ev.ADJUDICACION_POR_CONTRASTE, ref=None),
    ])
    r = ev.ejecutar_gold(alertas(), tabla, SAL, tmp_path, autor_modelo="frank")
    assert r["entradas"]["adjudicacion_automatica_excluida"] == 1
    assert r["entradas"]["ids_revisados_que_no_existen_en_fact_alerta"] == ["a00x"]
    assert r["entradas"]["revisiones_independientes"] == 3
    assert r["metricas"]["alertas_total"] == 40 and r["estado"] == "calculado_pendiente_validacion"
    # Sin las 20 del top decididas, la precisión es nula y se dice por qué.
    assert r["metricas"]["precision@20_documental"] is None and "precision@20_documental" in r["causas_null"]
    guardado = json.loads((tmp_path / "linea_base_tecnica.json").read_text(encoding="utf-8"))
    assert guardado["metricas"]["alertas_total"] == 40
    muestra = pd.read_csv(tmp_path / "expedientes_revision.csv")
    assert len(muestra) == 30 and not {"unidad_id", "rol", "puntaje", "grado_evidencia"} & set(muestra.columns)


def test_el_autor_del_modelo_no_puede_ser_revisor(tmp_path):
    frank = revisor_hash("frank", sal=SAL)
    tabla = pd.DataFrame([revision("a039", "confirmada", frank)])
    with pytest.raises(ValueError, match="revisor distinto del autor"):
        ev.ejecutar_gold(alertas(), tabla, SAL, tmp_path, autor_modelo="frank")


def test_sin_sal_no_se_verifica_la_independencia(tmp_path):
    with pytest.raises(ValueError, match="sin sal"):
        ev.ejecutar_gold(alertas(), pd.DataFrame([revision("a001", "descartada", "x")]), "", tmp_path, "frank")


def test_la_muestra_aleatoria_revisada_cuenta_sin_concluir_aparte():
    r = pd.DataFrame({"id_alerta": ["a", "b", "c", "d"], "confirmada": [True, False, None, False],
                      "revisor_id": "w", "evidencia_ref": ["x", "x", "", "x"]})
    m = ev.muestra_aleatoria_revisada(r, ids_top=["a"])
    assert (m["revisadas"], m["decididas"], m["confirmadas"], m["sin_concluir"]) == (3, 2, 0, 1)
    assert m["confirmadas_sobre_decididas"] == 0.0
