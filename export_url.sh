#!/usr/bin/env bash
if [ -z "${BASH_VERSION:-}" ]; then exec bash "$0" "$@"; fi
set -euo pipefail
here=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
helpers="$here"
if [[ ! -f "$helpers/python-env.sh" ]]; then helpers="$here/ubuntu"; fi
source "$helpers/python-env.sh"
runtime_python "$here" 12
if [[ ${1:-} == clipboard-check ]]; then
    exec "$PY_BIN" -I -B "$here/internet_gateway.py" clipboard-check
fi
if [[ -f "$here/.basalt-config" ]]; then
    # shellcheck source=/dev/null
    source "$here/.basalt-config"
fi
export BASALT_LOCAL_KEY="${BASALT_LOCAL_KEY:-${MY_API_KEY:-}}"
export BASALT_LOCAL_PORT="${BASALT_LOCAL_PORT:-${PORT:-8080}}"
if (( $# == 0 )); then
    set -- localhost --start
elif [[ $1 == localhost ]]; then
    set -- "$@" --start
fi
exec "$PY_BIN" -I -B "$here/internet_gateway.py" "$@"
