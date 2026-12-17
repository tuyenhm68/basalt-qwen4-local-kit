#!/usr/bin/env bash
if [ -z "${BASH_VERSION:-}" ]; then exec bash "$0" "$@"; fi
set -euo pipefail
here=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
export BASALT_CHECK_UPDATES=0
usage() { echo 'Dung: bash start.sh [start|key|url|model|8K-1M|8192-1048576]' >&2; exit 2; }
(( $# <= 1 )) || usage
action="${1:-start}"
case "$action" in
    start|key|url|model) ;;
    *) MAX_CONTEXT=$action; action=start ;;
esac
tokens=''
if [[ $action == start && -n ${MAX_CONTEXT:-} ]]; then
    [[ $MAX_CONTEXT =~ ^([1-9][0-9]{0,6})([KkMm]?)$ ]] || usage
    tokens=${BASH_REMATCH[1]}
    case ${BASH_REMATCH[2]} in
        K|k) tokens=$((tokens * 1024)) ;;
        M|m) tokens=$((tokens * 1048576)) ;;
    esac
    (( tokens >= 8192 && tokens <= 1048576 )) || usage
fi
if [[ ! -x "$here/bin/basalt" ]]; then
    echo '[LOI] Chua cai Basalt. Hay chay bash install.sh truoc.' >&2
    exit 1
fi
config="$here/.basalt-config"
for server in kit/start_qwen4.sh start_qwen4.sh ubuntu/start_qwen4.sh; do
    [[ -f "$here/$server" ]] || continue
    helper="$(dirname "$here/$server")/python-env.sh"
    for file in "$helper" "$here/kit/ubuntu_config.py"; do
        if [[ ! -f "$file" ]]; then
            echo "[LOI] Thieu $file. Hay chay lai bash install.sh tu repo." >&2
            exit 1
        fi
    done
    source "$helper"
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
    if [[ $action == start && -n ${tokens:-} ]]; then export MAX_CONTEXT=$tokens; fi
    if [[ -z ${MY_API_KEY:-} ]]; then
        echo '[LOI] Khong doc duoc API key trong .basalt-config.' >&2
        exit 1
    fi
    export MY_API_KEY PORT
    if [[ $action != start && ! -f "$here/kit/local_panel.py" ]]; then
        echo '[LOI] Thieu kit/local_panel.py. Hay chay lai bash install.sh tu repo.' >&2
        exit 1
    fi
    if [[ $action != start ]]; then
        exec "$PY_BIN" -I -B "$here/kit/local_panel.py" "$action"
    fi
    if [[ -f "$here/kit/local_panel.py" ]]; then
        exec "$PY_BIN" -I -B "$here/kit/local_panel.py" "$here/$server"
    fi
    echo '[CANH BAO] Thieu kit/local_panel.py. Khoi dong Basalt khong co Control Panel.' >&2
    exec bash "$here/$server"
done
echo '[LOI] Thieu script khoi dong. Chay bash install.sh.' >&2
exit 1
