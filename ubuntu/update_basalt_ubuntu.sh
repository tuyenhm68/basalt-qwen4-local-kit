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
cuda_library_path
exec "$PY_BIN" -B "$core" --install-dir "$root" "$@"
