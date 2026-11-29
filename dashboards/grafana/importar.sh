#!/usr/bin/env bash
# W22/B02: sube las seis páginas del tablero a Grafana en un comando.
#
# No crea nada en AWS ni consulta datos: habla solo con la API de Grafana. Costo: US$ 0.00.
#
# Entrada por entorno, nunca por argumento (un argumento queda en el historial del shell):
#   GRAFANA_URL     p. ej. https://costagas.grafana.net
#   GRAFANA_TOKEN   token de servicio con permiso de escritura de tableros
#
# Uso:  GRAFANA_URL=... GRAFANA_TOKEN=... ./dashboards/grafana/importar.sh
#       Solo comprobar, sin subir nada:   ./dashboards/grafana/importar.sh --validar
#
# El token **no se versiona ni se imprime**. Si lo pega en una terminal compartida, rótelo
# después. El origen de datos de Athena lo crea el titular una vez (README, «Origen de datos»);
# cada página lo elige con su variable `ds_athena`, así que aquí no se escribe ningún secreto.
set -euo pipefail
cd "$(dirname "$0")"

PAGINAS=(01_resumen 02_balance_unidades 03_bandeja 04_mercado 05_semaforo 06_revision_ciega)

# --- 1. Las seis páginas están y son JSON válido ------------------------------------------
for p in "${PAGINAS[@]}"; do
  [[ -f "$p.json" ]] || { echo "falta $p.json" >&2; exit 1; }
  python -c "import json,sys; json.load(open(sys.argv[1],encoding='utf-8'))" "$p.json"
done
echo ">> Las ${#PAGINAS[@]} páginas son JSON válido"

if [[ "${1:-}" == "--validar" ]]; then
  echo ">> Nada que subir: --validar"
  exit 0
fi

: "${GRAFANA_URL:?Defina GRAFANA_URL (p. ej. https://costagas.grafana.net)}"
: "${GRAFANA_TOKEN:?Defina GRAFANA_TOKEN con un token de servicio de Grafana}"
URL="${GRAFANA_URL%/}"

# --- 2. ¿Hay un origen de datos de Athena? ------------------------------------------------
# Si no lo hay, las páginas se suben igual pero no muestran nada: mejor decirlo antes.
if ! curl -sf -H "Authorization: Bearer ${GRAFANA_TOKEN}" "${URL}/api/datasources" \
     | grep -q "grafana-athena-datasource"; then
  echo ">> AVISO: no hay ningún origen de datos de Athena en ${URL}." >&2
  echo "   Lo crea el titular una vez; sin él las páginas se ven vacías." >&2
fi

# --- 3. Subir cada página ------------------------------------------------------------------
for p in "${PAGINAS[@]}"; do
  cuerpo=$(python - "$p.json" <<'PY'
import json
import sys

pagina = json.load(open(sys.argv[1], encoding="utf-8"))
pagina.pop("id", None)          # el id es de la instancia, no del archivo
# `overwrite` actualiza la página por su uid en vez de crear una copia en cada corrida.
print(json.dumps({"dashboard": pagina, "overwrite": True,
                  "message": "importada desde el repositorio"}))
PY
)
  respuesta=$(printf '%s' "$cuerpo" | curl -sf -X POST "${URL}/api/dashboards/db" \
    -H "Authorization: Bearer ${GRAFANA_TOKEN}" \
    -H "Content-Type: application/json" --data-binary @-) \
    || { echo "   FALLÓ $p" >&2; exit 1; }
  echo ">> $p -> $(printf '%s' "$respuesta" | python -c 'import json,sys; print(json.load(sys.stdin)["url"])')"
done

echo ">> Listo. Las ${#PAGINAS[@]} páginas están en ${URL}."
