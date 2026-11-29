#!/usr/bin/env bash
# Paso 2.4.3 / WP 0.2: empaqueta src/, lo sube al bucket de código y despliega el stack.
# Costo en reposo: US$ 0.00 (solo S3 por GB y las ejecuciones). Detalle por recurso en stack.yaml.
#
# Lee de .env (no versionado) o del entorno:
#   PROYECTO_SUFIJO   sufijo único del bucket (minúsculas, 3-20 caracteres)
#   COSTAGAS_CORREOS  de 1 a 4 correos separados por coma, para las alertas de AWS Budgets
#   AWS_REGION        us-east-2 (ADR 0011)        AWS_PROFILE  costagas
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

echo ">> Empaquetando src/, contracts/ y dependencias (sin datos ni credenciales)"
rm -rf "$BUILD" && mkdir -p "$BUILD/pkg"
python -m pip install --quiet --no-compile --target "$BUILD/pkg" openpyxl xlrd pyyaml
python - <<'PY'
import pathlib
import zipfile

build = pathlib.Path(".build")
with zipfile.ZipFile(build / "costagas_src.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(pathlib.Path("src").rglob("*.py")):
        z.write(f, f.as_posix())
    for f in sorted(pathlib.Path("contracts").glob("*.yaml")):      # los contratos viajan con el código
        z.write(f, f.as_posix())
    for f in sorted(pathlib.Path("src").rglob("*.yaml")):
        z.write(f, f.as_posix())
    pkg = build / "pkg"
    for f in sorted(pkg.rglob("*")):
        if f.is_file() and "__pycache__" not in f.parts and not f.parent.name.endswith(".dist-info"):
            z.write(f, f.relative_to(pkg).as_posix())
PY
aws s3 cp "$BUILD/costagas_src.zip" "s3://${CODE_BUCKET}/_code/costagas_src.zip" --sse AES256 --only-show-errors
# El script del trabajo de Gold es `gold_job.py` (WR07): un solo script con sus
# tres modos. `conciliacion.py` sigue viajando dentro del zip porque las
# evidencias de planes fisicos lo importan, pero ya no es el punto de entrada.
aws s3 cp src/glue/gold_job.py "s3://${CODE_BUCKET}/_code/glue_gold_job.py" --sse AES256 --only-show-errors
aws s3 cp src/glue/externos_job.py "s3://${CODE_BUCKET}/_code/glue_externos.py" --sse AES256 --only-show-errors

echo ">> Desplegando stack ${STACK}"
REVISAR=()
[[ "${1:-}" == "--revisar" ]] && REVISAR=(--no-execute-changeset)
aws cloudformation deploy --stack-name "$STACK" --template-file "$PLANTILLA" \
  --s3-bucket "$CODE_BUCKET" --s3-prefix _plantillas \
  --capabilities CAPABILITY_NAMED_IAM --no-fail-on-empty-changeset "${REVISAR[@]}" \
  --parameter-overrides Sufijo="$SUFIJO" Correo1="$C1" Correo2="$C2" Correo3="$C3" Correo4="$C4"
if [[ "${1:-}" == "--revisar" ]]; then
  echo ">> Change set creado y sin ejecutar. Revíselo y vuelva a correr el script sin --revisar."
  exit 0
fi

# Si el stack ya existia, actualizar el codigo de las Lambdas
for f in costagas-bronze-to-silver costagas-ingesta \
         costagas-extractor-bcrp costagas-extractor-facilito \
         costagas-extractor-youtube costagas-extractor-gdelt \
         costagas-extractor-resoluciones \
         costagas-portal-firmar costagas-portal-estado \
         costagas-portal-kpis costagas-portal-revision \
         costagas-validacion-detector; do
  aws lambda update-function-code --function-name "$f" \
    --s3-bucket "$CODE_BUCKET" --s3-key _code/costagas_src.zip > /dev/null
done

echo ">> Creando prefijos de las capas (2.1.2)"
for p in landing/ landing/interno/ landing/externo/ bronze/ silver/ gold/ _manifests/ \
         op/landing/ scaletest/ athena-results/ sparkui/ \
         sim/ sim/_spec/; do
  aws s3api put-object --bucket "$LAGO" --key "$p" --server-side-encryption AES256 > /dev/null
done

echo ">> Publicando el portal (W22)"
# Las URL y los identificadores salen de las salidas del stack: el portal no
# lleva ningún valor fijo en el repositorio y config.js no se versiona.
salida() { aws cloudformation describe-stacks --stack-name "$STACK" \
  --query "Stacks[0].Outputs[?OutputKey=='$1'].OutputValue" --output text; }

PORTAL_BUCKET="$(salida BucketPortal)"
DISTRIBUCION="$(aws cloudfront list-distributions \
  --query "DistributionList.Items[?Comment=='Portal web costagas (solo HTTPS)'].Id" \
  --output text 2>/dev/null || true)"

if [[ -d portal ]]; then
  cat > portal/config.js <<CONFIG
// Generado por infra/scripts/deploy.sh. No editar ni versionar.
window.COSTAGAS = {
  region: "${AWS_REGION}",
  cognito: {
    grupoUsuarios: "$(salida CognitoUserPoolId)",
    cliente: "$(salida CognitoClientId)"
  },
  // Rutas del mismo origen: CloudFront las reenvia a cada funcion y firma la peticion
  // con SigV4 (OAC). Las URL de funcion ya no son publicas ni aparecen en el navegador.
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
  fi
else
  # La página es de Bruno (B13). Sin ella, las funciones quedan desplegadas y
  # el bucket vacío: no se publica un portal inventado.
  echo ">> Sin carpeta portal/: solo se desplegaron las funciones (B13 pendiente)"
fi

rm -rf "$BUILD"
echo ">> Listo. LAKE_URI=s3://${LAGO}"
