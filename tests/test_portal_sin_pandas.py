"""Las Lambdas del portal no pueden arrastrar pandas al importarse.

Medido el 29/11/2026 (UTC) contra AWS: `costagas-portal-firmar` respondia **502** con
`Runtime.ImportModuleError: No module named 'pandas'`. La funcion solo queria la lista de
extensiones de `contracts/_archivos.yaml`, pero la importaba desde `src.ingest.entrega`, que
encadena `internos` → `manifest` → `lake_io` → pandas. Esas cuatro funciones no llevan la capa
de «AWS SDK for pandas»: la de ingesta si.

Un import pesado anadido por descuido no rompe ninguna prueba local —aqui pandas esta
instalado— y solo se ve como un 502 en produccion. Por eso se mide en un proceso aparte.
"""
from __future__ import annotations

import subprocess
import sys

import pytest

MODULOS = ["src.portal.firmar", "src.portal.estado", "src.portal.kpis", "src.portal.revision"]
PESADOS = ("pandas", "pyarrow", "awswrangler", "numpy", "pyspark")


def _cargados(preludio: str) -> list[str]:
    salto = chr(10)
    guion = (preludio + salto + 'import sys' + salto
             + f"print(' '.join(p for p in {PESADOS!r} if p in sys.modules))")
    return subprocess.run([sys.executable, "-c", guion], capture_output=True, text=True,
                          check=True).stdout.split()


_BASE = set(_cargados("pass"))


@pytest.mark.parametrize("modulo", MODULOS)
def test_la_funcion_no_importa_dependencias_pesadas(modulo):
    # Este entorno precarga numpy al arrancar el interprete, asi que se mide la **diferencia**:
    # lo que carga el modulo, no lo que ya estaba ahi.
    cargados = set(_cargados(f"import importlib; importlib.import_module({modulo!r})")) - _BASE
    assert not cargados, f"{modulo} arrastra {', '.join(sorted(cargados))}; la Lambda no lleva esa capa"


def test_las_reglas_de_archivos_se_declaran_una_sola_vez():
    """`src.ingest.entrega` reexporta las de `src.common.archivos`, no las define otra vez."""
    from src.common import archivos
    from src.ingest import entrega

    assert entrega._reglas is archivos.reglas
    assert entrega.MAPA is archivos.MAPA
