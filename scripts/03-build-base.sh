#!/usr/bin/env bash
set -euo pipefail

NYX_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM="$NYX_DIR/upstream/portablelinux"

cd "$UPSTREAM"
git checkout -- flags.linux.gn scripts/

echo "=== [1/4] Configuring flags.linux.gn (16 GB RAM safe + lld + VA-API) ==="
sed -i '/^is_official_build=true$/d' flags.linux.gn
cat << 'GN_APPEND' >> flags.linux.gn

# --- Nyx-browser Milestone 1 flags ---
is_official_build=false
use_thin_lto=false
use_mold=false
use_lld=true
symbol_level=0
blink_symbol_level=0
v8_symbol_level=0
concurrent_links=1
use_vaapi=true
enable_widevine=true
GN_APPEND

echo "=== [2/4] Making docker-build.sh & shared.sh Fedora/Nyx ready ==="
sed -i 's/docker run /docker run --security-opt label=disable /g' scripts/docker-build.sh
cp "$NYX_DIR/scripts/patch_nyx.py" "$UPSTREAM/patch_nyx.py"

python3 - << 'PY_PATCH'
from pathlib import Path

shared_sh = Path("scripts/shared.sh")
txt = shared_sh.read_text(encoding="utf-8")
if "patch_nyx.py" not in txt:
    txt = txt.replace(
        'gn_gen() {\n\tcd "${_src_dir}"',
        'gn_gen() {\n\tpython3 "${_root}/patch_nyx.py" "${_src_dir}"\n\tcd "${_src_dir}"',
        1,
    )
txt = txt.replace(
    "ninja -C out/Default chrome chromedriver",
    "ninja -j4 -C out/Default chrome chromedriver",
)
shared_sh.write_text(txt, encoding="utf-8")
PY_PATCH

echo "=== [3/4] Running Milestone 1 container compile (3-6 hours; safe -j4) ==="
if docker info >/dev/null 2>&1; then
  ./scripts/docker-build.sh
  if [ -f package/docker-package.sh ]; then
    sed -i 's/docker run /docker run --security-opt label=disable /g' package/docker-package.sh
    ./package/docker-package.sh
  fi
else
  sg docker -c "./scripts/docker-build.sh"
  if [ -f package/docker-package.sh ]; then
    sed -i 's/docker run /docker run --security-opt label=disable /g' package/docker-package.sh
    sg docker -c "./package/docker-package.sh"
  fi
fi

echo "=== [4/4] Creating clean Git baseline snapshot inside build/src ==="
SRC="$UPSTREAM/build/src"
if [ -d "$SRC" ] && [ ! -d "$SRC/.git" ]; then
  cd "$SRC"
  cat << 'SRC_IGNORE' > .gitignore
out/
rustup/
crubit/
third_party/llvm-build/
third_party/rust-toolchain/
third_party/node/
third_party/gperf/
third_party/dawn/
third_party/typescript/
buildtools/
build/linux/*sysroot*
.*.stamp
SRC_IGNORE
  git init -b baseline
  git add -A
  git commit -m "baseline: ungoogled-chromium 159.0.8154.58-2 + SearXNG M1"
fi

echo "✅ Milestone 1 complete! Release files:"
ls -lh "$UPSTREAM/build/release/"
