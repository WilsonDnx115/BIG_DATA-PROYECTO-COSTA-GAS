#!/usr/bin/env bash
# W23: empaqueta src/ y contracts/, los sube al bucket de código y, si se pide, actualiza el
# código de las funciones. Lo usan `deploy.sh` (desde la máquina de quien despliega) y el
# flujo de entrega continua (.github/workflows/cd.yml): **un solo sitio** que decide qué
# viaja a AWS, para que un despliegue por CD no deje el código viejo en las Lambdas.
#
# Entrada por entorno:
#   CODE_BUCKET   bucket de código (obligatorio)
#   BUILD         carpeta temporal (por omisión .build)
# Dos modos, porque el orden importa: el zip se sube **antes** de desplegar el stack (para que
# una funcion nueva nazca con el codigo de este commit) y las funciones se actualizan **despues**
# (para que una que ya existia deje de correr el codigo viejo).
#   sin argumentos            empaqueta y sube el zip y los scripts de Glue
#   --actualizar-funciones    apunta las funciones al zip ya subido, sin volver a empaquetar
# Uso:  CODE_BUCKET=costagas-code-xxx ./infra/scripts/empaquetar_codigo.sh [--actualizar-funciones]
#
# Costo: S3 por GB almacenado; `update-function-code` no cuesta. Nada de esto crea recursos.
set -euo pipefail
export MSYS_NO_PATHCONV=1
cd "$(dirname "$0")/../.."

: "${CODE_BUCKET:?Defina CODE_BUCKET}"
BUILD="${BUILD:-.build}"

# Las funciones que corren el código del zip. Si se agrega una en la plantilla, va aquí.
FUNCIONES=(
  costagas-bronze-to-silver costagas-ingesta
  costagas-extractor-bcrp costagas-extractor-facilito
  costagas-extractor-youtube costagas-extractor-gdelt
  costagas-extractor-resoluciones
  costagas-portal-firmar costagas-portal-estado
  costagas-portal-kpis costagas-portal-revision
  costagas-validacion-detector
)

if [[ "${1:-}" == "--actualizar-funciones" ]]; then
  echo ">> Actualizando el codigo de ${#FUNCIONES[@]} funciones"
  for f in "${FUNCIONES[@]}"; do
    # Una funcion que todavia no existe no es un error: el stack la creo con este mismo zip.
    aws lambda update-function-code --function-name "$f" \
      --s3-bucket "$CODE_BUCKET" --s3-key _code/costagas_src.zip > /dev/null \
      || echo "   (todavia no existe: $f)"
  done
  echo ">> Funciones actualizadas"
  exit 0
fi

echo ">> Empaquetando src/, contracts/ y dependencias (sin datos ni credenciales)"
rm -rf "$BUILD" && mkdir -p "$BUILD/pkg"
python -m pip install --quiet --no-compile --target "$BUILD/pkg" openpyxl xlrd pyyaml
BUILD="$BUILD" python - <<'PY'
import os
import pathlib
import zipfile

build = pathlib.Path(os.environ["BUILD"])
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

aws s3 cp "$BUILD/costagas_src.zip" "s3://${CODE_BUCKET}/_code/costagas_src.zip" \
  --sse AES256 --only-show-errors
# El script del trabajo de Gold es `gold_job.py` (WR07): un solo script con sus tres modos.
# `conciliacion.py` sigue viajando dentro del zip porque las evidencias de planes físicos lo
# importan, pero ya no es el punto de entrada.
aws s3 cp src/glue/gold_job.py "s3://${CODE_BUCKET}/_code/glue_gold_job.py" \
  --sse AES256 --only-show-errors
aws s3 cp src/glue/externos_job.py "s3://${CODE_BUCKET}/_code/glue_externos.py" \
  --sse AES256 --only-show-errors

rm -rf "$BUILD"
echo ">> Código publicado en s3://${CODE_BUCKET}/_code/"
