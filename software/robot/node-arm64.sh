#!/bin/sh
# Install an official Node 24 LTS release under the current user's home, never /usr.
set -eu
[ "$(uname -s):$(uname -m)" = Linux:aarch64 ] && [ "$(id -u)" != 0 ] || {
  echo 'For an unprivileged Raspberry Pi OS 64-bit account only.' >&2; exit 1;
}
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
base=https://nodejs.org/dist/latest-v24.x
curl --proto '=https' -fsS "$base/SHASUMS256.txt" -o sums
awk '$2 ~ /^node-v24\.[0-9]+\.[0-9]+-linux-arm64\.tar\.xz$/' sums >selected
[ "$(wc -l < selected)" -eq 1 ]
archive=$(awk '{print $2}' selected)
curl --proto '=https' -fsS "$base/$archive" -o "$archive"
sha256sum --check selected
mkdir -p "$HOME/.local/opt"
tar -xJf "$archive" -C "$HOME/.local/opt"
ln -sfn "$HOME/.local/opt/${archive%.tar.xz}" "$HOME/.local/opt/tidybot-node"
"$HOME/.local/opt/tidybot-node/bin/node" -v
