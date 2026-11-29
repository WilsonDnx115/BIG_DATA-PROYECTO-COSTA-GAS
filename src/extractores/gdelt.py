"""Eventos de GDELT de 2020, carga historica (W20, informe seccion 3.5).

GDELT publica un archivo cada 15 minutos: unos 35 000 zip al ano, de pocos
kilobytes cada uno. Leidos tal cual generan un mapper por archivo y el arranque
de cada tarea supera al trabajo util (Tabla 3.10, «Bloques de ~128 MB»). Por eso
este extractor no guarda los zip: los descomprime y concatena en bloques gzip de
~128 MB, que es el tamano de bloque de referencia del proyecto
(`config.TAMANO_OBJETIVO_MB`).

El zip original se descarta en memoria y no se versiona: la regla del proyecto
es comprimir GDELT y borrarlo despues del filtrado. Lo que queda en el lago son
los bloques `.csv.gz`, que es lo que lee el job de externos (W21).
"""
from __future__ import annotations

import gzip
import io
import zipfile
from datetime import date

from src.common import config
from src.extractores import RespuestaInvalida, escribir, pedir

BASE = "http://data.gdeltproject.org/gdeltv2"
LISTA_MAESTRA = f"{BASE}/masterfilelist.txt"
FUENTE = "gdelt"
TIPO = "export"
BYTES_POR_BLOQUE = config.TAMANO_OBJETIVO_MB * 1024 * 1024


def urls_del_anio(anio: int, lista: str, tipo: str = TIPO) -> list[str]:
    """Las URL del ano pedido, sacadas de la lista maestra (una por linea)."""
    marca = f"/{anio}"
    urls = []
    for linea in lista.splitlines():
        partes = linea.split()
        if len(partes) == 3 and partes[2].endswith(f".{tipo}.CSV.zip"):
            nombre = partes[2].rsplit("/", 1)[-1]
            if nombre.startswith(str(anio)) or marca in partes[2]:
                urls.append(partes[2])
    if not urls:
        raise RespuestaInvalida(f"la lista maestra no trae archivos {tipo} de {anio}")
    return urls


def descomprimir(contenido: bytes) -> bytes:
    """Saca el unico CSV del zip. El zip no se guarda en ningun momento."""
    with zipfile.ZipFile(io.BytesIO(contenido)) as z:
        nombres = z.namelist()
        if len(nombres) != 1:
            raise RespuestaInvalida(f"se esperaba un CSV por zip, llegaron {nombres}")
        return z.read(nombres[0])


def _guardar_bloque(partes: list[bytes], anio: int, numero: int, mes: int | None = None) -> str:
    bloque = gzip.compress(b"".join(partes), compresslevel=6)
    sufijo = f"{mes:02d}-" if mes else ""
    nombre = f"anio={anio}/{TIPO}-{sufijo}{numero:04d}.csv.gz"
    return escribir(bloque, FUENTE, nombre, date(anio, 1, 1))


def urls_del_mes(urls: list[str], anio: int, mes: int) -> list[str]:
    """Las URL de un mes: el nombre del archivo empieza con AAAAMM."""
    prefijo = f"{anio}{mes:02d}"
    return [u for u in urls if u.rsplit("/", 1)[-1].startswith(prefijo)]


AUSENTES: list[str] = []


def _bajar(url: str) -> bytes:
    """El CSV de un zip; si GDELT ya no lo sirve (404) devuelve vacío y lo anota en AUSENTES."""
    from urllib.error import HTTPError  # noqa: PLC0415

    try:
        return descomprimir(pedir(url))
    except HTTPError as e:
        if e.code != 404:
            raise
        AUSENTES.append(url)
        return b""


def _descargar(urls: list[str], hilos: int):
    """CSV descomprimidos en el mismo orden de `urls`; con hilos > 1 baja varios a la vez."""
    if hilos <= 1:
        for u in urls:
            yield _bajar(u)
        return
    from concurrent.futures import ThreadPoolExecutor  # noqa: PLC0415

    with ThreadPoolExecutor(max_workers=hilos) as ex:
        yield from ex.map(_bajar, urls)


def cargar_anio(anio: int, limite: int | None = None,
                bytes_por_bloque: int = BYTES_POR_BLOQUE, mes: int | None = None,
                hilos: int = 1, medir: bool = False) -> list[str]:
    """Baja el ano (o un mes) y lo deja en bloques gzip de ~128 MB.

    Con `medir=True` no escribe nada: descarga y descomprime en orden e imprime el avance
    cada 500 archivos. Sirve para medir hasta donde llega una sola funcion antes de su
    tiempo maximo (Tabla 3.11, fila de GDELT en Lambda).
    """
    import time  # noqa: PLC0415

    AUSENTES.clear()
    urls = urls_del_anio(anio, pedir(LISTA_MAESTRA).decode("utf-8", "replace"))
    if mes:
        urls = urls_del_mes(urls, anio, mes)
    if limite:
        urls = urls[:limite]
    inicio = time.perf_counter()
    partes: list[bytes] = []
    acumulado = total = 0
    escritas: list[str] = []
    for i, csv in enumerate(_descargar(urls, hilos), start=1):
        total += len(csv)
        if medir:
            if i % 500 == 0 or i == len(urls):
                print(f"[gdelt] {i}/{len(urls)} archivos, {total / 1e6:.1f} MB sin comprimir, "
                      f"{time.perf_counter() - inicio:.1f} s")
            continue
        partes.append(csv)
        acumulado += len(csv)
        if acumulado >= bytes_por_bloque:
            escritas.append(_guardar_bloque(partes, anio, len(escritas) + 1, mes))
            partes, acumulado = [], 0
    if partes:                                   # la cola, aunque no llegue al bloque
        escritas.append(_guardar_bloque(partes, anio, len(escritas) + 1, mes))
    print(f"[gdelt] {len(urls)} archivos, {total / 1e6:.1f} MB sin comprimir, "
          f"{len(escritas)} bloques, {time.perf_counter() - inicio:.1f} s, "
          f"{len(AUSENTES)} ausentes (404): {AUSENTES[:5]}")
    return escritas


def lambda_handler(event: dict | None = None, context=None) -> dict:  # noqa: ARG001
    """Carga historica: se invoca a mano por ano o por mes, no tiene programa.

    Evento: {"anio": 2020, "mes": 5, "hilos": 16} carga un mes; {"anio": 2020, "medir": true}
    recorre el ano completo sin escribir, para medir el limite de una sola funcion.
    """
    evento = event or {}
    anio = int(evento.get("anio", config.ANIO_PILOTO))
    limite = evento.get("limite")
    mes = int(evento["mes"]) if evento.get("mes") else None
    rutas_escritas = cargar_anio(anio, int(limite) if limite else None, mes=mes,
                                 hilos=int(evento.get("hilos", 1)),
                                 medir=bool(evento.get("medir", False)))
    return {"fuente": FUENTE, "anio": anio, "mes": mes, "bloques": len(rutas_escritas),
            "rutas": rutas_escritas}
