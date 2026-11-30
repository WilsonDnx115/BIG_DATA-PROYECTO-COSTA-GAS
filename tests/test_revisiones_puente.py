"""El puente entre lo que escribe el portal y lo que lee `evaluacion_base`.

Las cuatro cosas que el 29/11/2026 impedian cargar una revision hecha en el
portal: el formulario rechazaba `sin_concluir`, no guardaba la referencia de
evidencia, nadie convertia la tabla al CSV del modulo y el control de autoria
comparaba un hash contra un nombre en claro.
"""
from __future__ import annotations

import pandas as pd
import pytest

from src.models import evaluacion_base, revisiones_csv
from src.portal import revision

SAL = "sal-de-prueba"


@pytest.fixture(autouse=True)
def _sal(monkeypatch):
    monkeypatch.setenv("SEUDONIMO_SAL", SAL)


def _cuerpo(**cambios):
    base = {"id_alerta": "A1", "estado": "confirmada", "causa": "digitacion",
            "nivel_evidencia": 2, "evidencia_ref": "factura F-001"}
    base.update(cambios)
    return base


def test_el_formulario_acepta_sin_concluir():
    """Es uno de los tres estados del protocolo y del DDL; antes se rechazaba."""
    fila = revision.validar(_cuerpo(estado="sin_concluir", evidencia_ref=None), "wilson")
    assert fila["estado"] == "sin_concluir"
    assert fila["evidencia_ref"] is None


def test_una_decision_sin_referencia_no_pasa():
    """`evaluacion_base` la rechazaria al cargar el lote; se para en el formulario."""
    with pytest.raises(ValueError, match="evidencia_ref"):
        revision.validar(_cuerpo(evidencia_ref=None), "wilson")
    with pytest.raises(ValueError, match="evidencia_ref"):
        revision.validar(_cuerpo(estado="descartada", evidencia_ref="  "), "wilson")


def test_la_referencia_viaja_al_insert():
    fila = revision.validar(_cuerpo(), "wilson")
    sql = revision.sentencia(fila)
    assert "evidencia_ref" in sql
    assert "'factura F-001'" in sql


def test_el_insert_deja_nula_la_referencia_de_sin_concluir():
    fila = revision.validar(_cuerpo(estado="sin_concluir", evidencia_ref=None), "wilson")
    assert ", NULL," in revision.sentencia(fila)


def _tabla():
    return pd.DataFrame([
        {"id_alerta": "A1", "estado": "confirmada", "evidencia_ref": "F-001",
         "revisor_hash": "h-wilson", "revisado_en": "2026-11-29T10:00:00+00:00"},
        {"id_alerta": "A2", "estado": "descartada", "evidencia_ref": "NC-7",
         "revisor_hash": "h-wilson", "revisado_en": "2026-11-29T10:05:00+00:00"},
        {"id_alerta": "A3", "estado": "sin_concluir", "evidencia_ref": None,
         "revisor_hash": "h-wilson", "revisado_en": "2026-11-29T10:06:00+00:00"},
    ])


def test_la_conversion_traduce_los_tres_estados():
    """'sin_concluir' queda nulo: el modulo solo cuenta como terminadas las no nulas."""
    salida = revisiones_csv.convertir(_tabla()).set_index("id_alerta")
    assert salida.loc["A1", "confirmada"] is True
    assert salida.loc["A2", "confirmada"] is False
    assert salida.loc["A3", "confirmada"] is None


def test_la_conversion_da_las_columnas_que_pide_el_modulo():
    assert list(revisiones_csv.convertir(_tabla())) == revisiones_csv.SALIDA


def test_solo_entra_la_ultima_revision_de_cada_alerta():
    """La tabla es de solo inserciones: una correccion es una fila posterior."""
    tabla = pd.concat([_tabla(), pd.DataFrame([
        {"id_alerta": "A1", "estado": "descartada", "evidencia_ref": "NC-9",
         "revisor_hash": "h-wilson", "revisado_en": "2026-11-29T18:00:00+00:00"}])])
    salida = revisiones_csv.convertir(tabla).set_index("id_alerta")
    assert len(salida) == 3
    assert salida.loc["A1", "confirmada"] is False
    assert salida.loc["A1", "evidencia_ref"] == "NC-9"


def test_un_estado_desconocido_no_se_adivina():
    tabla = _tabla().assign(estado=["confirmada", "descartada", "quiza"])
    with pytest.raises(ValueError, match="estado no previsto"):
        revisiones_csv.convertir(tabla)


def test_una_tabla_vacia_no_inventa_revisiones():
    vacia = pd.DataFrame(columns=list(revisiones_csv.ENTRADA))
    assert revisiones_csv.convertir(vacia).empty


def test_el_autor_no_puede_firmar_ni_con_su_hash():
    """El agujero medido: `revisor_id` es un hash y nunca igualaba al nombre."""
    autor = "Frank Trelles"
    propio = revision.revisor_hash(autor)
    revisiones = pd.DataFrame([{"id_alerta": "A1", "confirmada": True,
                                "revisor_id": propio, "evidencia_ref": "F-001"}])
    with pytest.raises(ValueError, match="revisor distinto del autor"):
        evaluacion_base._revisiones(revisiones, autor, {"A1"})


def test_un_revisor_distinto_si_pasa():
    revisiones = pd.DataFrame([{"id_alerta": "A1", "confirmada": True,
                                "revisor_id": revision.revisor_hash("wilson"),
                                "evidencia_ref": "F-001"}])
    assert len(evaluacion_base._revisiones(revisiones, "Frank Trelles", {"A1"})) == 1


def test_sin_sal_el_control_no_aprueba_a_ciegas(monkeypatch):
    """Sin sal no se puede verificar al autor: falla cerrado, no aprueba."""
    from src.common import limpieza

    monkeypatch.delenv("SEUDONIMO_SAL", raising=False)
    limpieza.obtener_sal.cache_clear()
    monkeypatch.setattr(limpieza, "obtener_sal",
                        lambda: (_ for _ in ()).throw(RuntimeError("sin sal")))
    revisiones = pd.DataFrame([{"id_alerta": "A1", "confirmada": True,
                                "revisor_id": "h", "evidencia_ref": "F-001"}])
    with pytest.raises(ValueError):
        evaluacion_base._revisiones(revisiones, "Frank Trelles", {"A1"})


def test_la_sal_sale_de_ssm_cuando_no_hay_variable(monkeypatch):
    """En AWS la sal no viaja en la plantilla: la funcion la pide a Parameter Store.

    Medido el 29/11/2026: toda revision respondia «falta SEUDONIMO_SAL» porque
    `revisor_hash` leia solo la variable de entorno, aunque el rol ya tenia
    `ssm:GetParameter` sobre el parametro.
    """
    from src.common import limpieza

    monkeypatch.delenv("SEUDONIMO_SAL", raising=False)
    limpieza.obtener_sal.cache_clear()
    monkeypatch.setattr(limpieza, "obtener_sal", lambda: "sal-de-ssm")
    assert revision.revisor_hash("wilson") == revision.revisor_hash("wilson", "sal-de-ssm")


def test_sin_sal_en_ningun_lado_la_revision_no_se_guarda(monkeypatch):
    """Falla cerrado: antes que guardar al revisor en claro, no se guarda nada."""
    from src.common import limpieza

    monkeypatch.delenv("SEUDONIMO_SAL", raising=False)
    limpieza.obtener_sal.cache_clear()
    monkeypatch.setattr(limpieza, "obtener_sal",
                        lambda: (_ for _ in ()).throw(RuntimeError("sin sal")))
    with pytest.raises(ValueError, match="SEUDONIMO_SAL"):
        revision.validar(_cuerpo(), "wilson")
