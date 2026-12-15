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
    local -a versions=()
    # Prefer the active python3, then look for versioned executables on PATH.
    if select_python "$minor" "$check" python3 python; then return 0; fi
    mapfile -t versions < <(compgen -c | grep -E '^python3[.][0-9]+$' | sort -ruV)
    select_python "$minor" "$check" "${versions[@]}" /usr/bin/python3
}

runtime_python() {
    local root=$1 minor=$2
    select_python "$minor" pass "$root/.venv/bin/python3" "$root/.venv/bin/python" ||
        system_python "$minor" pass || {
        echo "Can Python 3.$minor tro len. Hay kiem tra Python hoac chay lai bo cai Ubuntu." >&2
        return 1
    }
}
