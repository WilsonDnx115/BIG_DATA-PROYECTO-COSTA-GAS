"""Las reglas de `contracts/_archivos.yaml`, sin arrastrar el resto de la ingesta.

Vivian en `src.ingest.entrega`, que para leer un YAML de dos claves importa
`internos` → `manifest` → `lake_io` → **pandas**. La Lambda `costagas-portal-firmar`
solo necesita la lista de extensiones admitidas y no lleva la capa de pandas: medido
el 29/11/2026 en UTC, respondia 502 con `Runtime.ImportModuleError: No module named
'pandas'`.

Sigue habiendo **una sola** definicion: `src.ingest.entrega` importa estas de aqui.
"""
from __future__ import annotations

import yaml

from src.common import config

MAPA = config.RAIZ_REPO / "contracts" / "_archivos.yaml"


def reglas() -> dict:
    """El contrato de archivos de la entrega, tal cual esta escrito."""
    return yaml.safe_load(MAPA.read_text(encoding="utf-8"))


def extensiones() -> tuple[str, ...]:
    """Las extensiones que admite la entrega; no hay otra lista en ninguna parte."""
    return tuple(reglas().get("extensiones", ()))
