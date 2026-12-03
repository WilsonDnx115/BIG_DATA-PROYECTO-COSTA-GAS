"""Entorno del lago: los datos de la empresa o la demostracion con datos sinteticos (ADR 0034).

El pipeline es uno solo. Lo que cambia entre un entorno y otro es **donde** lee y escribe, y eso
se decide aqui, en un unico sitio, a partir de la ruta del lago:

| entorno | lago                         | base de Silver         | base de Gold         |
|---------|------------------------------|------------------------|----------------------|
| `real`  | `s3://<lago>`                | `costagas_silver`      | `costagas_gold`      |
| `demo`  | `s3://<lago>/scaletest`      | `costagas_demo_silver` | `costagas_demo_gold` |

Las bases del catalogo se derivan del lago y nunca se pasan por separado: asi no existe la
combinacion que haria dano, leer datos sinteticos y escribirlos en el Gold de la empresa.
`scaletest/` es el prefijo que `CLAUDE.md` reserva para lo sintetico, y el bucket lo borra solo a
los 3 dias.

Este modulo solo usa la biblioteca estandar: lo importan las funciones del portal, que no llevan
la capa de pandas.
"""
from __future__ import annotations

import zipfile
from pathlib import Path

REAL = "real"
DEMO = "demo"
ENTORNOS = (REAL, DEMO)

# Prefijo del lago de la demostracion dentro del bucket. Con barra final: es un prefijo de S3.
PREFIJO_DEMO = "scaletest/"

BASES_SILVER = {REAL: "costagas_silver", DEMO: "costagas_demo_silver"}
BASES_GOLD = {REAL: "costagas_gold", DEMO: "costagas_demo_gold"}

# Marca que llevan los libros sinteticos en las propiedades del archivo. La ingesta del lago de la
# empresa rechaza cualquier libro que la traiga (`es_sintetico`).
MARCA_SINTETICO = "COSTAGAS-DATOS-SINTETICOS"


def validar(entorno: str | None) -> str:
    """`real` si no se indica. Un nombre desconocido es un error, nunca un «real» silencioso."""
    valor = entorno or REAL
    if valor not in ENTORNOS:
        raise ValueError(f"entorno desconocido: {valor}. Use uno de {', '.join(ENTORNOS)}")
    return valor


def prefijo(entorno: str | None) -> str:
    """Lo que se antepone a una clave del bucket: `scaletest/` en la demostracion, nada en el real."""
    return PREFIJO_DEMO if validar(entorno) == DEMO else ""


def de_clave(clave: str) -> str:
    """Entorno al que pertenece una clave de S3."""
    return DEMO if clave.lstrip("/").startswith(PREFIJO_DEMO) else REAL


def de_lago(lake_uri: str) -> str:
    """Entorno de un `LAKE_URI`: la demostracion es el lago que termina en `/scaletest`."""
    return DEMO if lake_uri.rstrip("/").endswith("/" + PREFIJO_DEMO.rstrip("/")) else REAL


def lago(base: str, entorno: str | None) -> str:
    """`LAKE_URI` del entorno a partir del lago de la empresa."""
    raiz = base.rstrip("/")
    return f"{raiz}/{PREFIJO_DEMO.rstrip('/')}" if validar(entorno) == DEMO else raiz


def lago_de_la_empresa(lake_uri: str) -> str:
    """El lago real del que cuelga este: el mismo, o el padre si es el de la demostracion."""
    uri = lake_uri.rstrip("/")
    return uri.rsplit("/", 1)[0] if de_lago(uri) == DEMO else uri


def es_sintetico(archivo: str | Path) -> bool:
    """True si el libro `.xlsx` trae la marca de datos sinteticos en sus propiedades.

    Un `.xlsx` es un zip y la marca vive en `docProps/core.xml`, asi que se comprueba sin abrir el
    libro. Excel conserva esa propiedad al editar y guardar. Un archivo que no es un zip (los
    `.xls` de la entrega) no la trae: el generador solo escribe `.xlsx`.
    """
    try:
        with zipfile.ZipFile(archivo) as z:
            return MARCA_SINTETICO.encode("ascii") in z.read("docProps/core.xml")
    except (zipfile.BadZipFile, KeyError, OSError):
        return False
