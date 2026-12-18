#!/usr/bin/env bash
# Offline checks. No apt calls, system changes, model downloads or NVIDIA GPU needed.
set -euo pipefail
repo=$(cd "$(dirname "$0")/.." && pwd)
tmp=$(mktemp -d)
trap 'rm -rf -- "$tmp"' EXIT
export HOME="$tmp/test home"
root="$tmp/repo with spaces"
mkdir -p "$HOME" "$root"
touch "$root/.basalt-performance.disabled"
cp -R "$repo/ubuntu" "$repo/kit" "$repo/start.sh" "$repo/install.sh" "$root/"
[[ $(bash "$root/start.sh" --help) == *"Usage: bash start.sh"* ]]
if hint=$(bash "$root/start.sh" 512 K 2>&1); then exit 1; else [[ $? == 2 ]]; fi
[[ $hint == *"Too many arguments"*'bash start.sh 512K'* ]]
if bash "$root/start.sh" 2>/dev/null; then exit 1; fi
[[ ! -e "$root/.basalt-config" ]]
printf 'import sys\nsys.exit(1)\n' > "$root/kit/basalt_update.py"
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
export TEST_PYTHON=$(type -P python3)
cat > "$root/.venv/bin/python3" <<'EOF'
#!/usr/bin/env bash
case "$1" in
    -m) [[ $2 == pip ]];;
    -c) if [[ $2 == *sys.version_info* ]]; then exit 0; fi; exec "$TEST_PYTHON" "$@" ;;
    *) exec "$TEST_PYTHON" "$@" ;;
esac
EOF
chmod +x "$root/.venv/bin/python3"
cat > "$root/bin/basalt" <<'EOF'
#!/usr/bin/env bash
[[ $1 != --version ]] || exit 0
[[ ${@: -3:1} == --reasoning-budget-tokens && ${@: -1} == --fit-max-tokens ]] || exit 3
echo "budget=${@: -2:1}"
while (( $# )); do
    if [[ $1 == --api-key ]]; then
        [[ $2 =~ ^[0-9a-f]{32}$ && $2 == "$MY_API_KEY" ]] || exit 1
        echo 'PASS resolved key'
        exit 0
    fi
    shift
done
exit 1
EOF
echo 'print("--reasoning-budget-tokens N --fit-max-tokens")' > "$root/serve/server.py"
touch "$root/requirements.txt"
cd "$tmp"
run_install() {
    bash "$root/install.sh" </dev/null >/dev/null
}
printf x > "$root/models/local.basalt"
output=$(bash "$root/install.sh" </dev/null)
[[ -f "$root/.basalt-config" && $output != *"PASS resolved key"* && $output != *"Control Panel (rieng tu)"* ]]
if bash "$root/start.sh" install 2>/dev/null; then exit 1; fi
for bad in 7K 1048577 1.5M 0 2M; do
    if hint=$(bash "$root/start.sh" "$bad" 2>&1); then exit 1; else [[ $? == 2 ]]; fi
    [[ $hint == *"Invalid context size"*'bash start.sh 512K'* ]]
done
[[ $(MAX_CONTEXT=1M bash "$root/start.sh" </dev/null) == *"Max Context : 1048576 tokens"* ]]
[[ $(MAX_CONTEXT=65536 bash "$root/start.sh" 512k </dev/null) == *"Max Context : 524288 tokens"* ]]
[[ $(bash "$root/start.sh" 8192 </dev/null) == *"Max Context : 8192 tokens"*"budget=1024"* ]]
[[ $(bash "$root/start.sh" </dev/null) == *"Max Context : 32768 tokens"*"budget=4096"* ]]
echo 'PASS context override, precedence and defaults'
[[ $(bash "$root/start.sh" </dev/null) == *"$root/models/local.basalt"* ]]
[[ $(bash "$root/start.sh" </dev/null) == *"Control Panel (rieng tu)"*"$root/models/local.basalt"*"PASS resolved key"* ]]
if bash "$root/start.sh" export 2>/dev/null; then exit 1; fi
[[ ! -e "$HOME/basalt" && ! -e "$tmp/.basalt-config" ]]
nvidia-smi() { echo 12.0; }
[[ ! -e "$root/start_qwen4.sh" && ! -e "$root/ask.sh" ]]
[[ $(bash "$root/start.sh" start) == *"$root/models/local.basalt"* ]]
for dir in "$root/kit" "$root/ubuntu"; do
    [[ $(bash "$dir/start_qwen4.sh") == *"$root/models/local.basalt"* ]]
    [[ $(bash "$dir/download_model.sh") == *"$root/models/local.basalt"* ]]
done

nvidia-smi() { echo 'RTX 5050, 8192, 12.0, 590.00'; }
echo 'PASS repo default, direct startup and download'
config="$root/.basalt-config"
[[ $(stat -c %a "$config") == 600 && -x "$root/kit/start_qwen4.sh" && ! -e "$root/kit/ask.sh" ]]
(
    source "$config"
    [[ $MY_API_KEY =~ ^[0-9a-f]{32}$ && $PORT == 8080 && $MAX_CONTEXT == 32768 ]]
)
printf 'MY_API_KEY={MY_API_KEY}\nPORT=8080\nMAX_CONTEXT=32768\n' > "$config"
mv "$root/ubuntu/install_basalt_ubuntu.sh" "$tmp/installer"
for bad in '{MY_API_KEY}' '' "''" '"   "' '$MY_API_KEY' '${MY_API_KEY}' 'CHANGE-ME-BEFORE-LAN-USE' '${MY_API_KEY:-{MY_API_KEY}}' '"broken'; do
    printf 'MY_API_KEY=%s\nPORT=8090\nMAX_CONTEXT=65536\n# local\n' "$bad" > "$config"
    [[ $(bash "$root/start.sh") == *"PASS resolved key"* ]]
    ( source "$config"; [[ $MY_API_KEY =~ ^[0-9a-f]{32}$ && $PORT == 8090 && $MAX_CONTEXT == 65536 ]] )
    grep -q '^# local$' "$config"
done
cp "$config" "$tmp/saved"
[[ $(MY_API_KEY='{MY_API_KEY}' bash "$root/start.sh") == *"PASS resolved key"* ]]
cmp "$config" "$tmp/saved"
printf 'PORT=8087\n' > "$config"
[[ $(bash "$root/start.sh") == *"PASS resolved key"* ]]
mv "$config" "$tmp/missing-key"
[[ $(bash "$root/start.sh") == *"PASS resolved key"* ]]
[[ $(stat -c %a "$config") == 600 ]]
mv "$tmp/installer" "$root/ubuntu/install_basalt_ubuntu.sh"
mv "$root/models/local.basalt" "$tmp/local.basalt"
echo 'PASS automatic key repair and reuse without installer'
run_install
( source "$config"; [[ $MY_API_KEY =~ ^[0-9a-f]{32}$ ]] )
cp "$config" "$tmp/original"
run_install
cmp "$config" "$tmp/original"
printf 'MY_API_KEY=CHANGE-ME-BEFORE-LAN-USE\nPORT=8087\nMAX_CONTEXT=65536\n# local\n' > "$config"
run_install
(
    source "$config"
    [[ $MY_API_KEY =~ ^[0-9a-f]{32}$ && $PORT == 8087 && $MAX_CONTEXT == 65536 ]]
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
