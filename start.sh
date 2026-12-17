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
MY_API_KEY="${MY_API_KEY:-}"
source "$here/.basalt-config"
case "${MY_API_KEY:-}" in
    ''|'CHANGE-ME-BEFORE-LAN-USE'|'{MY_API_KEY}'|'$MY_API_KEY'|'${MY_API_KEY}')
        echo '[LOI] API key chua hop le. Chay unset MY_API_KEY API_KEY, sau do bash start.sh install.' >&2
        exit 1 ;;
esac
export MY_API_KEY PORT
for server in kit/start_qwen4.sh start_qwen4.sh ubuntu/start_qwen4.sh; do
    [[ -f "$here/$server" ]] || continue
    if [[ -f "$here/kit/local_panel.py" ]]; then
        source "$(dirname "$here/$server")/python-env.sh"
        runtime_python "$here" 12
        exec "$PY_BIN" -I -B "$here/kit/local_panel.py" "$here/$server"
    fi
    exec bash "$here/$server"
done
echo '[LOI] Thieu script khoi dong. Chay bash start.sh install.' >&2
exit 1
