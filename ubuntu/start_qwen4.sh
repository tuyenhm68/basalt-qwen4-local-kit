#!/usr/bin/env bash
# Ubuntu /bin/sh may be dash. Switch before parsing Bash-specific syntax.
if [ -z "${BASH_VERSION:-}" ]; then
    exec bash "$0" "$@"
fi
set -euo pipefail

script_dir=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
source "$script_dir/python-env.sh"
BASALT_ROOT=$(basalt_default_root "$script_dir")
if [[ -f "$BASALT_ROOT/.basalt-config" ]]; then source "$BASALT_ROOT/.basalt-config"; fi
runtime_python "$BASALT_ROOT" 12
export PATH="${PY_BIN%/*}:$PATH"
cuda_library_path

# Cau hinh mac dinh toi uu cho RTX 5050 (8GB VRAM) tren Ubuntu 24.04
case "${MY_API_KEY:-}" in
    ''|'CHANGE-ME-BEFORE-LAN-USE'|'{MY_API_KEY}'|'$MY_API_KEY'|'${MY_API_KEY}')
        echo '[LOI] API key chua hop le. Chay unset MY_API_KEY API_KEY, sau do bash install.sh.' >&2
        exit 1 ;;
esac
PORT="${PORT:-8080}"
MAX_CONTEXT="${MAX_CONTEXT:-32768}"
PLE_IO="${PLE_IO:-ram}"

MODEL_FILE=$(find "$BASALT_ROOT/models" -maxdepth 2 -type f -size +0c -name "*.basalt" -print -quit)
if [ -z "$MODEL_FILE" ]; then
    echo "[LOI] Khong tim thay file .basalt nao trong $BASALT_ROOT/models!"
    printf '  bash %q %q\n' "$script_dir/download_model.sh" "$BASALT_ROOT"
    exit 1
fi

if [ ! -x "$BASALT_ROOT/bin/basalt" ]; then
    echo "[LOI] Khong tim thay file thuc thi $BASALT_ROOT/bin/basalt!"
    exit 1
fi

echo "Basalt Bin  : $BASALT_ROOT/bin/basalt"
echo "Model File  : $MODEL_FILE"
echo "Max Context : $MAX_CONTEXT tokens"
echo "PLE I/O     : $PLE_IO"
echo "Direct API  : http://127.0.0.1:$PORT/v1 - Admin API key"
echo "LAN API     : [server] network - Admin API key"
echo ""

cd "$BASALT_ROOT"
limits=()
if [[ -f "$BASALT_ROOT/kit/benchmark.py" ]]; then
    values=$("$PY_BIN" -I -B "$BASALT_ROOT/kit/benchmark.py" --limits "$MAX_CONTEXT")
    read -r -a limits <<< "$values"
fi
# k8v4 does not support KV streaming. Keep the full KV cache on the GPU.
exec "$BASALT_ROOT/bin/basalt" serve "$MODEL_FILE" --python "$PY_BIN" \
  --host 0.0.0.0 \
  --port "$PORT" \
  --api-key "$MY_API_KEY" \
  --kv k8v4 \
  --max-context "$MAX_CONTEXT" \
  --ple-io "$PLE_IO" "${limits[@]}"
