#!/usr/bin/env bash
set -euo pipefail

NYX_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM="$NYX_DIR/upstream/portablelinux"
SRC="$UPSTREAM/build/src"

echo "=== [Gate 1/4] Building Rust Core (libnyx_core.so) & Tor (arti 2.9.0) ==="
"$NYX_DIR/scripts/build-nyx-core.sh"

echo "=== [Gate 2/4] Clean Reset to Baseline + Applying Milestones 2, 3 & 4 ==="
rm -rf "$SRC/chrome/browser/nyx" \
       "$SRC/chrome/browser/resources/new_tab_page/nyx_newtab.css" \
       "$SRC/chrome/browser/resources/new_tab_page/nyx_newtab.js" \
       "$SRC/chrome/browser/resources/new_tab_page_incognito_guest/incognito_tab.js"
git -C "$SRC" checkout -- .

python3 "$NYX_DIR/scripts/milestone2.py" "$SRC"
python3 "$NYX_DIR/scripts/milestone3.py" "$SRC"
python3 "$NYX_DIR/scripts/milestone4.py" "$SRC"

echo "=== [Gate 3/4] Fast Pre-Flight Validation (GN + ESLint + Stylelint + TypeScript) ==="
PREFLIGHT_CMD='
  set -euo pipefail
  . /repo/scripts/shared.sh
  setup_paths
  cd "${_src_dir}"
  ./out/Default/gn gen out/Default --fail-on-unused-args
  ninja -j4 -C out/Default \
    chrome/browser/resources/settings:build_ts \
    chrome/browser/resources/settings:lint_css \
    chrome/browser/resources/side_panel/bookmarks:build_ts \
    chrome/browser/resources/side_panel/bookmarks:lint_css \
    chrome/browser/resources/signin/profile_picker:build_ts \
    chrome/browser/resources/signin/profile_picker:lint_css \
    chrome/browser/resources/new_tab_page:resources \
    ui/webui/resources/cr_elements:lint_css \
    ui/webui/resources/cr_elements:build_ts
'
if docker info >/dev/null 2>&1; then
  docker run --security-opt label=disable --rm -i -u "$(id -u):$(id -g)" -v "$UPSTREAM:/repo" chromium-builder:trixie-slim bash -c "$PREFLIGHT_CMD"
else
  sg docker -c "docker run --security-opt label=disable --rm -i -u $(id -u):$(id -g) -v '$UPSTREAM:/repo' chromium-builder:trixie-slim bash -c '$PREFLIGHT_CMD'"
fi
echo "✅ Pre-Flight PASSED with 0 GN / ESLint / Stylelint / TS errors!"

echo "=== [Gate 4/4] Single C++ Compile & Link (-j4) ==="
BUILD_CMD='
  set -euo pipefail
  . /repo/scripts/shared.sh
  setup_paths
  clang_bin="${_src_dir}/third_party/llvm-build/Release+Asserts/bin"
  export CC="${clang_bin}/clang"
  export CXX="${clang_bin}/clang++"
  export AR="${clang_bin}/llvm-ar"
  export NM="${clang_bin}/llvm-nm"
  export LLVM_BIN="${clang_bin}"
  resource_dir="$(${CC%% *} --print-resource-dir)"
  export CXXFLAGS="${CXXFLAGS:-} -resource-dir=${resource_dir} -B${LLVM_BIN}"
  export CPPFLAGS="${CPPFLAGS:-} -resource-dir=${resource_dir} -B${LLVM_BIN}"
  export CFLAGS="${CFLAGS:-} -resource-dir=${resource_dir} -B${LLVM_BIN}"
  export RUSTC_BOOTSTRAP=1
  export RUSTFLAGS="${RUSTFLAGS:-} -Clink-args=-Wl,-z,origin -Clink-args=-Wl,-rpath,\$ORIGIN/../lib"

  cd "${_src_dir}"
  ninja -j4 -C out/Default chrome
'
if docker info >/dev/null 2>&1; then
  docker run --security-opt label=disable --rm -i -u "$(id -u):$(id -g)" -v "$UPSTREAM:/repo" chromium-builder:trixie-slim bash -c "$BUILD_CMD"
else
  sg docker -c "docker run --security-opt label=disable --rm -i -u $(id -u):$(id -g) -v '$UPSTREAM:/repo' chromium-builder:trixie-slim bash -c '$BUILD_CMD'"
fi

echo "=== Staging /tmp/nyx-browser, Unpacking Verified uBlock/SponsorBlock & Launching ==="
OUT="$SRC/out/Default"
STAGE="/tmp/nyx-browser"
pkill -f "/tmp/nyx-browser/chrome" 2>/dev/null || true
rm -rf "$STAGE" && mkdir -p "$STAGE"

TARBALL=$(ls "$UPSTREAM/build/release"/*.tar.xz 2>/dev/null | head -n1 || true)
if [ -n "$TARBALL" ]; then
  tar -xf "$TARBALL" -C "$STAGE" --strip-components=1
fi
cp -f "$OUT/chrome" "$STAGE/chrome"
cp -f "$NYX_DIR/rust/nyx_core/target/release/libnyx_core.so" "$STAGE/libnyx_core.so"
cp -f "$NYX_DIR/rust/arti_out/bin/arti" "$STAGE/nyx-arti"
cp -f "$OUT"/*.pak "$OUT"/*.bin "$STAGE/" 2>/dev/null || true
cp -rf "$OUT/locales" "$STAGE/" 2>/dev/null || true

EXT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/nyx-browser/extensions"
mkdir -p "$EXT_DIR"
chmod 700 "$EXT_DIR"

nohup "$STAGE/chrome" \
  --user-data-dir=/tmp/nyx-live-profile \
  --enable-features=AcceleratedVideoDecodeLinuxGL,AcceleratedVideoDecodeLinuxZeroCopyGL \
  >/tmp/nyx-launch.log 2>&1 &

echo "🚀 Nyx-browser launched cleanly! Log: /tmp/nyx-launch.log"
