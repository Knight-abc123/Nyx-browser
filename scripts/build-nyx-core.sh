#!/usr/bin/env bash
set -euo pipefail

NYX_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
export PATH="$HOME/.cargo/bin:$PATH"

echo "=== [1/3] Building nyx_arti_proxy (arti-client 0.49 Tor + Circuit/Country Control) ==="
cd "$NYX_DIR/rust/nyx_arti_proxy"
cargo build --release

echo "=== [2/3] Building libnyx_core.so ==="
cd "$NYX_DIR/rust/nyx_core"
cargo build --release

echo "=== [3/3] Pre-seeding Adblock filter lists (0700) ==="
ADBLOCK_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/nyx-browser/adblock"
mkdir -p "$ADBLOCK_DIR"
chmod 700 "${XDG_CONFIG_HOME:-$HOME/.config}/nyx-browser" "$ADBLOCK_DIR"
if [ ! -f "$ADBLOCK_DIR/easylist.txt" ]; then
  curl -fsSL --max-time 25 -o "$ADBLOCK_DIR/easylist.txt" "https://easylist.to/easylist/easylist.txt" || true
  curl -fsSL --max-time 25 -o "$ADBLOCK_DIR/easyprivacy.txt" "https://easylist.to/easylist/easyprivacy.txt" || true
  curl -fsSL --max-time 25 -o "$ADBLOCK_DIR/ubo_filters.txt" "https://ublockorigin.github.io/uAssets/filters/filters.txt" || true
  curl -fsSL --max-time 25 -o "$ADBLOCK_DIR/ubo_privacy.txt" "https://ublockorigin.github.io/uAssets/filters/privacy.txt" || true
  date +%s > "$ADBLOCK_DIR/.last_update"
fi

ls -lh "$NYX_DIR/rust/nyx_core/target/release/libnyx_core.so" "$NYX_DIR/rust/nyx_arti_proxy/target/release/nyx_arti_proxy"
