#!/usr/bin/env bash
if [ -z "${BASH_VERSION:-}" ]; then exec bash "$0" "$@"; fi
set -euo pipefail
here=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
installer="$here/ubuntu/install_basalt_ubuntu.sh"
export BASALT_CHECK_UPDATES=0
case "${1:-}" in
    install) shift; exec bash "$installer" "$@" ;;
    ""|start) ;;
    *) echo 'Dung bash start.sh de chay Basalt noi bo.' >&2; exit 2 ;;
esac
if [[ ! -f "$here/.basalt-config" ]]; then
    bash "$installer"
fi
for server in kit/start_qwen4.sh start_qwen4.sh ubuntu/start_qwen4.sh; do
    [[ -f "$here/$server" ]] || continue
    if [[ -f "$here/kit/local_panel.py" ]]; then
        source "$(dirname "$here/$server")/python-env.sh"
        runtime_python "$here" 12
        source "$here/.basalt-config"
        export MY_API_KEY PORT
        exec "$PY_BIN" -I -B "$here/kit/local_panel.py" "$here/$server"
    fi
    exec bash "$here/$server"
done
echo '[LOI] Thieu script khoi dong. Chay bash start.sh install.' >&2
exit 1
