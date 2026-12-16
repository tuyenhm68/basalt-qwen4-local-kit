#!/usr/bin/env bash
if [ -z "${BASH_VERSION:-}" ]; then exec bash "$0" "$@"; fi
set -euo pipefail
here="$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)"
source "$here/python-env.sh"
root=$(basalt_default_root "$here")
core="$root/kit/basalt_update.py"
if [[ $# -gt 0 && $1 != -* ]]; then root="$1"; shift; fi
runtime_python "$root" 12
cuda_library_path
exec "$PY_BIN" -B "$core" --install-dir "$root" "$@"
