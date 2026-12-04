"""W22: las funciones del portal se sirven por CloudFront con OAC ([ADR 0032]).

Estas pruebas no hablan con AWS. Vigilan que las cuatro piezas del cambio digan lo mismo,
porque si una se mueve sin las otras el portal vuelve a responder 403 y eso solo se ve
desplegado, nunca en una prueba de las funciones:

* la plantilla firma el origen (OAC) y las URL dejan de ser anonimas;
* cada funcion tiene su origen y su comportamiento `/api/<funcion>`;
* el permiso de invocacion nombra a CloudFront y a esta distribucion, no a `*`;
* `deploy.sh` escribe en `config.js` la ruta del mismo origen, sin la URL de funcion;
* el token viaja en su propia cabecera, porque CloudFront reescribe `Authorization`.

[ADR 0032]: ../docs/adr/0032-funciones-del-portal-por-cloudfront-con-oac.md
"""
from __future__ import annotations

from pathlib import Path

import pytest
import yaml

from src.portal import CABECERA_TOKEN

RAIZ = Path(__file__).resolve().parents[1]
PLANTILLA = RAIZ / "infra" / "cloudformation" / "stack.yaml"
# `config.js` lo genera el script que publica el portal, que usan deploy.sh y cd.yml (W23).
PUBLICAR = RAIZ / "infra" / "scripts" / "publicar_portal.sh"
APP_JS = RAIZ / "portal" / "app.js"

FUNCIONES = ("firmar", "estado", "kpis", "revision")
RECURSOS = {"firmar": "Firmar", "estado": "Estado", "kpis": "Kpis", "revision": "Revision"}
# Politicas administradas de CloudFront: el origen firmado no admite otra combinacion.
CACHING_DISABLED = "4135ea2d-6df8-44a3-9df3-4b5a84be39ad"
ALL_VIEWER_EXCEPT_HOST = "b689b0a8-53d0-40ab-baf2-68738e2966ac"


class _Etiquetas(yaml.SafeLoader):
    """CloudFormation usa `!Sub`, `!GetAtt` y demas; aqui solo interesa la forma."""


def _etiqueta(loader, sufijo, nodo):  # noqa: ARG001
    if isinstance(nodo, yaml.ScalarNode):
        return loader.construct_scalar(nodo)
    if isinstance(nodo, yaml.SequenceNode):
        return loader.construct_sequence(nodo, deep=True)
    return loader.construct_mapping(nodo, deep=True)


_Etiquetas.add_multi_constructor("!", _etiqueta)


@pytest.fixture(scope="module")
def recursos() -> dict:
    return yaml.load(PLANTILLA.read_text(encoding="utf-8"), Loader=_Etiquetas)["Resources"]


@pytest.fixture(scope="module")
def distribucion(recursos) -> dict:
    return recursos["DistribucionPortal"]["Properties"]["DistributionConfig"]


def test_el_control_de_acceso_al_origen_firma_cada_peticion(recursos):
    oac = recursos["AccesoOrigenFunciones"]
    assert oac["Type"] == "AWS::CloudFront::OriginAccessControl"

    config = oac["Properties"]["OriginAccessControlConfig"]
    assert config["OriginAccessControlOriginType"] == "lambda"
    assert config["SigningBehavior"] == "always"
    assert config["SigningProtocol"] == "sigv4"


@pytest.mark.parametrize("funcion", FUNCIONES)
def test_cada_funcion_tiene_su_origen_firmado(distribucion, funcion):
    origen = next(o for o in distribucion["Origins"] if o["Id"] == f"fn-{funcion}")

    assert origen["OriginAccessControlId"], "un origen sin OAC se invoca sin firmar"
    assert origen["CustomOriginConfig"]["OriginProtocolPolicy"] == "https-only"
    assert "S3OriginConfig" not in origen


@pytest.mark.parametrize("funcion", FUNCIONES)
def test_cada_funcion_se_alcanza_por_una_ruta_del_mismo_origen(distribucion, funcion):
    comportamiento = next(c for c in distribucion["CacheBehaviors"]
                          if c["TargetOriginId"] == f"fn-{funcion}")

    # El `*` cubre `/api/estado` y `/api/estado/`, que es como las llama app.js.
    assert comportamiento["PathPattern"] == f"/api/{funcion}*"
    assert "POST" in comportamiento["AllowedMethods"], "las funciones se llaman con POST"
    assert comportamiento["ViewerProtocolPolicy"] == "https-only"
    # Una respuesta de KPI en cache mostraria datos viejos tras una carga nueva.
    assert comportamiento["CachePolicyId"] == CACHING_DISABLED
    # El origen firmado necesita su propio Host, no el del visitante.
    assert comportamiento["OriginRequestPolicyId"] == ALL_VIEWER_EXCEPT_HOST


@pytest.mark.parametrize("funcion", FUNCIONES)
def test_la_url_de_funcion_ya_no_es_anonima(recursos, funcion):
    url = recursos[f"UrlPortal{RECURSOS[funcion]}"]["Properties"]

    assert url["AuthType"] == "AWS_IAM", "con NONE la cuenta responde 403 (ADR 0032)"
    # Mismo origen: no hay peticion cruzada que permitir.
    assert "Cors" not in url


@pytest.mark.parametrize("funcion", FUNCIONES)
def test_solo_esta_distribucion_invoca_la_funcion(recursos, funcion):
    permiso = recursos[f"PermisoUrlPortal{RECURSOS[funcion]}"]["Properties"]

    assert permiso["Action"] == "lambda:InvokeFunctionUrl"
    assert permiso["Principal"] == "cloudfront.amazonaws.com"
    assert permiso["FunctionUrlAuthType"] == "AWS_IAM"
    assert "distribution/" in permiso["SourceArn"], "sin SourceArn cualquier distribucion entra"


def test_el_lago_acepta_la_carga_del_navegador_solo_desde_el_portal(recursos):
    """Sin CORS en el lago, S3 rechaza el PUT a la URL prefirmada (medido el 03/12/2026)."""
    reglas = recursos["Lago"]["Properties"]["CorsConfiguration"]["CorsRules"]

    assert len(reglas) == 1
    assert "DistribucionPortal.DomainName" in str(reglas[0]["AllowedOrigins"])
    assert "*" not in str(reglas[0]["AllowedOrigins"])
    assert reglas[0]["AllowedMethods"] == ["PUT"]
    # Las dos cabeceras que manda panel.js: el tipo del archivo lo pone el navegador.
    assert set(reglas[0]["AllowedHeaders"]) == {"content-type", "x-amz-server-side-encryption"}


def test_las_funciones_no_reciben_el_origen_del_portal(recursos):
    """PORTAL_ORIGEN sobra con el mismo origen y creaba una dependencia circular."""
    for funcion in ("PortalFirmar", "PortalEstado", "PortalKpis", "PortalRevision"):
        entorno = recursos[funcion]["Properties"]["Environment"]["Variables"]
        assert "PORTAL_ORIGEN" not in entorno


@pytest.mark.parametrize("funcion", FUNCIONES)
def test_el_navegador_recibe_una_ruta_relativa_y_no_la_url_de_funcion(funcion):
    publicar = PUBLICAR.read_text(encoding="utf-8")

    assert f'{funcion}: "/api/{funcion}"' in publicar
    assert f'$(salida UrlPortal{RECURSOS[funcion]})' not in publicar, \
        "la URL de funcion no se publica en config.js"


def test_el_token_viaja_en_su_propia_cabecera():
    """CloudFront reescribe `Authorization` con su firma SigV4: el token no sobrevive."""
    app = APP_JS.read_text(encoding="utf-8")

    assert CABECERA_TOKEN == "x-costagas-token"
    assert f'"{CABECERA_TOKEN.title()}": token' in app or f'"{CABECERA_TOKEN}": token' in app
    # La otra se mantiene para quien llame a la funcion directamente.
    assert 'Authorization: "Bearer " + token' in app


# --- lo medido el 28/11/2026 contra el portal desplegado ----------------------------------
# Con el OAC puesto, el 403 dejo de ser uno y paso a ser dos causas distintas, las dos
# reproducidas con curl (docs/evidencias/portal_403_medido_tras_el_oac.md):
#   1. sin cuerpo -> «requires both the lambda:InvokeFunctionUrl and lambda:InvokeFunction»
#   2. con cuerpo -> InvalidSignatureException, porque CloudFront no calcula el hash del cuerpo


@pytest.mark.parametrize("funcion", FUNCIONES)
def test_cloudfront_tiene_los_dos_permisos_de_invocacion(recursos, funcion):
    """Lambda exige los dos: con uno solo responde 403 antes de ejecutar la funcion."""
    permiso = recursos[f"PermisoInvocarPortal{RECURSOS[funcion]}"]["Properties"]

    assert permiso["Action"] == "lambda:InvokeFunction"
    assert permiso["Principal"] == "cloudfront.amazonaws.com"
    assert "distribution/" in permiso["SourceArn"]
    # `FunctionUrlAuthType` solo vale para InvokeFunctionUrl: CloudFormation rechaza la pila
    # entera si se pone aqui (medido el 28/11/2026).
    assert "FunctionUrlAuthType" not in permiso


def test_el_navegador_manda_el_hash_del_cuerpo():
    """CloudFront firma la peticion pero no calcula el hash del cuerpo: lo toma de la cabecera."""
    app = APP_JS.read_text(encoding="utf-8")

    assert 'CABECERA_HASH = "x-amz-content-sha256"' in app
    assert 'digest("SHA-256"' in app
    assert "function hashDelCuerpo" in app
    # Un GET no lleva cuerpo y no necesita la cabecera.
    assert 'typeof cuerpo !== "string"' in app


# --- El rol del portal puede usar Athena ------------------------------------------------
def _politica_del_portal(recursos: dict) -> list[dict]:
    rol = recursos["RolPortal"]["Properties"]
    for politica in rol["Policies"]:
        return politica["PolicyDocument"]["Statement"]
    raise AssertionError("RolPortal sin politica en linea")


def test_el_rol_puede_verificar_el_bucket_de_resultados_de_athena(recursos):
    """Medido el 29/11/2026 en AWS: sin `s3:GetBucketLocation` los nueve paneles del tablero
    decian «sin dato · la consulta termino en error».

    Antes de lanzar la consulta, Athena verifica el bucket de salida; sin ese permiso responde
    `InvalidRequestException: Unable to verify/create output bucket` y no ejecuta nada. El
    permiso va sobre el **bucket**, no sobre el prefijo, asi que es facil darlo por supuesto al
    conceder `athena-results/*`.
    """
    acciones = set()
    for st in _politica_del_portal(recursos):
        recursos_st = st.get("Resource")
        recursos_st = recursos_st if isinstance(recursos_st, list) else [recursos_st]
        if any("athena-results" in str(r) for r in recursos_st):
            accion = st["Action"]
            acciones.update(accion if isinstance(accion, list) else [accion])

    assert "s3:GetBucketLocation" in acciones, (
        "sin este permiso Athena responde «Unable to verify/create output bucket»")
    for multipart in ("s3:ListBucketMultipartUploads", "s3:AbortMultipartUpload"):
        assert multipart in acciones, f"Athena necesita {multipart} para un resultado grande"


def test_el_bucket_del_lago_esta_entre_los_recursos_del_permiso(recursos):
    """`s3:GetBucketLocation` y `s3:ListBucket` son acciones de bucket: un ARN con `/prefijo/*`
    no las cubre, y la politica quedaria aceptada por IAM sin servir de nada."""
    for st in _politica_del_portal(recursos):
        recursos_st = st.get("Resource")
        recursos_st = recursos_st if isinstance(recursos_st, list) else [recursos_st]
        if any("athena-results" in str(r) for r in recursos_st):
            assert any(str(r).rstrip("/").endswith("}") or "/" not in str(r).split(":::")[-1]
                       for r in recursos_st), "falta el ARN del bucket, sin prefijo"
            return
    raise AssertionError("no hay permiso sobre athena-results")
