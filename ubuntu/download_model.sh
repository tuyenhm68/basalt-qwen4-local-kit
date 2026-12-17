#!/usr/bin/env bash
if [ -z "${BASH_VERSION:-}" ]; then exec bash "$0" "$@"; fi
set -euo pipefail

download_model() (
    local dir=$1 name=$2 url=$3 size=$4 hash=$5
    local target="$dir/$name" part="$dir/$name.part" existing have free attempt
    mkdir -p "$dir"
    exec 9>"$dir/.download.lock"
    flock -n 9 || { echo "Dang co tien trinh tai model." >&2; exit 1; }
    existing=$(find "$dir" -maxdepth 2 -type f -name '*.basalt' -size +0c -print -quit)
    if [[ -n "$existing" ]]; then
        echo "Da co model, bo qua tai: $existing"
        exit 0
    fi
    have=0
    if [[ -f "$part" ]]; then have=$(stat -c %s "$part"); fi
    free=$(df -B1 --output=avail "$dir" | tail -1)
    if (( free < size - have )); then
        echo "Khong du dung luong tai $dir. Can tai them $((size-have)) byte." >&2
        exit 1
    fi
    for attempt in 1 2 3 4 5; do
        if (( have >= size )); then break; fi
        echo "Tai $name tu byte $have/$size (lan $attempt/5)"
        # Restart curl with the original URL to refresh signed redirects.
        curl -q -fL --proto "=https" --connect-timeout 30 --speed-limit 1024 --speed-time 120 \
            --continue-at - --output "$part" "$url" || echo "Ket noi bi gian doan." >&2
        if [[ -f "$part" ]]; then have=$(stat -c %s "$part"); fi
        if (( have < size && attempt < 5 )); then sleep "$((attempt*3))"; fi
    done
    if (( have < size )); then
        echo "Chua tai xong. Chay lai bo cai de tiep tuc tu $have byte." >&2
        exit 1
    fi
    echo "Dang kiem tra SHA-256..."
    if (( have != size )) || [[ $(sha256sum < "$part" | cut -d' ' -f1) != "$hash" ]]; then
        mv -- "$part" "$part.bad.$(date +%s)"
        echo "Model sai kich thuoc hoac SHA-256. Da tach file loi, chay lai de tai moi." >&2
        exit 1
    fi
    mv -- "$part" "$target"
    echo "Da tai va xac minh $target"
)

if [[ "${BASH_SOURCE[0]}" == "$0" ]]; then
    here=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
    if [[ -n ${1:-} ]]; then
        dir="$1/models"
    else
        source "$here/python-env.sh"
        dir="$(basalt_default_root "$here")/models"
    fi
    cap=$(nvidia-smi --query-gpu=compute_cap --format=csv,noheader,nounits | sed -n '1p')
    case "$cap" in
        8.9|12.0)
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
        *) echo "Chua co model mac dinh cho compute capability $cap. Hay dat model vao $dir." >&2; exit 1 ;;
    esac
    download_model "$dir" "$name" "https://huggingface.co/$repo/resolve/$rev/$name" "$size" "$hash"
fi
