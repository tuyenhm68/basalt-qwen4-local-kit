#!/usr/bin/env bash
set -euo pipefail
installer="$(dirname "$0")/../ubuntu/install_basalt_ubuntu.sh"
nvidia-smi() { echo "NVIDIA GeForce RTX $GPU, $MEM, 12.0, 590.00"; }
uname() { echo x86_64; }
export -f nvidia-smi uname
for row in "5050 8192 32768" "5060 8192 32768" "5070 12288 65536" "5080 16384 65536" "5090 32768 204800"; do
    read -r GPU MEM CTX <<< "$row"
    export GPU MEM
    result=$(bash "$installer" --check)
    [[ $result == *Blackwell* && $result == *"Max Context=$CTX "* ]]
    echo "PASS RTX $GPU"
done
nvidia-smi() { echo "$BAD_GPU"; }
export -f nvidia-smi
for BAD_GPU in "RTX 5050, 8192, 12.0, 570.01" "Unknown, 8192, 7.5, 590.00"; do
    export BAD_GPU
    if bash "$installer" --check >/dev/null 2>&1; then exit 1; fi
    echo "PASS rejected $BAD_GPU"
done
