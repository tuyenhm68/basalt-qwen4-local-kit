#!/usr/bin/env bash
if [ -z "${BASH_VERSION:-}" ]; then exec bash "$0" "$@"; fi
set -euo pipefail
here=$(CDPATH='' cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd -P)
installer="$here/ubuntu/install_basalt_ubuntu.sh"
if [[ ! -f "$installer" ]]; then
    echo '[LOI] Thieu bo cai. Hay giai nen day du repo.' >&2
    exit 1
fi
exec bash "$installer" "$@"
