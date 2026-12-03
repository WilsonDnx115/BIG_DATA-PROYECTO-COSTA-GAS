"""W24: una replica de la prueba de escalabilidad no puede terminar en Silver.

Las replicas llevan el codigo del diccionario en el nombre —`ABA-02 Ordenes SCOP.csv` y
demas— porque replican el formato de la entrega. **Hoy ningun contrato coincide con esos
nombres**, comprobado el 29/11/2026, asi que una replica procesada por error sale como
`sin_contrato` y no escribe nada.

Esto vigila que siga siendo cierto por una razon mejor que la casualidad: la decision la toma
la clave del objeto, que dice a que prefijo del lago pertenece el archivo, y no su nombre, que
podria coincidir manana. La regla del proyecto es que los datos sinteticos no salen de
`scaletest/`.
"""
from __future__ import annotations

import pytest

from src.silver import procesar

LAGO = "costagas-trujillo-lake-upao-g4-2026"


@pytest.mark.parametrize("key", [
    "sim/escala/x1/ABA-02 Ordenes SCOP.csv",
    "sim/escala/x100/COM-19 Lineas de venta.csv",
    "/sim/escala/x10/DIS-01 Vehiculos.csv",
])
def test_una_replica_se_reconoce_por_su_prefijo(key):
    assert procesar.es_replica_de_escala(key)


@pytest.mark.parametrize("key", [
    "landing/interno/ABA-02 Ordenes SCOP.csv",
    "bronze/interno/estructurado/scop/ABA-02 Ordenes SCOP.csv",
    "sim/_spec/escenario_b.json",
    "gold/fact_alerta/anio=2022/mes=4/parte.parquet",
])
def test_un_archivo_de_verdad_no_se_confunde_con_una_replica(key):
    """La comprobacion es por prefijo completo: `sim/` o `escala` sueltos no bastan."""
    assert not procesar.es_replica_de_escala(key)


def test_el_handler_no_escribe_cuando_la_clave_es_una_replica(monkeypatch):
    vistos = []
    monkeypatch.setattr(procesar, "procesar_archivo",
                        lambda ruta, escribir=True, lake_uri=None: vistos.append((ruta, escribir)) or [])

    evento = {"Records": [
        {"s3": {"bucket": {"name": LAGO}, "object": {"key": "sim/escala/x10/DIS-01 Vehiculos.csv"}}},
        {"s3": {"bucket": {"name": LAGO}, "object": {"key": "landing/interno/DIS-01 Vehiculos.csv"}}},
    ]}
    procesar.lambda_handler(evento, None)

    escrituras = {ruta.rsplit("/", 2)[-2]: escribir for ruta, escribir in vistos}
    assert escrituras["x10"] is False, "la replica no debe escribir en Silver"
    assert escrituras["interno"] is True, "un archivo de la entrega si se escribe"
