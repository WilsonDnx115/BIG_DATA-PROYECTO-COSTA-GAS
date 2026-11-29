"""Seguimiento semanal del KPI 5 · confirmación documental de alertas (B13 v2; Tabla 4.10).

Consulta `costagas_gold.v_kpi_5` en Athena (solo lectura, workgroup `costagas-wg`) y escribe
`docs/evidencias/kpi5/semana_<n>.md` con las alertas revisadas, las confirmadas, el KPI 5 y su
tendencia de 12 meses, la misma ventana que la página Resumen del tablero
(`sql/athena/tablero/resumen.sql`).

Fórmula (protocolo_ciego.md, sección 7; `v_kpi_5`):
    KPI 5 = Σ confirmadas ÷ Σ (confirmadas + descartadas)
Las pendientes no entran al denominador y se informan aparte. Un mes sin revisiones da `None`
(«sin revisiones»), nunca 0 %: no se presenta un cero como medición.

Partes separadas para poder probarlas sin AWS:
    consulta(anio, mes)      el SQL, que filtra por anio para podar particiones;
    ejecutar(sql, cliente)   lo corre en Athena y devuelve filas (se simula en las pruebas);
    resumir(filas, ...)      agrega por mes: el cociente de sumas, no un promedio de porcentajes;
    formatear(...)           arma el Markdown de la evidencia;
    generar(semana, ...)     lo une todo y escribe el archivo.

Uso:
    python -m src.reportes.kpi5 --semana 48 --anio 2020 --mes 12
"""
from __future__ import annotations

import argparse
import time
from collections.abc import Iterable, Mapping
from datetime import datetime, timezone
from pathlib import Path

from src.common import config

BASE = "costagas_gold"
VISTA = "v_kpi_5"
VENTANA_MESES = 12          # la tendencia de 12 meses de la página Resumen (resumen.sql)
DESTINO = config.RAIZ_REPO / "docs" / "evidencias" / "kpi5"
ESPERA_MAXIMA_S = 60
PASO_ESPERA_S = 1.0
ESTADOS_FINALES = ("SUCCEEDED", "FAILED", "CANCELLED")


class ConsultaFallida(RuntimeError):
    """Athena no terminó la consulta: no se escribe una evidencia sin datos."""


def _indice(anio: int, mes: int) -> int:
    return anio * 12 + mes


def _desde_indice(indice: int) -> tuple[int, int]:
    anio, mes = divmod(indice - 1, 12)
    return anio, mes + 1


def ventana(anio: int, mes: int, meses: int = VENTANA_MESES) -> list[tuple[int, int]]:
    """Los `meses` meses que terminan en (anio, mes), en orden."""
    if not 1 <= int(mes) <= 12:
        raise ValueError(f"mes fuera de rango: {mes}")
    fin = _indice(int(anio), int(mes))
    return [_desde_indice(i) for i in range(fin - meses + 1, fin + 1)]


def consulta(anio: int, mes: int, meses: int = VENTANA_MESES) -> str:
    """SQL de solo lectura sobre v_kpi_5 para la ventana. Filtra por anio (poda de particiones)."""
    meses_v = ventana(anio, mes, meses)
    a_ini, m_ini = meses_v[0]
    a_fin, m_fin = meses_v[-1]
    return (
        f"SELECT anio, mes, senal, n_revisadas, n_confirmadas, n_pendientes\n"
        f"  FROM {BASE}.{VISTA}\n"
        f" WHERE anio BETWEEN {a_ini} AND {a_fin}\n"
        f"   AND anio * 12 + mes BETWEEN {_indice(a_ini, m_ini)} AND {_indice(a_fin, m_fin)}\n"
        f" ORDER BY anio, mes, senal"
    )


def _filas(resultado: Mapping) -> list[dict]:
    crudas = resultado.get("ResultSet", {}).get("Rows", [])
    if not crudas:
        return []
    columnas = [c.get("VarCharValue") for c in crudas[0].get("Data", [])]
    return [{c: d.get("VarCharValue") for c, d in zip(columnas, f.get("Data", []), strict=False)}
            for f in crudas[1:]]


def ejecutar(sql: str, cliente=None, dormir=time.sleep,
             espera_maxima: float = ESPERA_MAXIMA_S) -> tuple[list[dict], str]:
    """Corre el SQL en el workgroup del proyecto. Devuelve (filas, QueryExecutionId)."""
    if cliente is None:
        import boto3  # noqa: PLC0415
        cliente = boto3.client("athena", region_name=config.AWS_REGION)
    id_consulta = cliente.start_query_execution(
        QueryString=sql, WorkGroup=config.ATHENA_WORKGROUP,
        QueryExecutionContext={"Database": BASE})["QueryExecutionId"]
    limite = time.monotonic() + espera_maxima
    estado, motivo = "QUEUED", None
    while time.monotonic() < limite:
        ejecucion = cliente.get_query_execution(QueryExecutionId=id_consulta)["QueryExecution"]
        estado = ejecucion["Status"]["State"]
        motivo = ejecucion["Status"].get("StateChangeReason")
        if estado in ESTADOS_FINALES:
            break
        dormir(PASO_ESPERA_S)
    if estado != "SUCCEEDED":
        raise ConsultaFallida(f"{estado}: {motivo or 'sin motivo'} ({id_consulta})")
    # Solo la primera página trae la fila de encabezados; las siguientes son datos.
    respuesta = cliente.get_query_results(QueryExecutionId=id_consulta, MaxResults=1000)
    crudas = respuesta.get("ResultSet", {}).get("Rows", [])
    columnas = [c.get("VarCharValue") for c in crudas[0].get("Data", [])] if crudas else []
    filas = _filas(respuesta)
    token = respuesta.get("NextToken")
    while token:
        respuesta = cliente.get_query_results(QueryExecutionId=id_consulta, MaxResults=1000,
                                              NextToken=token)
        filas.extend({c: d.get("VarCharValue") for c, d in zip(columnas, f.get("Data", []), strict=False)}
                     for f in respuesta.get("ResultSet", {}).get("Rows", []))
        token = respuesta.get("NextToken")
    return filas, id_consulta


def _entero(valor) -> int | None:
    """Lo no convertible pasa a None y se cuenta (CLAUDE.md); nunca a 0."""
    if valor is None or valor == "":
        return None
    try:
        return int(float(valor))
    except (TypeError, ValueError):
        return None


def resumir(filas: Iterable[Mapping], anio: int, mes: int, meses: int = VENTANA_MESES) -> dict:
    """Agrega por mes las filas de v_kpi_5 (una por señal y mes) en la ventana."""
    por_mes = {m: {"revisadas": 0, "confirmadas": 0, "pendientes": 0, "con_fila": False}
               for m in ventana(anio, mes, meses)}
    descartadas_por_valor = 0
    por_senal: dict[str, dict] = {}
    for f in filas:
        clave = (_entero(f.get("anio")), _entero(f.get("mes")))
        if clave not in por_mes:
            continue
        rev, conf, pend = (_entero(f.get("n_revisadas")), _entero(f.get("n_confirmadas")),
                           _entero(f.get("n_pendientes")))
        if rev is None or conf is None:
            descartadas_por_valor += 1
            continue
        m = por_mes[clave]
        m["revisadas"] += rev
        m["confirmadas"] += conf
        m["pendientes"] += pend or 0
        m["con_fila"] = True
        if clave == (int(anio), int(mes)):
            s = por_senal.setdefault(str(f.get("senal") or "sin señal"),
                                     {"revisadas": 0, "confirmadas": 0, "pendientes": 0})
            s["revisadas"] += rev
            s["confirmadas"] += conf
            s["pendientes"] += pend or 0

    def kpi(d):
        return d["confirmadas"] / d["revisadas"] if d["revisadas"] else None

    tendencia = [{"anio": a, "mes": m, "revisadas": d["revisadas"] if d["con_fila"] else None,
                  "confirmadas": d["confirmadas"] if d["con_fila"] else None,
                  "pendientes": d["pendientes"] if d["con_fila"] else None,
                  "kpi5": kpi(d) if d["con_fila"] else None}
                 for (a, m), d in por_mes.items()]
    actual = tendencia[-1]
    for s in por_senal.values():
        s["kpi5"] = kpi(s)
    total_rev = sum(t["revisadas"] or 0 for t in tendencia)
    total_conf = sum(t["confirmadas"] or 0 for t in tendencia)
    return {"anio": int(anio), "mes": int(mes), "actual": actual, "tendencia": tendencia,
            "por_senal": dict(sorted(por_senal.items())),
            "ventana": {"revisadas": total_rev, "confirmadas": total_conf,
                        "kpi5": total_conf / total_rev if total_rev else None},
            "filas_no_convertibles": descartadas_por_valor}


def _pct(valor: float | None) -> str:
    return "sin revisiones" if valor is None else f"{valor * 100:.1f} %"


def _n(valor: int | None) -> str:
    return "sin fila" if valor is None else str(valor)


def formatear(semana: int, resumen: Mapping, sql: str, id_consulta: str,
              generado: datetime | None = None) -> str:
    generado = generado or datetime.now(timezone.utc)
    a, m = resumen["anio"], resumen["mes"]
    act = resumen["actual"]
    lineas = [
        f"# KPI 5 · semana {semana}",
        "",
        f"- **Fecha:** {generado.strftime('%Y-%m-%d %H:%M')} UTC",
        f"- **Procedencia:** consulta de Athena `{id_consulta}`, workgroup `{config.ATHENA_WORKGROUP}`, "
        f"generada por `python -m src.reportes.kpi5` (B13 v2).",
        f"- **Capa y tabla:** Gold, vista `{BASE}.{VISTA}` (última revisión de cada alerta, sin indicios).",
        f"- **Resolución:** alerta; agregado por mes de la alerta. **Ventana:** {VENTANA_MESES} meses que "
        f"terminan en {a}-{m:02d}.",
        "- **Fórmula:** KPI 5 = Σ confirmadas ÷ Σ (confirmadas + descartadas); las pendientes no entran "
        "al denominador (docs/validacion/protocolo_ciego.md, sección 7).",
        "",
        f"## Mes {a}-{m:02d}",
        "",
        "| Revisadas | Confirmadas | Pendientes | KPI 5 |",
        "|---|---|---|---|",
        f"| {_n(act['revisadas'])} | {_n(act['confirmadas'])} | {_n(act['pendientes'])} | {_pct(act['kpi5'])} |",
        "",
    ]
    if resumen["por_senal"]:
        lineas += ["### Por señal", "", "| Señal | Revisadas | Confirmadas | Pendientes | KPI 5 |",
                   "|---|---|---|---|---|"]
        for senal, s in resumen["por_senal"].items():
            lineas.append(f"| {senal} | {s['revisadas']} | {s['confirmadas']} | {s['pendientes']} | {_pct(s['kpi5'])} |")
        lineas.append("")
    lineas += [f"## Tendencia de {VENTANA_MESES} meses", "",
               "| Mes | Revisadas | Confirmadas | Pendientes | KPI 5 |", "|---|---|---|---|---|"]
    for t in resumen["tendencia"]:
        lineas.append(f"| {t['anio']}-{t['mes']:02d} | {_n(t['revisadas'])} | {_n(t['confirmadas'])} | "
                      f"{_n(t['pendientes'])} | {_pct(t['kpi5'])} |")
    v = resumen["ventana"]
    lineas += ["", f"**Ventana completa:** {v['revisadas']} revisadas, {v['confirmadas']} confirmadas, "
                   f"KPI 5 = {_pct(v['kpi5'])}.", ""]
    if resumen["filas_no_convertibles"]:
        lineas += [f"Filas con conteos no convertibles, excluidas y contadas: {resumen['filas_no_convertibles']}.", ""]
    lineas += [
        "«sin fila» = la vista no trae ese mes; «sin revisiones» = no hay alertas confirmadas ni "
        "descartadas en el mes. Ninguno de los dos es 0 %.",
        "",
        "Una alerta confirmada es una discrepancia respaldada por un segundo registro, **no un robo "
        "confirmado**. Este reporte es una medición de la corrida indicada, no una validación documental: "
        "la revisión ciega y su declaración se registran en el acta de la semana.",
        "",
        "## Consulta",
        "",
        "```sql",
        sql,
        "```",
        "",
    ]
    return "\n".join(lineas)


def generar(semana: int, anio: int, mes: int, cliente=None, destino: Path | None = None,
            ejecutor=ejecutar) -> str:
    """Consulta v_kpi_5, escribe docs/evidencias/kpi5/semana_<n>.md y devuelve el Markdown."""
    semana = int(semana)
    if not 1 <= semana <= 53:
        raise ValueError(f"semana fuera de rango: {semana}")
    sql = consulta(anio, mes)
    filas, id_consulta = ejecutor(sql, cliente)
    texto = formatear(semana, resumir(filas, anio, mes), sql, id_consulta)
    carpeta = Path(destino) if destino is not None else DESTINO
    carpeta.mkdir(parents=True, exist_ok=True)
    (carpeta / f"semana_{semana}.md").write_text(texto, encoding="utf-8")
    return texto


def main(argv: list[str] | None = None) -> None:
    p = argparse.ArgumentParser(description="Seguimiento semanal del KPI 5 (B13 v2).")
    p.add_argument("--semana", type=int, required=True, help="número de la semana de revisión (1 a 53)")
    p.add_argument("--anio", type=int, required=True, help="año del mes que se informa")
    p.add_argument("--mes", type=int, required=True, help="mes que se informa (1 a 12)")
    a = p.parse_args(argv)
    generar(a.semana, a.anio, a.mes)
    print(f"escrito {DESTINO / f'semana_{a.semana}.md'}")


if __name__ == "__main__":
    main()
