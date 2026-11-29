from pathlib import Path
import re


CONSULTAS = Path(__file__).resolve().parents[1] / "sql" / "athena" / "analisis"


def _sql_sin_comentarios(ruta: Path) -> str:
    texto = ruta.read_text(encoding="utf-8")
    return re.sub(r"--[^\n]*", "", texto).lower()


def test_consultas_del_detector_filtran_particiones_y_no_exponen_identificadores():
    archivos = sorted(CONSULTAS.glob("detector_*.sql"))
    placas = CONSULTAS / "placas_formato_antiguo.sql"
    if placas.exists():
        archivos.append(placas)
    assert archivos, "debe existir al menos una consulta de evidencia del detector"

    for ruta in archivos:
        sql = _sql_sin_comentarios(ruta)
        assert not re.search(r"\bselect\s+\*", sql), ruta.name
        assert re.search(r"\banio\b", sql), ruta.name
        assert re.search(r"\bmes\b", sql), ruta.name
        assert re.search(r"\bwhere\b", sql), ruta.name
        assert not re.search(
            r"\bgroup\s+by\b[^;]*\b(placa_norm|ruc|documento|card_code|codigo_scop)\b",
            sql,
        ), ruta.name

