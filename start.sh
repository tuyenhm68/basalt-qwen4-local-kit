#!/usr/bin/env bash
if [ -z "${BASH_VERSION:-}" ]; then exec bash "$0" "$@"; fi
set -euo pipefail
here=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
export BASALT_CHECK_UPDATES=0
action="${1:-start}"
case "$action" in
    start|key|url|model) ;;
    *) echo 'Dung: bash start.sh [key|url|model]' >&2; exit 2 ;;
esac
if [[ ! -x "$here/bin/basalt" ]]; then
    echo '[LOI] Chua cai Basalt. Hay chay bash install.sh truoc.' >&2
    exit 1
fi
config="$here/.basalt-config"
for server in kit/start_qwen4.sh start_qwen4.sh ubuntu/start_qwen4.sh; do
    [[ -f "$here/$server" ]] || continue
    source "$(dirname "$here/$server")/python-env.sh"
    runtime_python "$here" 12
    case "${MY_API_KEY:-}" in
        'CHANGE-ME-BEFORE-LAN-USE'|'{MY_API_KEY}'|'$MY_API_KEY'|'${MY_API_KEY}') unset MY_API_KEY ;;
    esac
    MY_API_KEY="${MY_API_KEY:-}"
    if [[ -z ${MY_API_KEY//[[:space:]]/} ]]; then MY_API_KEY=""; fi
    if [[ $action == start ]]; then
        "$PY_BIN" -I -B "$here/kit/ubuntu_config.py" "$config"
    elif [[ ! -f "$config" ]]; then
        echo '[LOI] Thieu .basalt-config. Chay bash start.sh truoc.' >&2
        exit 1
    fi
    source "$config"
    if [[ -z ${MY_API_KEY:-} ]]; then
        echo '[LOI] Khong doc duoc API key trong .basalt-config.' >&2
        exit 1
    fi
    export MY_API_KEY PORT
    if [[ $action != start ]]; then
        exec "$PY_BIN" -I -B "$here/kit/local_panel.py" "$action"
    fi
    if [[ -f "$here/kit/local_panel.py" ]]; then
        exec "$PY_BIN" -I -B "$here/kit/local_panel.py" "$here/$server"
    fi
    exec bash "$here/$server"
done
echo '[LOI] Thieu script khoi dong. Chay bash install.sh.' >&2
exit 1
