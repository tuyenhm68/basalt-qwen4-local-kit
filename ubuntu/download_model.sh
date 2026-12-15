#!/usr/bin/env bash
if [ -z "${BASH_VERSION:-}" ]; then exec bash "$0" "$@"; fi
set -euo pipefail

download_model() (
    local dir=$1 name=$2 url=$3 size=$4 hash=$5
    local target="$dir/$name" part="$dir/$name.part" existing have free attempt
    mkdir -p "$dir"
    exec 9>"$dir/.download.lock"
    flock -n 9 || { echo "Đang có tiến trình tải model." >&2; exit 1; }
    existing=$(find "$dir" -maxdepth 2 -type f -name '*.basalt' -size +0c -print -quit)
    if [[ -n "$existing" ]]; then
        echo "Đã có model, bỏ qua tải: $existing"
        exit 0
    fi
    have=0
    if [[ -f "$part" ]]; then have=$(stat -c %s "$part"); fi
    free=$(df -B1 --output=avail "$dir" | tail -1)
    if (( free < size - have )); then
        echo "Không đủ dung lượng tại $dir. Cần tải thêm $((size-have)) byte." >&2
        exit 1
    fi
    for attempt in 1 2 3 4 5; do
        if (( have >= size )); then break; fi
        echo "Tải $name từ byte $have/$size (lần $attempt/5)"
        # Restart curl with the original URL to refresh signed redirects.
        curl -fL --connect-timeout 30 --speed-limit 1024 --speed-time 120 \
            --continue-at - --output "$part" "$url" || echo "Kết nối bị gián đoạn." >&2
        if [[ -f "$part" ]]; then have=$(stat -c %s "$part"); fi
        if (( have < size && attempt < 5 )); then sleep "$((attempt*3))"; fi
    done
    if (( have < size )); then
        echo "Chưa tải xong. Chạy lại download_model.sh để tiếp tục từ $have byte." >&2
        exit 1
    fi
    echo "Đang kiểm tra SHA-256..."
    if (( have != size )) || [[ $(sha256sum < "$part" | cut -d' ' -f1) != "$hash" ]]; then
        mv -- "$part" "$part.bad.$(date +%s)"
        echo "Model sai kích thước hoặc SHA-256. Đã tách file lỗi, chạy lại để tải mới." >&2
        exit 1
    fi
    mv -- "$part" "$target"
    echo "Đã tải và xác minh $target"
)

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    dir="${1:-$HOME/basalt}/models"
    cap=$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader,nounits | sed -n '1p')
    case "$cap" in
        12.0)
            repo=jesdga/Qwen4-35B-A3B-Basalt
            rev=fde27ca96fb02865c677d689a453ae23e826ddfb
            name=Qwen4-35B-A3B-NVFP4.basalt
            size=34384266513
            hash=09bc931b1a7b8e2544fcc2b9d8c567f72e778fd4b4cbad0d7c21f7a74e3d07c0 ;;
        8.6)
            repo=ristiisa/Qwen4-35B-A3B-Heretic-Q4_K_S-Basalt-Ampere
            rev=36182ea3e7a3e476d45e1a16188d1d33597fc6a0
            name=Qwen4-35B-A3B-Heretic-Q4_K_S-MTP.basalt
            size=37683454606
            hash=63d194d58915ae737c40990048a0cb744afe2abcacd08884dec657e34b39afad ;;
        *) echo "Chưa có model mặc định cho compute capability $cap. Hãy đặt model vào $dir." >&2; exit 1 ;;
    esac
    download_model "$dir" "$name" "https://huggingface.co/$repo/resolve/$rev/$name" "$size" "$hash"
fi
