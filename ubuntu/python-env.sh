#!/usr/bin/env bash
# Source scripts live in ubuntu/; installed scripts live next to the runtime.
basalt_default_root() {
    local here=$1
    if [[ ( -f "$here/install_basalt_ubuntu.sh" || "$here" == */kit ) && -f "$here/../start.sh" && ! -x "$here/bin/basalt" ]]; then
        (CDPATH='' cd -- "$here/.." && pwd -P)
    else
        printf '%s\n' "$here"
    fi
}

# Shared by installer, server and CLI. Keep venv symlinks intact.
select_python() {
    local minimum=$1 check=$2 candidate
    shift 2
    for candidate in "$@"; do
        candidate=$(type -P "$candidate") || continue
        [[ "$candidate" == /* ]] || candidate="$PWD/$candidate"
        if "$candidate" -c "import sys; $check; sys.exit(sys.version_info.major != 3 or sys.version_info.minor < $minimum)" 2>/dev/null; then
            PY_BIN=$candidate
            return 0
        fi
    done
    return 1
}

system_python() {
    local minor=$1 check=$2
    # Avoid enumerating every command on PATH (very slow on mounted drives).
    if select_python "$minor" "$check" python3 python; then return 0; fi
    local version
    for ((version=15; version>=minor; version--)); do
        if select_python "$minor" "$check" "python3.$version"; then return 0; fi
    done
    select_python "$minor" "$check" /usr/bin/python3
}

cuda_library_path() {
    local site
    site=$("$PY_BIN" -c 'import sysconfig; print(sysconfig.get_path("purelib"))') || return 1
    export LD_LIBRARY_PATH="$site/nvidia/cu13/lib:$site/nvidia/cublas/lib:$site/nvidia/cuda_runtime/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"
}

runtime_python() {
    local root=$1 minor=$2
    select_python "$minor" pass "$root/.venv/bin/python3" "$root/.venv/bin/python" ||
        system_python "$minor" pass || {
        echo "Can Python 3.$minor tro len. Hay kiem tra Python hoac chay lai bo cai Ubuntu." >&2
        return 1
    }
}
