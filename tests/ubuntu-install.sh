#!/usr/bin/env bash
# Offline checks. No apt calls, system changes, model downloads or NVIDIA GPU needed.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export HOME="$tmp/test home"
root="$HOME/basalt"
mkdir -p "$root"/{.venv/bin,bin,serve,models}
unset API_KEY MY_API_KEY MAX_CONTEXT PORT PLE_IO
export SKIP_MODEL_DOWNLOAD=1
# Never touch the host package manager, even on a minimal test system.
mkdir "$tmp/stubs"
for tool in sudo apt-get; do
    printf '#!/bin/sh\nexit 0\n' > "$tmp/stubs/$tool"
    chmod +x "$tmp/stubs/$tool"
done
export PATH="$tmp/stubs:$PATH"
nvidia-smi() { echo 'RTX 5050, 8192, 12.0, 590.00'; }
getconf() { echo 'glibc 2.39'; }
export -f nvidia-smi getconf
# A fixture pretends to be a compatible venv. Use real Python for config handling.
cat > "$root/.venv/bin/python3" <<'EOF'
#!/usr/bin/env bash
case "$1" in
    -m) [[ $2 == pip ]];;
    -c) if [[ $2 == *sys.version_info* ]]; then exit 0; fi; exec python3 "$@" ;;
    *) exec python3 "$@" ;;
esac
EOF
chmod +x "$root/.venv/bin/python3"
printf '#!/bin/sh\nexit 0\n' > "$root/bin/basalt"
touch "$root/serve/server.py" "$root/requirements.txt"
cd "$tmp"
run_install() {
    bash "$repo/install.sh" </dev/null >/dev/null
}
run_install
config="$root/.basalt-config"
[[ $(stat -c %a "$config") == 600 && -x "$root/start_qwen4.sh" && -x "$root/ask.sh" ]]
(
    source "$config"
    [[ $MY_API_KEY =~ ^[0-9a-f]{32}$ && $PORT == 8080 && $MAX_CONTEXT == 32768 ]]
)
cp "$config" "$tmp/original"
run_install
cmp "$config" "$tmp/original"
printf 'MY_API_KEY=CHANGE-ME-BEFORE-LAN-USE\nPORT=8088\nMAX_CONTEXT=65536\n# local\n' > "$config"
run_install
(
    source "$config"
    [[ $MY_API_KEY =~ ^[0-9a-f]{32}$ && $PORT == 8088 && $MAX_CONTEXT == 65536 ]]
)
grep -q '^# local$' "$config"
PORT=8090 API_KEY='example key' run_install
(
    source "$config"
    [[ $MY_API_KEY == 'example key' && $PORT == 8090 && $MAX_CONTEXT == 65536 ]]
)
echo 'PASS generated key, permissions, reinstall, placeholder and overrides'
source "$repo/ubuntu/download_model.sh"
sleep() { :; }
curl() {
    while [[ $1 != --output ]]; do shift; done
    if [[ ! -f "$2" ]]; then printf a > "$2"; return 1; fi
    [[ $(cat "$2") == a ]] || exit 1
    printf bc >> "$2"
}
digest=$(printf abc | sha256sum | cut -d' ' -f1)
download_model "$root/models" demo.basalt https://example.invalid 3 "$digest"
download_model "$root/models" other.basalt https://example.invalid 3 "$digest"
[[ $(cat "$root/models/demo.basalt") == abc && ! -e "$root/models/other.basalt" ]]
mv "$root/models/demo.basalt" "$tmp/verified"
printf bad > "$root/models/demo.basalt.part"
if download_model "$root/models" demo.basalt https://example.invalid 3 "$digest"; then exit 1; fi
[[ ! -e "$root/models/demo.basalt" ]]
echo 'PASS retry, resume, skip and checksum rejection'
