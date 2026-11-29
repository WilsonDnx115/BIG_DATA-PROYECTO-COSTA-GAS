#!/usr/bin/env bash
# W23: genera `portal/config.js` con las salidas del stack, sube `portal/` a su bucket e
# invalida CloudFront. Lo usan `deploy.sh` y el flujo de entrega continua
# (.github/workflows/cd.yml): sin esto, un despliegue por CD actualizaría la infraestructura
# y dejaría publicada la página vieja.
#
# Entrada por entorno:
#   STACK        nombre del stack (por omisión costagas-trujillo)
#   AWS_REGION   región (por omisión us-east-2, ADR 0011)
# Uso:  ./infra/scripts/publicar_portal.sh
#
# Costo: S3 por GB y la invalidación de CloudFront (las primeras 1 000 rutas al mes no se
# cobran; aquí se pide una sola, `/*`).
set -euo pipefail
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/../.."

STACK="${STACK:-costagas-trujillo}"
export AWS_REGION="${AWS_REGION:-us-east-2}"
export AWS_DEFAULT_REGION="$AWS_REGION"

if [[ ! -d portal ]]; then
  # La página es de Bruno (B13). Sin ella no se publica un portal inventado.
  echo ">> Sin carpeta portal/: no hay nada que publicar"
  exit 0
fi

salida() { aws cloudformation describe-stacks --stack-name "$STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }

PORTAL_BUCKET="$(salida BucketPortal)"
if [[ -z "$PORTAL_BUCKET" || "$PORTAL_BUCKET" == "None" ]]; then
  echo ">> El stack no expone BucketPortal: no se publica nada" >&2
  exit 1
fi
DISTRIBUCION="$(aws cloudfront list-distributions \
  --query "DistributionList.Items[?Comment=='Portal web costagas (solo HTTPS)'].Id" \
  --output text 2>/dev/null || true)"

echo ">> Publicando el portal (W22) en ${PORTAL_BUCKET}"
# Las URL y los identificadores salen de las salidas del stack: el portal no lleva ningún
# valor fijo en el repositorio y config.js no se versiona.
cat > portal/config.js <<CONFIG
// Generado por infra/scripts/publicar_portal.sh. No editar ni versionar.
window.COSTAGAS = {
  region: "${AWS_REGION}",
  cognito: {
    grupoUsuarios: "$(salida CognitoUserPoolId)",
    cliente: "$(salida CognitoClientId)"
  },
  // Rutas del mismo origen: CloudFront las reenvia a cada funcion y firma la peticion
  // con SigV4 (OAC, ADR 0032). Las URL de funcion no son publicas ni aparecen en el navegador.
  funciones: {
    firmar: "/api/firmar",
    estado: "/api/estado",
    kpis: "/api/kpis",
    revision: "/api/revision"
  },
  dominio: "$(salida PortalUrl)"
};
CONFIG

aws s3 sync portal/ "s3://${PORTAL_BUCKET}/" --delete --sse AES256 --only-show-errors
if [[ -n "$DISTRIBUCION" && "$DISTRIBUCION" != "None" ]]; then
  aws cloudfront create-invalidation --distribution-id "$DISTRIBUCION" \
    --paths "/*" --query 'Invalidation.Id' --output text > /dev/null
  echo ">> Portal sincronizado e invalidado en CloudFront"
else
  echo ">> Portal sincronizado (no se encontró la distribución: sin invalidar)"
fi
