"""Las políticas versionadas de `infra/iam/` dicen lo que la cuenta necesita.

Estas pruebas no hablan con AWS: leen el JSON. Sirven para dos cosas que ya
costaron una corrida:

1. **Que un permiso que Athena exige no se pierda en una edición.** El perfil de
   gobierno no podía consultar nada (`INSUFFICIENT_PERMISSIONS: Unable to
   verify/create output bucket`, evidencia en `docs/evidencias/pruebas_sistema.md`)
   porque `s3:GetBucketLocation` y `s3:ListBucket` estaban en una sentencia con
   condición sobre `s3:prefix`. Athena verifica el destino del workgroup **sin**
   prefijo, y una condición `StringLike` sobre una clave que no viaja en la
   petición no se cumple: el permiso quedaba denegado.
2. **Que la frontera de privacidad siga en pie.** Lo que se abrió es listar
   nombres de claves, nunca leerlas: `s3:GetObject` sigue acotado a `silver/` y
   `gold/`, y listar `bronze/` o `landing/` está denegado explícitamente.
"""
from __future__ import annotations

import json
from pathlib import Path

import pytest

DIR = Path("infra/iam")
ARCHIVOS = sorted(DIR.glob("costagas-*.json"))


def politica(nombre: str) -> dict:
    return json.loads((DIR / f"{nombre}.json").read_text(encoding="utf-8"))


def acciones(st: dict) -> list[str]:
    a = st.get("Action", [])
    return [a] if isinstance(a, str) else list(a)


def recursos(st: dict) -> list[str]:
    r = st.get("Resource", [])
    return [r] if isinstance(r, str) else list(r)


def sentencias(nombre: str, accion: str, efecto: str = "Allow") -> list[dict]:
    return [s for s in politica(nombre)["Statement"]
            if s["Effect"] == efecto and accion in acciones(s)]


def test_cada_politica_es_un_json_valido_con_su_version():
    assert ARCHIVOS, "no se encontro ninguna politica en infra/iam/"
    for archivo in ARCHIVOS:
        d = json.loads(archivo.read_text(encoding="utf-8"))
        assert d["Version"] == "2012-10-17", archivo.name
        assert d["Statement"], archivo.name


# --- Lo que Athena necesita del perfil de gobierno ----------------------------

def test_la_ubicacion_del_bucket_no_depende_de_un_prefijo():
    """`GetBucketLocation` no lleva `s3:prefix`: con la condicion, se denegaba."""
    (st,) = sentencias("costagas-gobierno", "s3:GetBucketLocation")

    assert "Condition" not in st


def test_listar_el_bucket_no_depende_de_un_prefijo():
    """Athena verifica el destino del workgroup con un ListBucket sin prefijo."""
    sin_condicion = [s for s in sentencias("costagas-gobierno", "s3:ListBucket")
                     if "Condition" not in s]

    assert sin_condicion, "sin esto, el workgroup responde INSUFFICIENT_PERMISSIONS"


def test_el_resultado_de_la_consulta_se_puede_escribir():
    (st,) = sentencias("costagas-gobierno", "s3:PutObject")

    assert all(r.endswith("/athena-results/*") for r in recursos(st))
    assert "s3:AbortMultipartUpload" in acciones(st)


def test_el_perfil_de_gobierno_puede_lanzar_y_leer_una_consulta():
    (st,) = sentencias("costagas-gobierno", "athena:StartQueryExecution")

    assert "athena:GetQueryResults" in acciones(st)
    assert all("workgroup/costagas-wg" in r for r in recursos(st))


# --- La frontera de privacidad ------------------------------------------------

@pytest.mark.parametrize("perfil", ["costagas-gobierno", "costagas-analitica"])
def test_ningun_perfil_de_lectura_puede_leer_bronze(perfil):
    """Es la regla de CLAUDE.md: bronze es del rol de ingenieria y de nadie mas."""
    for st in sentencias(perfil, "s3:GetObject"):
        for r in recursos(st):
            assert "/bronze/" not in r and not r.endswith("lake-*/*"), r


def test_listar_lo_crudo_esta_denegado_explicitamente():
    """Abrir el listado del bucket no abre los nombres de la entrega cruda."""
    (deny,) = sentencias("costagas-gobierno", "s3:ListBucket", efecto="Deny")
    prefijos = deny["Condition"]["StringLike"]["s3:prefix"]

    assert set(prefijos) == {"bronze/*", "landing/*"}


def test_el_perfil_de_gobierno_no_escribe_en_el_lago():
    """Quien valida y documenta puede verlo todo y no puede modificar nada."""
    for st in politica("costagas-gobierno")["Statement"]:
        if st["Effect"] != "Allow":
            continue
        for accion in acciones(st):
            if accion in ("s3:PutObject", "s3:AbortMultipartUpload",
                          "s3:ListMultipartUploadParts"):
                assert all("/athena-results/" in r for r in recursos(st)), st.get("Sid")
                continue
            assert not accion.startswith(("s3:Delete", "s3:PutObjectAcl")), st.get("Sid")


def test_la_base_deja_la_gestion_de_politicas_al_titular():
    """Por eso un cambio en estos archivos no lo puede aplicar el equipo."""
    (deny,) = [s for s in politica("costagas-base")["Statement"]
               if s.get("Sid") == "SoloElTitularGestionaIdentidades"]

    assert {"iam:CreatePolicyVersion", "iam:SetDefaultPolicyVersion"} <= set(acciones(deny))
