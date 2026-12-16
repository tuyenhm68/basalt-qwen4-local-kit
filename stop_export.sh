#!/usr/bin/env bash
set -eu
here=$(CDPATH='' cd -- "$(dirname -- "$0")" && pwd -P)
exec bash "$here/export_url.sh" stop
