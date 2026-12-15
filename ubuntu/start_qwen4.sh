#!/usr/bin/env bash
# Ubuntu /bin/sh may be dash. Switch before parsing Bash-specific syntax.
if [ -z "${BASH_VERSION:-}" ]; then
    exec bash "$0" "$@"
fi
set -euo pipefail

BASALT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
if [ ! -x "$BASALT_ROOT/bin/basalt" ] && [ -x "$HOME/basalt/bin/basalt" ]; then
    BASALT_ROOT="$HOME/basalt"
fi

if [[ -f "$BASALT_ROOT/.basalt-config" ]]; then source "$BASALT_ROOT/.basalt-config"; fi
source "$(dirname "${BASH_SOURCE[0]}")/python-env.sh"
runtime_python "$BASALT_ROOT" 12
export PATH="${PY_BIN%/*}:$PATH"
SITE_PKGS=$("$PY_BIN" -c "import site; print(site.getsitepackages()[0])")
export LD_LIBRARY_PATH="${SITE_PKGS}/nvidia/cu13/lib:${SITE_PKGS}/nvidia/cublas/lib:${SITE_PKGS}/nvidia/cuda_runtime/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

# Cau hinh mac dinh toi uu cho RTX 5050 (8GB VRAM) tren Ubuntu 24.04
MY_API_KEY="${MY_API_KEY:-CHANGE-ME-BEFORE-LAN-USE}"
PORT="${PORT:-8080}"
MAX_CONTEXT="${MAX_CONTEXT:-32768}"
PLE_IO="${PLE_IO:-ram}"

# Use the updater next to the launcher, or the shared core in a checkout.
script_dir="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
core="$script_dir/basalt_update.py"
if [[ ! -f "$core" && -f "$script_dir/update_basalt_ubuntu.sh" ]]; then
    core="$script_dir/../basalt_update.py"
fi
if [[ -f "$core" ]]; then
    "$PY_BIN" -B "$core" --install-dir "$BASALT_ROOT" --startup
fi

MODEL_FILE=$(find "$BASALT_ROOT/models" -maxdepth 2 -type f -size +0c -name "*.basalt" -print -quit)
if [ -z "$MODEL_FILE" ]; then
    echo "[LOI] Khong tim thay file .basalt nao trong $BASALT_ROOT/models!"
    printf '  bash %q %q\n' "$BASALT_ROOT/download_model.sh" "$BASALT_ROOT"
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
echo "LAN Access  : http://0.0.0.0:$PORT (API Key enabled)"
echo ""

cd "$BASALT_ROOT"
# k8v4 does not support KV streaming. Keep the full KV cache on the GPU.
exec "$BASALT_ROOT/bin/basalt" serve "$MODEL_FILE" --python "$PY_BIN" \
  --host 0.0.0.0 \
  --port "$PORT" \
  --api-key "$MY_API_KEY" \
  --kv k8v4 \
  --max-context "$MAX_CONTEXT" \
  --ple-io "$PLE_IO"
