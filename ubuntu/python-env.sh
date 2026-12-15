# Shared by installer, server and CLI. Keep venv symlinks intact.
select_python() {
    local minimum=$1 check=$2 candidate
    shift 2
    for candidate in "$@"; do
        candidate=$(type -P "$candidate") || continue
        [[ "$candidate" == /* ]] || candidate="$PWD/$candidate"
        if "$candidate" -c "import sys;  $check; sys.exit(sys.version_info[:2] < (3, $minimum))" 2>/dev/null; then
            PY_BIN=$candidate
            return 0
        fi
    done
    return 1
}

runtime_python() {
    local root=$1 minor=$2
    select_python "$minor" pass "$root/.venv/bin/python3" "$root/.venv/bin/python" python3.12 python3 python || {
        echo "Cần Python 3.$minor trở lên. Hãy kiểm tra Python hoặc chạy lại bộ cài Ubuntu." >&2
        return 1
    }
}
