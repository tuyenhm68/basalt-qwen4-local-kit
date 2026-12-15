#!/usr/bin/env bash
# Ubuntu /bin/sh may be dash. Switch before parsing Bash-specific syntax.
if [ -z "${BASH_VERSION:-}" ]; then
    exec bash "$0" "$@"
fi
set -euo pipefail

INSTALL_DIR="${1:-$HOME/basalt}"
PORT="${PORT:-8080}"
API_KEY="${API_KEY:-CHANGE-ME-BEFORE-LAN-USE}"

echo "=========================================================="
echo "   BASALT + QWEN4-35B-A3B ONE-CLICK INSTALLER (UBUNTU)    "
echo "=========================================================="

if [[ ${1:-} == --check ]]; then
    INSTALL_DIR="$HOME"
else
    mkdir -p "$INSTALL_DIR/bin" "$INSTALL_DIR/models"
fi

echo -e "\n[1/6] Kiem tra phan cung GPU, RAM va o dia..."
if ! command -v nvidia-smi &>/dev/null; then
    echo "[LOI] Khong tim thay nvidia-smi! Hay cai NVIDIA Driver >= 580 truoc."
    exit 1
fi

GPU_INFO=$(nvidia-smi --query-gpu=name,memory.total,compute_cap,driver_version --format=csv,noheader,nounits | sed -n '1p')
GPU_NAME=$(echo "$GPU_INFO" | cut -d',' -f1 | xargs)
VRAM_MB=$(echo "$GPU_INFO" | cut -d',' -f2 | xargs)
COMPUTE_CAP=$(echo "$GPU_INFO" | cut -d',' -f3 | xargs)

DRIVER=$(echo "$GPU_INFO" | cut -d',' -f4 | xargs)
if [[ ! "$VRAM_MB" =~ ^[0-9]+$ || ! "$DRIVER" =~ ^[0-9]+[.] || ${DRIVER%%.*} -lt 580 ]]; then
    echo "Khong doc duoc VRAM hoac driver NVIDIA thap hon R580." >&2
    exit 1
fi
case "$(uname -m):$COMPUTE_CAP" in
    x86_64:12.0) echo "Basalt v0.7.3 / Blackwell / NVFP4" ;;
    x86_64:8.6) echo "Basalt-Ampere / Q4_K_S" ;;
    *) echo "Chua co cau hinh tu dong cho $GPU_NAME (compute $COMPUTE_CAP)." >&2; exit 1 ;;
esac

TOTAL_RAM_GB=$(awk '/MemTotal/ {printf "%.0f", $2/1024/1024}' /proc/meminfo)
FREE_DISK_GB=$(df -BG "$INSTALL_DIR" | awk 'NR==2 {gsub("G","",$4); print $4}')

echo "  - GPU phat hien : $GPU_NAME (${VRAM_MB} MB VRAM | Compute ${COMPUTE_CAP})"
echo "  - RAM he thong  : ${TOTAL_RAM_GB} GB"
echo "  - O dia trong   : ${FREE_DISK_GB} GB tai $INSTALL_DIR"

if [ "$FREE_DISK_GB" -lt 38 ]; then
    echo "  [CANH BAO] O dia trong duoi 38 GB. Dam bao du dung luong cho file .basalt!"
fi

if [ "$TOTAL_RAM_GB" -ge 46 ]; then
    PLE_IO="ram"
else
    PLE_IO="direct"
fi

if [ "$VRAM_MB" -ge 22000 ]; then
    MAX_CONTEXT=204800
elif [ "$VRAM_MB" -ge 11000 ]; then
    MAX_CONTEXT=65536
elif [ "$VRAM_MB" -ge 7500 ]; then
    MAX_CONTEXT=32768
else
    echo "Canh bao: duoi 8 GB VRAM co the khong du cho Qwen4." >&2
    MAX_CONTEXT=8192
fi

echo "  - Cau hinh chon : Max Context=${MAX_CONTEXT} | --ple-io ${PLE_IO}"

if [[ ${1:-} == --check ]]; then exit 0; fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/python-env.sh"
echo "[2/6] Kiem tra Python 3.12+ va venv..."
VENV_DIR="$INSTALL_DIR/.venv"
venv_ready() {
    select_python 12 'import pip' "$VENV_DIR/bin/python3" "$VENV_DIR/bin/python"
}
find_base() {
    system_python 12 'import ensurepip, venv'
}
packages=()
if ! command -v curl >/dev/null; then packages+=(curl); fi
if ! venv_ready && ! find_base; then
    packages+=(python3 python3-venv)
fi
if (( ${#packages[@]} )); then
    elevate=()
    if (( EUID != 0 )); then elevate=(sudo); fi
    "${elevate[@]}" apt-get update
    "${elevate[@]}" apt-get install -y "${packages[@]}"
    hash -r
fi
if ! venv_ready; then
    find_base || { echo "Can Python >= 3.12 co venv va ensurepip. Kiem tra /usr/bin/python3 --version va goi python3-venv cua he dieu hanh." >&2; exit 1; }
    "$PY_BIN" --version
    "$PY_BIN" -m venv "$VENV_DIR"
    venv_ready || { echo "Khong khoi tao duoc pip trong $VENV_DIR." >&2; exit 1; }
fi

echo "Python trong moi truong ao: $PY_BIN ($("$PY_BIN" --version))"
echo -e "\n[3/6] Cai dat thu vien Python & CUDA 13 Runtime Wheels..."
"$PY_BIN" -m pip install --upgrade pip
"$PY_BIN" -m pip install 'nvidia-cuda-runtime>=13,<14' 'nvidia-cublas>=13,<14'

echo "[4/6] Kiem tra Basalt Linux x64..."
if [[ ! -f "$INSTALL_DIR/bin/basalt" || ! -f "$INSTALL_DIR/serve/server.py" ]]; then
    case "$(uname -m):$COMPUTE_CAP" in
        x86_64:8.6)
            repo=dunkman/Basalt-Ampere
            tag=v0.7.2-ampere.1
            hash=c989145adca815ef335e10d0fd4f8f4d51c1ccdbe79199ac00032d23e052a88d ;;
        x86_64:12.0)
            repo=jesdga95/basalt
            tag=v0.7.3
            hash=800395a6520157e02096d9397548e8da0f492077e13b4c8fbc409659132852a3 ;;
        *) echo "Hay cai goi Basalt phu hop voi $GPU_NAME vao $INSTALL_DIR truoc." >&2; exit 1 ;;
    esac
    tmp=$(mktemp -d)
    trap 'rm -rf -- "$tmp"' EXIT
    curl -fL --retry 3 "https://github.com/$repo/releases/download/$tag/basalt-$tag-linux-x64.tar.gz" -o "$tmp/package.tar.gz"
    echo "$hash  $tmp/package.tar.gz" | sha256sum -c -
    tar -xzf "$tmp/package.tar.gz" -C "$tmp"
    server=$(find "$tmp" -path '*/serve/server.py' -print -quit)
    [[ -n "$server" ]] || { echo "Thieu serve/server.py" >&2; exit 1; }
    root=${server%/serve/server.py}
    for item in bin serve data tools lib requirements.txt; do
        if [[ -e "$root/$item" ]]; then cp -R "$root/$item" "$INSTALL_DIR/"; fi
    done
    if [[ -f "$root/basalt" ]]; then cp "$root/basalt" "$INSTALL_DIR/bin/"; fi
fi
chmod +x "$INSTALL_DIR/bin/basalt"
"$PY_BIN" -m pip install -r "$INSTALL_DIR/requirements.txt"

echo "[5/6] Cai script khoi dong..."
for file in download_model.sh python-env.sh ask.sh start_qwen4.sh; do
    if [[ ! "$SCRIPT_DIR/$file" -ef "$INSTALL_DIR/$file" ]]; then
        install -m 755 "$SCRIPT_DIR/$file" "$INSTALL_DIR/$file"
    else
        chmod +x "$INSTALL_DIR/$file"
    fi
done
if [[ -f "$SCRIPT_DIR/../basalt_update.py" && -f "$SCRIPT_DIR/update_basalt_ubuntu.sh" ]]; then
    if [[ ! "$SCRIPT_DIR/../basalt_update.py" -ef "$INSTALL_DIR/basalt_update.py" ]]; then
        install -m 644 "$SCRIPT_DIR/../basalt_update.py" "$INSTALL_DIR/basalt_update.py"
    fi
    if [[ ! "$SCRIPT_DIR/update_basalt_ubuntu.sh" -ef "$INSTALL_DIR/update_basalt_ubuntu.sh" ]]; then
        install -m 755 "$SCRIPT_DIR/update_basalt_ubuntu.sh" "$INSTALL_DIR/update_basalt_ubuntu.sh"
    fi
fi
umask 077
config="$INSTALL_DIR/.basalt-config"
{
    printf 'MY_API_KEY=${MY_API_KEY:-%q}\n' "$API_KEY"
    printf 'PORT=${PORT:-%q}\n' "$PORT"
    printf 'MAX_CONTEXT=${MAX_CONTEXT:-%q}\n' "$MAX_CONTEXT"
    printf 'PLE_IO=${PLE_IO:-%q}\n' "$PLE_IO"
} > "$config"
chmod 600 "$config"
echo "[6/6] Kiem tra model Qwen4..."
if [[ ${SKIP_MODEL_DOWNLOAD:-0} != 1 ]]; then
    bash "$INSTALL_DIR/download_model.sh" "$INSTALL_DIR"
else
    echo "Da bo qua tai model. Dat file .basalt vao $INSTALL_DIR/models truoc khi chay."
fi
echo "Da cai Basalt vao $INSTALL_DIR. Khoi dong bang lenh"
printf '  bash %q\n' "$INSTALL_DIR/start_qwen4.sh"
