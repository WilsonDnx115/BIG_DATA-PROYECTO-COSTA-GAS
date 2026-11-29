"""El formulario de revisión del portal valida lo mismo que `src/portal/revision.py` (B11 v2).

Dos niveles:

* sin navegador ni node: las listas de `portal/app.js` y las opciones de `portal/index.html`
  son exactamente las de `revision.py` (causas, estados, niveles 1 a 3);
* con node instalado: `validarRevision` se ejecuta de verdad y una causa fuera de la lista,
  un nivel fuera de 1 a 3 o una «sustracción» sin nivel 3 no se pueden enviar.
"""
import json
import re
import shutil
import subprocess
from pathlib import Path

import pytest

from src.portal import revision

RAIZ = Path(__file__).resolve().parents[1]
APP = (RAIZ / "portal" / "app.js").read_text(encoding="utf-8")
INDICE = (RAIZ / "portal" / "index.html").read_text(encoding="utf-8")


def _lista_js(nombre: str) -> list[str]:
    (cuerpo,) = re.findall(rf"var {nombre} = \[(.*?)\];", APP, re.S)
    return re.findall(r'"(\w+)"', cuerpo) or re.findall(r"\b(\d+)\b", cuerpo)


def _opciones_html(campo: str) -> list[str]:
    (bloque,) = re.findall(rf'<select id="{campo}".*?</select>', INDICE, re.S)
    return [v for v in re.findall(r'<option value="([^"]*)"', bloque) if v]


def test_las_causas_son_las_de_revision_py():
    assert _lista_js("CAUSAS") == list(revision.CAUSAS)
    assert _opciones_html("campo-causa") == list(revision.CAUSAS)


def test_los_estados_son_los_de_revision_py():
    assert _lista_js("ESTADOS") == list(revision.ESTADOS)
    radios = re.findall(r'type="radio" name="estado" value="(\w+)"', INDICE)
    assert radios == list(revision.ESTADOS)


def test_los_niveles_son_los_de_revision_py():
    assert [int(n) for n in _lista_js("NIVELES")] == list(revision.EVIDENCIAS)
    assert [int(n) for n in _opciones_html("campo-nivel")] == list(revision.EVIDENCIAS)
    assert f"NIVEL_SUSTRACCION = {revision.EVIDENCIA_SUSTRACCION};" in APP
    assert f"NOTA_MAXIMA = {revision.NOTA_MAXIMA};" in APP


def test_el_formulario_no_pide_revisor_ni_puntaje():
    """El revisor sale del token (revision.py) y la revisión es ciega."""
    (form,) = re.findall(r'<form id="form-revision".*?</form>', INDICE, re.S)
    for prohibido in ("revisor", "puntaje", "probabilidad", "grado_evidencia"):
        assert prohibido not in form.lower()
    assert "revisor" not in re.findall(r"var cuerpo = \{(.*?)\};", APP, re.S)[0]


def test_el_formulario_envia_a_la_funcion_revision():
    assert 'llamar("revision"' in APP
    assert (RAIZ / "src" / "portal" / "revision.py").exists()
    assert "#revision/" in INDICE or "#revision" in INDICE


# --- ejecución real de validarRevision con node -----------------------------------------------

NODE = shutil.which("node")


def _validar(datos: dict) -> dict:
    inicio = APP.index("function validarRevision")
    fin = APP.index("function errorRevision")
    previas = APP[APP.index("var CAUSAS"):APP.index("/**", APP.index("var ID_ALERTA"))]
    programa = (previas + APP[inicio:fin] +
                f"process.stdout.write(JSON.stringify(validarRevision({json.dumps(datos)})));")
    salida = subprocess.run([NODE, "-e", programa], capture_output=True, text=True, check=True, timeout=30)
    return json.loads(salida.stdout)


VALIDA = {"id_alerta": "S12-0001", "estado": "confirmada", "causa": "digitacion",
          "nivel_evidencia": "2", "evidencia_ref": "factura F001-1",
          "nota": "factura F001-1 y orden SCOP con kg distintos"}


@pytest.mark.skipif(NODE is None, reason="node no está instalado")
def test_una_revision_valida_se_envia_sin_revisor():
    r = _validar(VALIDA)
    assert r["ok"] is True
    assert r["cuerpo"] == {"id_alerta": "S12-0001", "estado": "confirmada", "causa": "digitacion",
                           "nivel_evidencia": 2, "evidencia_ref": "factura F001-1",
                           "nota": VALIDA["nota"]}
    assert "revisor" not in r["cuerpo"]


@pytest.mark.skipif(NODE is None, reason="node no está instalado")
@pytest.mark.parametrize("cambio", [
    {"causa": "robo"},                                   # causa fuera de la lista
    {"causa": ""},
    {"estado": "pendiente"},
    {"nivel_evidencia": "4"},
    {"nivel_evidencia": "0"},
    {"nivel_evidencia": "dos"},
    {"causa": "sustraccion_confirmada", "nivel_evidencia": "2"},
    {"id_alerta": "S12 0001"},
    {"id_alerta": ""},
    {"nota": "x" * 501},
    {"nota": "texto con ' comilla"},
    {"nota": "texto -- comentario"},
])
def test_lo_que_revision_py_rechaza_no_se_puede_enviar(cambio):
    r = _validar({**VALIDA, **cambio})
    assert r["ok"] is False and r["error"]


@pytest.mark.skipif(NODE is None, reason="node no está instalado")
def test_sustraccion_en_nivel_3_si_se_envia():
    r = _validar({**VALIDA, "causa": "sustraccion_confirmada", "nivel_evidencia": "3"})
    assert r["ok"] is True and r["cuerpo"]["nivel_evidencia"] == 3


@pytest.mark.skipif(NODE is None, reason="node no está instalado")
def test_la_nota_vacia_no_viaja():
    r = _validar({**VALIDA, "nota": "   "})
    assert r["ok"] is True and "nota" not in r["cuerpo"]


@pytest.mark.skipif(NODE is None, reason="node no está instalado")
def test_el_cuerpo_valido_pasa_la_validacion_de_revision_py(monkeypatch):
    """Lo que el navegador deja pasar, la función también lo acepta (mismas reglas)."""
    monkeypatch.setenv("SEUDONIMO_SAL", "sal-de-prueba")
    r = _validar(VALIDA)
    fila = revision.validar(r["cuerpo"], "revisor-de-prueba")
    assert fila["causa"] == "digitacion" and fila["nivel_evidencia"] == 2
