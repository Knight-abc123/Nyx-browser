#!/usr/bin/env bash
set -euo pipefail

NYX_DIR="$HOME/Nyx-browser"
UPSTREAM="$NYX_DIR/upstream/portablelinux"
SRC="$UPSTREAM/build/src"
OUT="$SRC/out/Default"
STAGE="/tmp/nyx-browser"

echo "=== [Gate 1/4] Building Rust Core (libnyx_core.so) & Tor Proxy (nyx_arti_proxy) ==="
"$NYX_DIR/scripts/build-nyx-core.sh"

echo "=== [Gate 2/4] Clean Reset to Git Baseline + Applying M2, M3, M4, M5 & M6 ==="
rm -rf "$SRC/chrome/browser/nyx" \
       "$SRC/chrome/browser/resources/new_tab_page/nyx_newtab.css" \
       "$SRC/chrome/browser/resources/new_tab_page/nyx_newtab.js" \
       "$SRC/chrome/browser/resources/new_tab_page_incognito_guest/incognito_tab.js" \
       "$SRC/chrome/browser/ui/views/location_bar/nyx_tor_circuit_bubble.h" \
       "$SRC/chrome/browser/ui/views/location_bar/nyx_tor_circuit_bubble.cc"
git -C "$SRC" checkout -- .

python3 "$NYX_DIR/scripts/milestone2.py" "$SRC"
python3 "$NYX_DIR/scripts/milestone3.py" "$SRC"
python3 "$NYX_DIR/scripts/milestone4.py" "$SRC"
python3 "$NYX_DIR/scripts/milestone5_polish_tor_metadata.py" "$SRC"
python3 "$NYX_DIR/scripts/milestone6_fix.py" "$SRC"

echo "=== [Gate 3/4] Fast Pre-Flight Validation (GN + WebUI Lint/TS) ==="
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
    chrome/browser/resources/downloads:build_ts \
    chrome/browser/resources/downloads:lint_css \
    chrome/browser/resources/history:build_ts \
    chrome/browser/resources/history:lint_css \
    chrome/browser/resources/extensions:build_ts \
    chrome/browser/resources/extensions:lint_css \
    chrome/browser/resources/tab_search:build_ts \
    chrome/browser/resources/tab_search:lint_css \
    chrome/browser/resources/new_tab_page:resources \
    ui/webui/resources/cr_elements:lint_css \
    ui/webui/resources/cr_elements:build_ts
'
if docker info >/dev/null 2>&1; then
  docker run --security-opt label=disable --rm -i -u "$(id -u):$(id -g)" -v "$UPSTREAM:/repo" chromium-builder:trixie-slim bash -c "$PREFLIGHT_CMD"
else
  sg docker -c "docker run --security-opt label=disable --rm -i -u $(id -u):$(id -g) -v '$UPSTREAM:/repo' chromium-builder:trixie-slim bash -c '$PREFLIGHT_CMD'"
fi
echo "✅ Pre-Flight Gate PASSED!"

echo "=== [Gate 4/4] Compiling C++ & Linking Final Chrome (-j4) ==="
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

echo "=== Verifying Symbols & Staging /tmp/nyx-browser ==="
strings "$OUT/chrome" | grep -q "NyxTorChipButton" || { echo "❌ NyxTorChipButton missing from chrome!"; exit 1; }
strings "$OUT/chrome" | grep -q "AttachPrefSync" || { echo "❌ AttachPrefSync missing from chrome!"; exit 1; }
nm -D "$NYX_DIR/rust/nyx_core/target/release/libnyx_core.so" | grep -q "nyx_strip_file_metadata" || { echo "❌ nyx_strip_file_metadata missing!"; exit 1; }

pkill -f "/tmp/nyx-browser/chrome" 2>/dev/null || true
sleep 1
rm -rf "$STAGE" && mkdir -p "$STAGE"
TARBALL=$(ls "$UPSTREAM/build/release"/*.tar.xz 2>/dev/null | head -n1 || true)
[ -n "$TARBALL" ] && tar -xf "$TARBALL" -C "$STAGE" --strip-components=1
cp -f "$OUT/chrome" "$STAGE/chrome"
cp -f "$OUT"/*.pak "$OUT"/*.bin "$STAGE/" 2>/dev/null || true
cp -rf "$OUT/locales" "$STAGE/" 2>/dev/null || true
cp -f "$NYX_DIR/rust/nyx_core/target/release/libnyx_core.so" "$STAGE/libnyx_core.so"
cp -f "$NYX_DIR/rust/nyx_arti_proxy/target/release/nyx_arti_proxy" "$STAGE/nyx-arti-proxy"
[ -x "$NYX_DIR/rust/arti_out/bin/arti" ] && cp -f "$NYX_DIR/rust/arti_out/bin/arti" "$STAGE/nyx-arti"
chmod +x "$STAGE/chrome" "$STAGE/nyx-arti-proxy"

echo "=== Running libnyx_core.so Security Tests & Launching Nyx ==="
"$NYX_DIR/scripts/verify_and_audit.sh"

# Re-launch with full Fedora Wayland hardware flags (verify_and_audit also launches, ensure clean Wayland flags)
pkill -f "/tmp/nyx-browser/chrome" 2>/dev/null || true
sleep 1
EXT_DIR="${XDG_CONFIG_HOME:-$HOME/.config}/nyx-browser/extensions"
EXTRA_FLAGS=()
if [ -f "$EXT_DIR/ublock_origin/manifest.json" ] && [ -f "$EXT_DIR/sponsorblock/manifest.json" ]; then
  EXTRA_FLAGS+=(--load-extension="$EXT_DIR/ublock_origin,$EXT_DIR/sponsorblock")
fi

nohup "$STAGE/chrome" \
  --user-data-dir=/tmp/nyx-live-profile \
  --ozone-platform-hint=auto \
  --disable-features=Vulkan \
  --enable-features=AcceleratedVideoDecodeLinuxGL,VaapiVideoDecoder,CanvasOopRasterization \
  --enable-gpu-rasterization \
  --enable-zero-copy \
  --ignore-gpu-blocklist \
  "${EXTRA_FLAGS[@]}" \
  >/tmp/nyx-launch.log 2>&1 &

echo "🚀 Nyx-browser built, verified, and launched! (Terminal remains open; log: /tmp/nyx-launch.log)"
