"""W22: la página del tablero está cableada con lo que la función `kpis` de verdad responde.

No abre un navegador: lee `portal/tablero.*` y lo amarra a `src/portal/kpis.py`, que es quien
consulta Gold. Lo que se comprueba es lo que se puede romper sin darse cuenta:

* el tablero solo pide vistas de la lista cerrada de `kpis.py`, y las columnas que grafica
  existen en el SQL de esa vista (`sql/athena/vistas/`);
* no manda SQL ni URL escritas a mano: el nombre de la vista viaja en el cuerpo;
* no pinta un cero cuando falta el dato, ni cuando la vista no está desplegada;
* no muestra datos personales ni el hash del revisor;
* las dos páginas se enlazan: carga de datos y tablero.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

from src.portal.kpis import VISTAS

RAIZ = Path(__file__).resolve().parents[1]
PORTAL = RAIZ / "portal"
VISTAS_SQL = RAIZ / "sql" / "athena" / "vistas"

TABLERO = (PORTAL / "tablero.js").read_text(encoding="utf-8")
PAGINA = (PORTAL / "tablero.html").read_text(encoding="utf-8")
INDICE = (PORTAL / "index.html").read_text(encoding="utf-8")

# Las vistas que pide cada panel, tal como las declara PANELES.
PEDIDAS = sorted(set(re.findall(r'vista: "(\w+)"', TABLERO)))
# Columna que grafica cada panel: (vista, campo).
CAMPOS = sorted(set(re.findall(r'vista: "(\w+)",[^}]*?campo: "(\w+)"', TABLERO, re.S)))


def test_la_pagina_carga_el_tablero_despues_de_app():
    assert PAGINA.index('src="app.js"') < PAGINA.index('src="tablero.js"'), \
        "tablero.js usa Portal.llamar, que define app.js"


def test_hay_paneles_y_todos_piden_una_vista_de_la_lista_cerrada():
    assert PEDIDAS, "tablero.js no declara ningún panel"
    assert set(PEDIDAS) <= set(VISTAS), \
        f"vistas que kpis.py rechazaría: {sorted(set(PEDIDAS) - set(VISTAS))}"


def test_la_bandeja_pide_las_alertas():
    assert '"alertas"' in TABLERO and "alertas" in VISTAS


@pytest.mark.parametrize(("vista", "campo"), CAMPOS)
def test_la_columna_que_grafica_existe_en_el_sql_de_la_vista(vista, campo):
    """Un panel que grafica una columna inexistente se ve vacío solo en producción."""
    archivo = VISTAS_SQL / f"{VISTAS[vista]}.sql"
    if not archivo.exists():       # `mercado` es una tabla de Gold, no una vista de F06
        archivo = RAIZ / "sql" / "athena" / "ddl" / f"gold_{VISTAS[vista]}.sql"
    assert archivo.exists(), f"no encuentro el esquema de {VISTAS[vista]}"
    assert re.search(rf"\b{campo}\b", archivo.read_text(encoding="utf-8")), \
        f"{campo} no está en {archivo.name}"


def test_el_navegador_no_manda_sql():
    """kpis.py arma la consulta: el cliente manda un nombre, nunca SQL (lista cerrada)."""
    for prohibido in ("SELECT", "select *", "FROM costagas", "LIMIT "):
        assert prohibido not in TABLERO, f"tablero.js trae {prohibido}"
    assert '"indicador": vista' in TABLERO or "indicador: vista" in TABLERO


def test_no_hay_direcciones_ni_claves_escritas_a_mano():
    # El namespace de SVG no es una direccion a la que se llame: es el identificador que
    # `createElementNS` exige, y la CSP no lo alcanza.
    codigo = TABLERO.replace("http://www.w3.org/2000/svg", "")
    for prohibido in ("amazonaws.com", "costagas-trujillo-lake", "AKIA", "s3://", "http://"):
        assert prohibido not in codigo, f"tablero.js trae {prohibido} escrito a mano"


def test_un_indicador_sin_dato_no_se_pinta_como_cero():
    """CLAUDE.md: no presentar ceros como mediciones cuando falte la fuente."""
    assert TABLERO.count('"sin dato"') >= 4
    assert "sin_vista" in TABLERO, "una vista no desplegada tiene que decirse"
    # `num()` es quien decide: un vacío o un `null` de Athena no son cero.
    bloque = TABLERO[TABLERO.index("function num("):TABLERO.index("function miles(")]
    assert "return null" in bloque
    assert not re.search(r"\|\|\s*0\b", bloque), "un `|| 0` convierte un dato ausente en cero"


def test_la_bandeja_no_muestra_el_hash_del_revisor_ni_su_nota():
    """La revisión es ciega: quién revisó no se publica en un tablero compartido."""
    columnas = TABLERO[TABLERO.index("COLUMNAS_ALERTA"):TABLERO.index("var datos = {}")]
    for prohibido in ("revisor_hash", "nota", "revisado_en"):
        assert f'"{prohibido}"' not in columnas, f"la bandeja muestra {prohibido}"


def test_el_tablero_se_refresca_y_la_pestana_oculta_no_gasta_consultas():
    assert "setInterval" in TABLERO
    assert "document.hidden" in TABLERO, "una pestaña oculta seguiría consultando Athena"
    assert 'id="filtro-refresco"' in PAGINA


@pytest.mark.parametrize("filtro", ["anio", "mes", "rol"])
def test_los_filtros_existen_en_la_pagina_y_se_aplican_sin_otra_consulta(filtro):
    assert f'id="filtro-{filtro}"' in PAGINA
    # Los valores salen de los datos, no están escritos en el HTML.
    assert f'$("filtro-{filtro}").value' in TABLERO or f'"filtro-{filtro}"' in TABLERO
    bloque = TABLERO[TABLERO.index("function pasa("):TABLERO.index("function valoresDe(")]
    assert f'"{filtro}" in fila' in bloque, "el filtro tiene que ignorar la vista que no lo tiene"


def test_las_dos_paginas_se_enlazan():
    """El informe v18 pide dos páginas: una carga los datos, la otra los muestra."""
    assert 'href="tablero.html"' in INDICE, "desde la carga no se llega al tablero"
    assert 'href="index.html"' in PAGINA, "desde el tablero no se llega a la carga"


def test_el_tablero_no_trae_una_libreria_de_graficos_de_otro_sitio():
    """La CSP solo admite jsDelivr para Cognito; los gráficos son SVG dibujado aquí."""
    guiones = re.findall(r'<script src="([^"]+)"', PAGINA)
    externos = [g for g in guiones if g.startswith("http")]
    assert externos == ["https://cdn.jsdelivr.net/npm/amazon-cognito-identity-js@6.3.12"
                        "/dist/amazon-cognito-identity.min.js"]
    assert "integrity=" in PAGINA, "el guion de un CDN va fijado con SRI"


# --- Meses no comparables -----------------------------------------------------------------
def test_los_kpi_de_planta_solo_usan_meses_completos():
    """Medido el 29/11/2026 en `fact_balance_planta`: 56 de 57 meses no tienen ventas
    registradas y en ellos `kpi1_neto` sale **0.995 constante**, que es 1 menos la merma
    supuesta de 0.5 % — no una perdida. El tablero mostraba ese promedio como el indicador
    principal del proyecto.

    `mes_completo` ya venia en la vista; lo que faltaba era que el panel lo usara.
    """
    texto = TABLERO
    paneles = texto[texto.index("var PANELES"):texto.index("COLUMNAS_ALERTA")]

    for panel in ('id: "kpi1"', 'id: "kpi2"'):
        bloque = paneles[paneles.index(panel):]
        bloque = bloque[:bloque.index("{ id:", 1)] if "{ id:" in bloque[1:] else bloque
        assert 'soloSi: "mes_completo"' in bloque, f"{panel} publica meses sin ventas"
        assert "porQue:" in bloque, f"{panel} debe decir por que descarta esos meses"


def test_un_panel_sin_filas_comparables_dice_cuantas_descarto():
    """«sin dato» a secas haria pensar que la consulta fallo. El panel dice cuantos meses
    habia y por que ninguno sirve."""
    texto = TABLERO

    assert "ninguno de los " in texto and "+ antes +" in texto
    assert "panel.porQue" in texto
