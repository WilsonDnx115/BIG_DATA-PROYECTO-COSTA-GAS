#!/usr/bin/env bash
# Paso 2.4.3 / WP 0.2: empaqueta src/, lo sube al bucket de código y despliega el stack.
# Costo en reposo: US$ 0.00 (solo S3 por GB y las ejecuciones). Detalle por recurso en stack.yaml.
#
# Lee de .env (no versionado) o del entorno:
#   PROYECTO_SUFIJO   sufijo único del bucket (minúsculas, 3-20 caracteres)
#   COSTAGAS_CORREOS  de 1 a 4 correos separados por coma, para las alertas de AWS Budgets
#   AWS_REGION        us-east-2 (ADR 0011)        AWS_PROFILE  costagas
#   ESTADO_REGLA_GOLD ENABLED (disparo de Gold al actualizar Silver; DISABLED lo apaga)
#
# Uso (Git Bash, desde la raíz del repositorio):  ./infra/scripts/deploy.sh
#      Solo validar, sin crear nada:              ./infra/scripts/deploy.sh --validar
#      Subir el código y crear el change set, sin ejecutarlo:  ./infra/scripts/deploy.sh --revisar
#
# La plantilla pasa de 51 200 caracteres, el máximo que CloudFormation acepta en línea
# (--template-body). Por eso se valida y se despliega desde el bucket de código
# (_plantillas/stack.yaml), que es lo que hace `cloudformation deploy --s3-bucket`.
set -euo pipefail
export MSYS_NO_PATHCONV=1      # Git Bash en Windows: no convertir "/costagas/..." en una ruta de disco
cd "$(dirname "$0")/../.."          # rutas relativas: evita problemas con espacios y con Git Bash en Windows

leer_env() {                        # valor de una clave de .env, sin ejecutar el archivo
  [[ -f .env ]] && grep -E "^$1=" .env | tail -1 | cut -d= -f2- | tr -d '"\r' || true
}
SUFIJO="${SUFIJO:-$(leer_env PROYECTO_SUFIJO)}"
CORREOS="${CORREOS:-$(leer_env COSTAGAS_CORREOS)}"
export AWS_REGION="${AWS_REGION:-$(leer_env AWS_REGION)}"
export AWS_REGION="${AWS_REGION:-us-east-2}"
export AWS_DEFAULT_REGION="$AWS_REGION"
export AWS_PROFILE="${AWS_PROFILE:-costagas}"

: "${SUFIJO:?Defina PROYECTO_SUFIJO en .env (minúsculas, 3-20 caracteres)}"
: "${CORREOS:?Defina COSTAGAS_CORREOS en .env (1 a 4 correos separados por coma)}"
IFS=',' read -r C1 C2 C3 C4 _ <<< "${CORREOS// /},,,,"

STACK="costagas-trujillo"
LAGO="costagas-trujillo-lake-${SUFIJO}"
CODE_BUCKET="costagas-code-${SUFIJO}"
PLANTILLA="infra/cloudformation/stack.yaml"
BUILD=".build"

echo ">> Identidad: $(aws sts get-caller-identity --query Arn --output text) · región ${AWS_REGION}"

echo ">> Validando plantilla"
if aws s3api head-bucket --bucket "$CODE_BUCKET" 2>/dev/null; then
  aws s3 cp "$PLANTILLA" "s3://${CODE_BUCKET}/_plantillas/stack.yaml" --sse AES256 --only-show-errors
  aws cloudformation validate-template \
    --template-url "https://${CODE_BUCKET}.s3.${AWS_REGION}.amazonaws.com/_plantillas/stack.yaml" > /dev/null
else
  echo "   El bucket de código todavía no existe: se valida en el despliegue."
fi
if [[ "${1:-}" == "--validar" ]]; then echo ">> Plantilla válida. No se creó nada."; exit 0; fi

echo ">> Sal de seudonimización en Parameter Store"
if ! aws ssm get-parameter --name /costagas/seudonimo/sal > /dev/null 2>&1; then
  echo "   FALTA el parámetro /costagas/seudonimo/sal. Créelo una sola vez (SecureString, sin costo):"
  echo '   aws ssm put-parameter --name /costagas/seudonimo/sal --type SecureString --value "<texto-secreto>" --profile costagas'
  exit 1
fi

echo ">> Bucket de código ${CODE_BUCKET}"
if ! aws s3api head-bucket --bucket "$CODE_BUCKET" 2>/dev/null; then
  if [[ "$AWS_REGION" == "us-east-1" ]]; then
    aws s3api create-bucket --bucket "$CODE_BUCKET" > /dev/null
  else
    aws s3api create-bucket --bucket "$CODE_BUCKET" \
      --create-bucket-configuration "LocationConstraint=${AWS_REGION}" > /dev/null
  fi
  aws s3api put-public-access-block --bucket "$CODE_BUCKET" --public-access-block-configuration \
    BlockPublicAcls=true,IgnorePublicAcls=true,BlockPublicPolicy=true,RestrictPublicBuckets=true
fi

CODE_BUCKET="$CODE_BUCKET" BUILD="$BUILD" ./infra/scripts/empaquetar_codigo.sh

echo ">> Desplegando stack ${STACK}"
REVISAR=()
[[ "${1:-}" == "--revisar" ]] && REVISAR=(--no-execute-changeset)
aws cloudformation deploy --stack-name "$STACK" --template-file "$PLANTILLA" \
  --s3-bucket "$CODE_BUCKET" --s3-prefix _plantillas \
  --capabilities CAPABILITY_NAMED_IAM --no-fail-on-empty-changeset "${REVISAR[@]}" \
  --parameter-overrides Sufijo="$SUFIJO" Correo1="$C1" Correo2="$C2" Correo3="$C3" Correo4="$C4" \
    EstadoReglaGold="${ESTADO_REGLA_GOLD:-ENABLED}"
if [[ "${1:-}" == "--revisar" ]]; then
  echo ">> Change set creado y sin ejecutar. Revíselo y vuelva a correr el script sin --revisar."
  exit 0
fi

# Si el stack ya existia, las funciones conservan el codigo anterior hasta que se les
# apunta al zip nuevo. El mismo script que lo subio es el que las actualiza.
CODE_BUCKET="$CODE_BUCKET" ./infra/scripts/empaquetar_codigo.sh --actualizar-funciones

echo ">> Creando prefijos de las capas (2.1.2)"
for p in landing/ landing/interno/ landing/externo/ bronze/ silver/ gold/ _manifests/ \
         op/landing/ scaletest/ athena-results/ sparkui/ \
         sim/ sim/_spec/; do
  aws s3api put-object --bucket "$LAGO" --key "$p" --server-side-encryption AES256 > /dev/null
done

STACK="$STACK" ./infra/scripts/publicar_portal.sh

rm -rf "$BUILD"
echo ">> Listo. LAKE_URI=s3://${LAGO}"
