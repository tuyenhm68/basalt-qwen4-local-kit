#!/usr/bin/env bash
if [ -z "${BASH_VERSION:-}" ]; then exec bash "$0" "$@"; fi
set -euo pipefail
here="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
root="$HOME/basalt"
if [[ -f "$here/basalt_update.py" ]]; then root="$here"; fi
if [[ $# -gt 0 && $1 != -* ]]; then root="$1"; shift; fi
core="$here/basalt_update.py"
if [[ ! -f "$core" ]]; then core="$here/../basalt_update.py"; fi
source "$here/python-env.sh"
runtime_python "$root" 12
site=$("$PY_BIN" -c 'import site; print(site.getsitepackages()[0])')
export LD_LIBRARY_PATH="$site/nvidia/cu13/lib:$site/nvidia/cublas/lib:$site/nvidia/cuda_runtime/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
exec "$PY_BIN" -B "$core" --install-dir "$root" "$@"
