#!/usr/bin/env bash
set -eu
root=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd)
exec bash "$root/ubuntu/install_basalt_ubuntu.sh" "$@"
