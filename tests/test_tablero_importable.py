"""W22/B02: las seis páginas se pueden importar a Grafana sin tocarlas a mano.

`tests/test_tablero_paginas.py` ya vigila lo que **dice** cada página (su consulta, sus columnas,
que no muestre lo que opina el modelo). Esto vigila lo otro: que el paquete sea importable —uid
únicos, el origen de datos por variable y ningún secreto— y que el script y el aprovisionamiento
nombren las mismas seis páginas. Una página que choca de uid pisa a otra al importarla, y eso
solo se ve cuando ya pasó.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
DIR = RAIZ / "dashboards" / "grafana"
IMPORTADOR = DIR / "importar.sh"
PROV_DS = DIR / "provisioning" / "datasources" / "athena.yaml"
PROV_TAB = DIR / "provisioning" / "dashboards" / "costagas.yaml"

PAGINAS = ["01_resumen", "02_balance_unidades", "03_bandeja", "04_mercado", "05_semaforo",
           "06_revision_ciega"]


def leer(pagina: str) -> dict:
    return json.loads((DIR / f"{pagina}.json").read_text(encoding="utf-8"))


@pytest.mark.parametrize("pagina", PAGINAS)
def test_cada_pagina_es_json_valido_y_se_identifica(pagina):
    doc = leer(pagina)

    assert doc["uid"], "sin uid, cada importación crea una copia nueva"
    assert doc["title"].startswith("Costa Gas"), "el título agrupa las páginas en la lista"
    assert doc["refresh"] == "5m", "ADR 0016: una consulta por página cada 5 minutos"


def test_los_uid_no_chocan():
    """Dos páginas con el mismo uid: la segunda importación pisa a la primera."""
    uids = [leer(p)["uid"] for p in PAGINAS]

    assert len(set(uids)) == len(uids), f"uid repetido: {uids}"


@pytest.mark.parametrize("pagina", PAGINAS)
def test_el_origen_de_datos_se_elige_por_variable(pagina):
    """Nada de un uid de origen de datos fijo: cambia en cada instancia de Grafana."""
    crudo = (DIR / f"{pagina}.json").read_text(encoding="utf-8")
    doc = leer(pagina)

    variables = {v["name"]: v for v in doc["templating"]["list"]}
    assert variables["ds_athena"]["type"] == "datasource"
    assert variables["ds_athena"]["query"] == "grafana-athena-datasource"
    assert "${ds_athena}" in crudo


@pytest.mark.parametrize("pagina", PAGINAS)
def test_ninguna_pagina_lleva_un_secreto(pagina):
    """Un JSON exportado puede arrastrar credenciales; estos se escriben a mano y no deben."""
    crudo = (DIR / f"{pagina}.json").read_text(encoding="utf-8").lower()

    for prohibido in ("accesskey", "secretkey", "akia", "password", "authorization"):
        assert prohibido not in crudo, f"{pagina} trae {prohibido}"


def test_el_importador_nombra_las_seis_paginas():
    texto = IMPORTADOR.read_text(encoding="utf-8")

    for pagina in PAGINAS:
        assert pagina in texto, f"importar.sh no sube {pagina}"
    # Actualiza por uid en vez de crear una copia en cada corrida.
    assert '"overwrite": True' in texto or '"overwrite": true' in texto


def test_el_importador_no_acepta_el_token_como_argumento():
    """Un argumento queda en el historial del shell; una variable de entorno no."""
    texto = IMPORTADOR.read_text(encoding="utf-8")

    assert 'GRAFANA_TOKEN:?' in texto, "el token se exige por entorno"
    assert "echo ${GRAFANA_TOKEN}" not in texto and 'echo "$GRAFANA_TOKEN"' not in texto


def test_el_aprovisionamiento_no_trae_claves_escritas():
    """Las claves se leen del entorno del proceso de Grafana, nunca del repositorio."""
    ds = yaml.safe_load(PROV_DS.read_text(encoding="utf-8"))["datasources"][0]

    assert ds["type"] == "grafana-athena-datasource"
    assert ds["jsonData"]["defaultRegion"] == "us-east-2", "ADR 0011"
    assert ds["jsonData"]["workgroup"] == "costagas-wg"
    for valor in ds["secureJsonData"].values():
        assert valor.startswith("${") and valor.endswith("}"), f"clave escrita a mano: {valor}"


def test_el_aprovisionamiento_de_paginas_no_deja_editar_desde_la_interfaz():
    """La fuente de verdad es el repositorio: un cambio hecho en Grafana se perdería sin rastro."""
    proveedor = yaml.safe_load(PROV_TAB.read_text(encoding="utf-8"))["providers"][0]

    assert proveedor["allowUiUpdates"] is False
    assert proveedor["type"] == "file"


def test_el_valor_all_ya_viene_entre_comillas_para_sql():
    """Grafana inserta el allValue tal cual, sin aplicar :sqlstring (29/11/2026: Athena
    respondio «Column '__all' cannot be resolved»). Por eso el valor lleva sus comillas."""
    import glob
    import json

    for f in sorted(glob.glob("dashboards/grafana/0*.json")):
        pagina = json.load(open(f, encoding="utf-8"))
        for v in pagina.get("templating", {}).get("list", []):
            if v.get("includeAll"):
                assert v.get("allValue") == "'__all'", (f, v["name"])
