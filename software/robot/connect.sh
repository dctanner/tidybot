#!/bin/sh
# Run on the Roam machine; no TCP listener or public port.
set -eu
umask 077
if [ "$#" = 0 ]; then
    set -- "$(cat "$HOME/.config/tidybot/tunnel-target")"
fi
[ $# = 1 ] || { echo 'usage: ./connect.sh user@hostname' >&2; exit 1; }
remote=$(ssh -T -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=6 -- "$1" 'printf "%s" "$HOME"')
case "$remote" in ''|*[!a-zA-Z0-9./_-]*) echo 'Unexpected remote home directory' >&2; exit 1;; esac
mkdir -p "$HOME/.local/state/tidybot"
chmod 700 "$HOME/.local/state/tidybot"
local_sock=$HOME/.local/state/tidybot/roam.sock
if [ -S "$local_sock" ]; then
  python3 - "$local_sock" <<'PY'
import socket, sys, os
with socket.socket(socket.AF_UNIX) as sock:
    try:
        sock.connect(sys.argv[1])
    except ConnectionRefusedError:
        os.unlink(sys.argv[1])
    else:
        sys.exit('A robot tunnel already exists. Stop it first.')
PY
fi
exec ssh -NT -o BatchMode=yes -o StrictHostKeyChecking=yes -o ConnectTimeout=6 -o ExitOnForwardFailure=yes -o ServerAliveInterval=4 -o ServerAliveCountMax=2 \
    -L "$local_sock:$remote/.local/state/tidybot/server.sock" -- "$1"
