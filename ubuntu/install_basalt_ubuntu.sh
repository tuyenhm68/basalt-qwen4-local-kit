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

echo -e "\n[1/6] Kiểm tra phần cứng GPU, RAM và ổ đĩa..."
if ! command -v nvidia-smi &>/dev/null; then
    echo "[LỖI] Không tìm thấy nvidia-smi! Hãy cài NVIDIA Driver >= 580 trước."
    exit 1
fi

GPU_INFO=$(nvidia-smi --query-gpu=name,memory.total,compute_cap,driver_version --format=csv,noheader,nounits | sed -n '1p')
GPU_NAME=$(echo "$GPU_INFO" | cut -d',' -f1 | xargs)
VRAM_MB=$(echo "$GPU_INFO" | cut -d',' -f2 | xargs)
COMPUTE_CAP=$(echo "$GPU_INFO" | cut -d',' -f3 | xargs)

DRIVER=$(echo "$GPU_INFO" | cut -d',' -f4 | xargs)
if [[ ! "$VRAM_MB" =~ ^[0-9]+$ || ! "$DRIVER" =~ ^[0-9]+[.] || ${DRIVER%%.*} -lt 580 ]]; then
    echo "Không đọc được VRAM hoặc driver NVIDIA thấp hơn R580." >&2
    exit 1
fi
case "$(uname -m):$COMPUTE_CAP" in
    x86_64:12.0) echo "Basalt v0.7.3 / Blackwell / NVFP4" ;;
    x86_64:8.6) echo "Basalt-Ampere / Q4_K_S" ;;
    *) echo "Chưa có cấu hình tự động cho $GPU_NAME (compute $COMPUTE_CAP)." >&2; exit 1 ;;
esac

TOTAL_RAM_GB=$(awk '/MemTotal/ {printf "%.0f", $2/1024/1024}' /proc/meminfo)
FREE_DISK_GB=$(df -BG "$INSTALL_DIR" | awk 'NR==2 {gsub("G","",$4); print $4}')

echo "  - GPU phát hiện : $GPU_NAME (${VRAM_MB} MB VRAM | Compute ${COMPUTE_CAP})"
echo "  - RAM hệ thống  : ${TOTAL_RAM_GB} GB"
echo "  - Ổ đĩa trống   : ${FREE_DISK_GB} GB tại $INSTALL_DIR"

if [ "$FREE_DISK_GB" -lt 38 ]; then
    echo "  [CẢNH BÁO] Ổ đĩa trống dưới 38 GB. Đảm bảo đủ dung lượng cho file .basalt!"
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
    echo "Cảnh báo: dưới 8 GB VRAM có thể không đủ cho Qwen4." >&2
    MAX_CONTEXT=8192
fi

echo "  - Cấu hình chọn : Max Context=${MAX_CONTEXT} | --ple-io ${PLE_IO}"

if [[ ${1:-} == --check ]]; then exit 0; fi

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
source "$SCRIPT_DIR/python-env.sh"
echo "[2/6] Kiểm tra Python 3.12+ và venv..."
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
    find_base || { echo "Cần Python >= 3.12 có venv và ensurepip. Kiểm tra /usr/bin/python3 --version và gói python3-venv của hệ điều hành." >&2; exit 1; }
    "$PY_BIN" --version
    "$PY_BIN" -m venv "$VENV_DIR"
    venv_ready || { echo "Không khởi tạo được pip trong $VENV_DIR." >&2; exit 1; }
fi

echo "Python trong môi trường ảo: $PY_BIN ($("$PY_BIN" --version))"
echo -e "\n[3/6] Cài đặt thư viện Python & CUDA 13 Runtime Wheels..."
"$PY_BIN" -m pip install --upgrade pip
"$PY_BIN" -m pip install 'nvidia-cuda-runtime>=13,<14' 'nvidia-cublas>=13,<14'

echo "[4/6] Kiểm tra Basalt Linux x64..."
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
        *) echo "Hãy cài gói Basalt phù hợp với $GPU_NAME vào $INSTALL_DIR trước." >&2; exit 1 ;;
    esac
    tmp=$(mktemp -d)
    trap 'rm -rf -- "$tmp"' EXIT
    curl -fL --retry 3 "https://github.com/$repo/releases/download/$tag/basalt-$tag-linux-x64.tar.gz" -o "$tmp/package.tar.gz"
    echo "$hash  $tmp/package.tar.gz" | sha256sum -c -
    tar -xzf "$tmp/package.tar.gz" -C "$tmp"
    server=$(find "$tmp" -path '*/serve/server.py' -print -quit)
    [[ -n "$server" ]] || { echo "Thiếu serve/server.py" >&2; exit 1; }
    root=${server%/serve/server.py}
    for item in bin serve data tools lib requirements.txt; do
        if [[ -e "$root/$item" ]]; then cp -R "$root/$item" "$INSTALL_DIR/"; fi
    done
    if [[ -f "$root/basalt" ]]; then cp "$root/basalt" "$INSTALL_DIR/bin/"; fi
fi
chmod +x "$INSTALL_DIR/bin/basalt"
"$PY_BIN" -m pip install -r "$INSTALL_DIR/requirements.txt"

echo "[5/6] Cài script khởi động..."
for file in download_model.sh python-env.sh ask.sh start_qwen4.sh; do
    if [[ ! "$SCRIPT_DIR/$file" -ef "$INSTALL_DIR/$file" ]]; then
        install -m 755 "$SCRIPT_DIR/$file" "$INSTALL_DIR/$file"
    else
        chmod +x "$INSTALL_DIR/$file"
    fi
done
umask 077
config="$INSTALL_DIR/.basalt-config"
{
    printf 'MY_API_KEY=${MY_API_KEY:-%q}\n' "$API_KEY"
    printf 'PORT=${PORT:-%q}\n' "$PORT"
    printf 'MAX_CONTEXT=${MAX_CONTEXT:-%q}\n' "$MAX_CONTEXT"
    printf 'PLE_IO=${PLE_IO:-%q}\n' "$PLE_IO"
} > "$config"
chmod 600 "$config"
echo "[6/6] Kiểm tra model Qwen4..."
if [[ ${SKIP_MODEL_DOWNLOAD:-0} != 1 ]]; then
    bash "$INSTALL_DIR/download_model.sh" "$INSTALL_DIR"
else
    echo "Đã bỏ qua tải model. Đặt file .basalt vào $INSTALL_DIR/models trước khi chạy."
fi
echo "Đã cài Basalt vào $INSTALL_DIR. Khởi động bằng lệnh"
printf '  bash %q\n' "$INSTALL_DIR/start_qwen4.sh"
