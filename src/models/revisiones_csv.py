"""Puente entre el formulario del portal y `evaluacion_base`: `revision_alerta` -> CSV.

El formulario escribe en `costagas_gold.revision_alerta` con el esquema de su
DDL (`id_alerta, estado, causa, nivel_evidencia, evidencia_ref, nota,
revisor_hash, revisado_en`), y `evaluacion_base --revisiones` espera otro:
`id_alerta, confirmada, revisor_id, evidencia_ref`. Sin esta conversion no hay
forma de cargar lo revisado en el portal, y era lo que faltaba el 29/11/2026.

Dos traducciones, ninguna de ellas una interpretacion nuestra:

* `estado` -> `confirmada`: 'confirmada' es True, 'descartada' es False y
  'sin_concluir' queda **nulo**, porque `_revisiones` cuenta como terminadas
  solo las que traen `confirmada` no nula; una alerta sin segundo registro no
  es un descarte.
* `revisor_hash` -> `revisor_id`: se pasa el hash tal cual. El nombre no esta
  en la tabla a proposito (ADR 0019) y no se reconstruye aqui.

Solo entra la ultima revision de cada alerta, igual que hace `v_alerta`: la
tabla es de solo inserciones y una correccion es una fila nueva.
"""
from __future__ import annotations

from pathlib import Path

import pandas as pd

CONFIRMADA = {"confirmada": True, "descartada": False, "sin_concluir": None}
ENTRADA = ("id_alerta", "estado", "evidencia_ref", "revisor_hash", "revisado_en")
SALIDA = ["id_alerta", "confirmada", "revisor_id", "evidencia_ref"]


def convertir(revisiones: pd.DataFrame) -> pd.DataFrame:
    """Ultima revision por alerta, con las cuatro columnas que pide el modulo."""
    faltan = [c for c in ENTRADA if c not in revisiones.columns]
    if faltan:
        raise ValueError(f"revision_alerta sin columnas: {', '.join(faltan)}")
    if revisiones.empty:
        return pd.DataFrame(columns=SALIDA)

    estados = revisiones.estado.astype(str).str.strip().str.casefold()
    if not estados.isin(CONFIRMADA).all():
        malos = sorted(set(estados) - set(CONFIRMADA))
        raise ValueError(f"estado no previsto en revision_alerta: {', '.join(malos)}")

    df = revisiones.assign(estado=estados)
    fecha = pd.to_datetime(df.revisado_en, errors="coerce", utc=True)
    if fecha.isna().any():
        raise ValueError("revisado_en no convertible: la ultima revision no se puede elegir")
    ultima = (df.assign(_fecha=fecha)
                .sort_values(["id_alerta", "_fecha"], kind="stable")
                .drop_duplicates("id_alerta", keep="last"))

    salida = pd.DataFrame({
        "id_alerta": ultima.id_alerta.astype(str).str.strip(),
        "confirmada": ultima.estado.map(CONFIRMADA),
        "revisor_id": ultima.revisor_hash.astype(str).str.strip(),
        "evidencia_ref": ultima.evidencia_ref.fillna("").astype(str).str.strip(),
    }).reset_index(drop=True)
    return salida[SALIDA]


def escribir(revisiones: pd.DataFrame, destino: Path) -> Path:
    """Deja el CSV que `evaluacion_base --revisiones` sabe leer."""
    salida = convertir(revisiones)
    destino.parent.mkdir(parents=True, exist_ok=True)
    salida.to_csv(destino, index=False)
    return destino
