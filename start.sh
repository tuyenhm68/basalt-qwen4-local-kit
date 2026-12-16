#!/usr/bin/env bash
if [ -z "${BASH_VERSION:-}" ]; then exec bash "$0" "$@"; fi
set -euo pipefail
here=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
action=${1:-}
if (( $# )); then shift; fi
if [[ -z $action ]]; then
    if [[ ! -f "$here/.basalt-config" ]]; then
        action=install
    else
        cat <<'MENU'
  Basalt Local Kit
  1. Start local server (Chay noi bo)
  2. Export URL + Control Panel (Chia se Internet)
  3. Sharing status (Trang thai chia se)
  4. Stop sharing (Dung chia se)
  5. Check API (Kiem tra API)
  6. Check for updates (Kiem tra ban moi)
  7. Update (Cap nhat)
MENU
        if [[ -f "$here/ubuntu/install_basalt_ubuntu.sh" ]]; then
            echo '  8. Install / repair (Cai dat / sua loi)'
        fi
        echo '  0. Exit (Thoat)'
        read -rp 'Select (Chon): ' item || exit 0
        actions=(exit start export status stop check version update install)
        [[ $item =~ ^[0-8]$ ]] || exit 2
        action=${actions[item]}
    fi
fi
helpers="$here/kit"
[[ -f "$helpers/python-env.sh" ]] || helpers="$here/ubuntu"
[[ -f "$helpers/python-env.sh" ]] || helpers="$here"
case "$action" in
    exit) exit 0 ;;
    install) exec bash "$here/ubuntu/install_basalt_ubuntu.sh" "$@" ;;
    start) exec bash "$helpers/start_qwen4.sh" "$@" ;;
    ask) exec bash "$helpers/ask.sh" "$@" ;;
    version) exec bash "$helpers/update_basalt_ubuntu.sh" --check-only ;;
    rollback) exec bash "$helpers/update_basalt_ubuntu.sh" --rollback ;;
    update) exec bash "$helpers/update_basalt_ubuntu.sh" "$@" ;;
    export) set -- localhost --start ;;
    check|status|stop|clipboard-check) set -- "$action" ;;
    *) echo 'bash start.sh {install|start|export|status|stop|check|clipboard-check|version|update|rollback|ask}' >&2; exit 2 ;;
esac
source "$helpers/python-env.sh"
runtime_python "$here" 12
if [[ ${1:-} == clipboard-check ]]; then
    exec "$PY_BIN" -I -B "$here/kit/internet_gateway.py" clipboard-check
fi
if [[ -f "$here/.basalt-config" ]]; then
    # shellcheck source=/dev/null
    source "$here/.basalt-config"
fi
export BASALT_LOCAL_KEY="${BASALT_LOCAL_KEY:-${MY_API_KEY:-}}"
export BASALT_LOCAL_PORT="${BASALT_LOCAL_PORT:-${PORT:-8080}}"
exec "$PY_BIN" -I -B "$here/kit/internet_gateway.py" "$@"
