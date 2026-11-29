"""W23: el despliegue continuo publica las tres cosas, no solo la plantilla.

El stack describe la infraestructura. Si el flujo se quedara en ejecutar el change set, las
funciones seguirian corriendo el codigo del commit anterior y el portal publicado seguiria
siendo el viejo, y eso no se nota hasta abrir la pagina. Estas pruebas no hablan con AWS ni
con GitHub: amarran `cd.yml`, los dos scripts compartidos y la plantilla.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest
import yaml

RAIZ = Path(__file__).resolve().parents[1]
CD = RAIZ / ".github" / "workflows" / "cd.yml"
DEPLOY = RAIZ / "infra" / "scripts" / "deploy.sh"
EMPAQUETAR = RAIZ / "infra" / "scripts" / "empaquetar_codigo.sh"
PORTAL = RAIZ / "infra" / "scripts" / "publicar_portal.sh"
PLANTILLA = RAIZ / "infra" / "cloudformation" / "stack.yaml"

TEXTO_CD = CD.read_text(encoding="utf-8")
TEXTO_DEPLOY = DEPLOY.read_text(encoding="utf-8")
TEXTO_EMPAQUETAR = EMPAQUETAR.read_text(encoding="utf-8")


@pytest.fixture(scope="module")
def flujo() -> dict:
    return yaml.safe_load(TEXTO_CD)


@pytest.fixture(scope="module")
def pasos(flujo) -> list[dict]:
    return flujo["jobs"]["publicar"]["steps"]


def nombres(pasos) -> list[str]:
    return [p.get("name") or p.get("uses", "") for p in pasos]


def test_el_flujo_corre_cuando_cambia_el_portal(flujo):
    """Un commit que solo toca portal/ tiene que llegar a publicarse."""
    rutas = flujo[True]["push"]["paths"]       # `on:` lo lee PyYAML como True
    for ruta in ("infra/**", "src/**", "portal/**", "contracts/**"):
        assert ruta in rutas


def test_publicar_espera_la_aprobacion_del_titular(flujo):
    assert flujo["jobs"]["publicar"]["environment"] == "produccion"
    assert flujo["jobs"]["publicar"]["needs"] == "plan"


def test_publicar_no_arranca_sin_rol_de_despliegue(flujo):
    """Sin el secreto del rol, el change set no se crea y no hay nada que publicar."""
    assert "needs.plan.outputs.cambios != ''" in flujo["jobs"]["publicar"]["if"]


def test_publica_el_codigo_las_funciones_y_el_portal(pasos):
    corridos = " ".join(p.get("run", "") for p in pasos)
    assert "empaquetar_codigo.sh" in corridos, "el codigo nuevo no llegaria al bucket"
    assert "--actualizar-funciones" in corridos, "las Lambdas seguirian con el codigo viejo"
    assert "publicar_portal.sh" in corridos, "el portal publicado seguiria siendo el viejo"


def test_el_orden_importa(pasos):
    """El zip va antes del change set (funcion nueva) y la actualizacion despues (la vieja)."""
    orden = nombres(pasos)
    assert orden.index("Subir el codigo") < orden.index("Ejecutar el change set")
    assert orden.index("Ejecutar el change set") < orden.index("Actualizar el codigo de las funciones")


def test_se_publica_aunque_la_plantilla_no_cambie(pasos):
    """Un commit puede tocar src/ o portal/ sin tocar la plantilla."""
    por_nombre = dict(zip(nombres(pasos), pasos, strict=True))
    assert "if" in por_nombre["Ejecutar el change set"], \
        "ejecutar un change set que no existe falla"
    for paso in ("Subir el codigo", "Actualizar el codigo de las funciones", "Publicar el portal"):
        assert "if" not in por_nombre[paso], f"{paso} tiene que correr igual"


def test_el_flujo_y_deploy_usan_los_mismos_scripts():
    """Dos listas de lo que viaja a AWS se separan sin que nadie lo note (CLAUDE.md)."""
    for script in ("empaquetar_codigo.sh", "publicar_portal.sh"):
        assert script in TEXTO_DEPLOY, f"deploy.sh dejo de usar {script}"
        assert script in TEXTO_CD, f"cd.yml dejo de usar {script}"
    # Lo que se subia a mano ya no esta duplicado en deploy.sh.
    assert "aws lambda update-function-code" not in TEXTO_DEPLOY
    assert "aws s3 sync portal/" not in TEXTO_DEPLOY


def test_la_lista_de_funciones_es_la_de_la_plantilla():
    """Una funcion agregada al stack que no este en la lista se queda con el codigo viejo."""
    bloque = TEXTO_EMPAQUETAR[TEXTO_EMPAQUETAR.index("FUNCIONES=("):]
    bloque = bloque[:bloque.index(")")]
    en_script = set(re.findall(r"costagas-[\w-]+", bloque))
    en_plantilla = set(re.findall(r"FunctionName: (costagas-[\w-]+)",
                                  PLANTILLA.read_text(encoding="utf-8")))

    assert en_script == en_plantilla, (
        f"solo en el script: {sorted(en_script - en_plantilla)}; "
        f"solo en la plantilla: {sorted(en_plantilla - en_script)}")


def test_el_portal_se_publica_con_cifrado_y_se_invalida():
    texto = PORTAL.read_text(encoding="utf-8")
    assert "--sse AES256" in texto, "el bucket exige cifrado"
    assert "create-invalidation" in texto, "sin invalidar, CloudFront sigue sirviendo la vieja"
    assert "config.js" in texto and "No editar ni versionar" in texto


def test_config_js_no_se_versiona():
    """Lleva los identificadores de Cognito del despliegue: lo genera el script, no el repo."""
    ignorados = (RAIZ / ".gitignore").read_text(encoding="utf-8")
    assert "config.js" in ignorados
