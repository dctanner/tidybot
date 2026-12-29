#!/bin/sh
set -eu
umask 077
cd "$(dirname "$0")"
[ "$(id -u)" != 0 ] && [ "$(pwd -P)" = "$HOME/tidybot/software/robot" ] || {
  echo 'Run without sudo in ~/tidybot/software/robot' >&2; exit 1;
}
node -e 'const [major,minor]=process.versions.node.split(".").map(Number);if(major<22||major===22&&minor<19) throw Error("Need Node 22.19+")'
npm ci --ignore-scripts --no-fund --no-audit
npm test
python3 -m unittest discover -s test
python3 -I read_status.py >/dev/null
mkdir -p ~/.config/systemd/user ~/.config/tidybot ~/.local/state/tidybot ~/.local/bin
chmod 700 ~/.local/state/tidybot ~/.config/tidybot
ln -sfn "$(command -v node)" ~/.local/bin/tidybot-node
install -m 600 tidybot.service ~/.config/systemd/user/tidybot.service
systemctl --user daemon-reload
systemctl --user enable tidybot.service
systemctl --user restart tidybot.service
node check.mjs
systemctl --user status tidybot.service --no-pager
