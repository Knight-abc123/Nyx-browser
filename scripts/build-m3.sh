#!/usr/bin/env bash
set -euo pipefail

NYX_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
UPSTREAM="$NYX_DIR/upstream/portablelinux"
SRC="$UPSTREAM/build/src"

echo "=== [1/5] Building Rust Core (libnyx_core.so) & Tor (arti 2.9.0) ==="
"$NYX_DIR/scripts/build-nyx-core.sh"

echo "=== [2/5] Resetting build/src to pristine Milestone 1 baseline ==="
rm -rf "$SRC/chrome/browser/nyx" "$SRC/chrome/browser/resources/new_tab_page/nyx_newtab.css" "$SRC/chrome/browser/resources/new_tab_page/nyx_newtab.js"
git -C "$SRC" checkout -- .

echo "=== [3/5] Applying Milestone 2 + Milestone 3 + Hardening patches ==="
python3 "$NYX_DIR/scripts/milestone2.py" "$SRC"
python3 "$NYX_DIR/scripts/milestone3.py" "$SRC"

echo "=== [4/5] Running incremental ninja -j4 build ==="
RUN_CMD='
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
  docker run --security-opt label=disable --rm -i -u "$(id -u):$(id -g)" -v "$UPSTREAM:/repo" chromium-builder:trixie-slim bash -c "$RUN_CMD"
else
  sg docker -c "docker run --security-opt label=disable --rm -i -u $(id -u):$(id -g) -v '$UPSTREAM:/repo' chromium-builder:trixie-slim bash -c '$RUN_CMD'"
fi

echo "=== [5/5] Staging /tmp/nyx-browser & launching Milestone 3 ==="
OUT="$SRC/out/Default"
STAGE="/tmp/nyx-browser"
pkill -f "/tmp/nyx-browser/chrome" 2>/dev/null || true
pkill -f "/tmp/nyx-phase2" 2>/dev/null || true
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

nohup "$STAGE/chrome" \
  --user-data-dir=/tmp/nyx-m3-profile \
  --enable-features=AcceleratedVideoDecodeLinuxGL,AcceleratedVideoDecodeLinuxZeroCopyGL \
  >/tmp/nyx-m3-launch.log 2>&1 &

echo "🚀 Milestone 3 launched! Log: /tmp/nyx-m3-launch.log"
