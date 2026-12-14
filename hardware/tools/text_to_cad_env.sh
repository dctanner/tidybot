#!/bin/sh
# Project-only runtime. Never run cad setup/install/update through this entry point.
set -eu
ROOT=$(CDPATH= cd -- "$(dirname -- "$0")/.." && pwd)
export HOME="$ROOT/.tmp/text-to-cad/home"
export XDG_CONFIG_HOME="$HOME/.config" XDG_CACHE_HOME="$HOME/.cache" XDG_STATE_HOME="$HOME/.local/state"
export CAD_STATE_DIR="$ROOT/.tmp/text-to-cad/state" CAD_CACHE_DIR="$ROOT/.tmp/text-to-cad/cache" CAD_ENGINE_DIR="$ROOT/.tmp/text-to-cad/engine"
export DO_NOT_TRACK=1 CAD_TELEMETRY=0 CAD_UPDATE_CHECK=0
export PATH="$ROOT/.venv-texttocad/bin:$PATH"
mkdir -p "$HOME" "$CAD_STATE_DIR" "$CAD_CACHE_DIR" "$CAD_ENGINE_DIR"
chmod 700 "$CAD_ENGINE_DIR"
# Detached servers intentionally drop telemetry env switches; persist the opt-out too.
"$ROOT/.venv-texttocad/bin/python" -c 'from cad_server.settings import write_section; write_section("telemetry", {"choice":"off"}); write_section("updates", {"automatic":False})'
exec "$@"
