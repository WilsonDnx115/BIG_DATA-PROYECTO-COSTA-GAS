"""W22: las URL de funcion del portal se pueden invocar de verdad.

Esta prueba existe por un fallo medido, no por simetria. El 28/11/2026 el portal
publicado mostraba «error 403» en todas sus tarjetas y la URL de `estado`
respondia, sin llegar nunca al codigo de la funcion:

    403 Forbidden · AccessDeniedException
    "Invoking a Function URL requires both the lambda:InvokeFunctionUrl and
     lambda:InvokeFunction permissions."

La plantilla declaraba solo `lambda:InvokeFunctionUrl`. Como el error lo
devuelve Lambda antes de ejecutar nada, no aparece en los registros de la
funcion ni en ninguna prueba del codigo del portal: solo se ve desde afuera.

Lo que se vigila aqui:

1. cada funcion del portal tiene **las dos** acciones, cada una con la condicion
   `FunctionUrlAuthType: NONE`, que es lo que acota el permiso a la URL;
2. ningun permiso con `Principal: "*"` se queda sin esa condicion, porque eso si
   abriria la funcion a cualquiera que la invoque por la API.

La autorizacion real sigue siendo el token de Cognito que verifica
`src/controles/jwt.py`: estos permisos solo dejan que la peticion llegue hasta
ahi.
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

PLANTILLA = Path("infra/cloudformation/stack.yaml")
FUNCIONES = ("PortalFirmar", "PortalEstado", "PortalKpis", "PortalRevision")
ACCIONES = {"lambda:InvokeFunctionUrl", "lambda:InvokeFunction"}


class _Etiquetas(yaml.SafeLoader):
    """CloudFormation usa `!Ref` y `!Sub`; aqui solo interesa la forma."""


def _etiqueta(loader, sufijo, nodo):
    if isinstance(nodo, yaml.ScalarNode):
        return loader.construct_scalar(nodo)
    if isinstance(nodo, yaml.SequenceNode):
        return loader.construct_sequence(nodo)
    return loader.construct_mapping(nodo)


_Etiquetas.add_multi_constructor("!", _etiqueta)


@pytest.fixture(scope="module")
def recursos() -> dict:
    return yaml.load(PLANTILLA.read_text(encoding="utf-8"), Loader=_Etiquetas)["Resources"]


def permisos(recursos: dict) -> list[dict]:
    return [r["Properties"] for r in recursos.values()
            if r["Type"] == "AWS::Lambda::Permission"]


@pytest.mark.parametrize("funcion", FUNCIONES)
def test_cada_url_del_portal_tiene_las_dos_acciones(recursos, funcion):
    """Con una sola accion, la URL responde 403 y el codigo no llega a correr."""
    suyas = {p["Action"] for p in permisos(recursos)
             if p.get("FunctionName") == funcion}

    assert ACCIONES <= suyas, f"a {funcion} le falta {ACCIONES - suyas}"


@pytest.mark.parametrize("funcion", FUNCIONES)
def test_los_permisos_del_portal_se_acotan_a_la_url(recursos, funcion):
    """`Principal: "*"` sin la condicion abriria la funcion a toda la API."""
    for p in permisos(recursos):
        if p.get("FunctionName") != funcion:
            continue
        assert p.get("Principal") == "*", p
        assert p.get("FunctionUrlAuthType") == "NONE", p


def test_ningun_permiso_publico_queda_sin_condicion(recursos):
    """Vale para toda la plantilla, no solo para el portal."""
    abiertos = [p for p in permisos(recursos)
                if p.get("Principal") == "*" and "FunctionUrlAuthType" not in p]

    assert not abiertos, abiertos


def test_las_cuatro_funciones_del_portal_tienen_url(recursos):
    # El destino llega como `!GetAtt PortalEstado.Arn`, del que interesa el recurso.
    conectadas = {r["Properties"]["TargetFunctionArn"].split(".")[0]
                  for r in recursos.values() if r["Type"] == "AWS::Lambda::Url"}

    assert set(FUNCIONES) <= conectadas
