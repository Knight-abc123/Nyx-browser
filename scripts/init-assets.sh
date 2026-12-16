#!/usr/bin/env bash
set -euo pipefail

NYX_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$NYX_DIR"
mkdir -p ui/icon/dark ui/icon/light ui/icon/favicon ui/icon/android/{values,values-night,drawable,mipmap-anydpi-v26}
mkdir -p ui/theme ui/newtab ui/onboarding docs

# 1. Exact Mosaic Quarter Icons + Transparent Gear & Home Favicons
python3 - << 'PY_ICONS'
import math
from pathlib import Path
import subprocess
from PIL import Image, ImageDraw

ICON_DIR = Path("ui/icon")
RECTS = [
    (81.25, 81.25, 47.04, 101.63, 6.00),
    (149.28, 79.93, 3.93, 104.26, 1.31),
    (174.20, 81.25, 163.60, 36.71, 6.00),
    (360.10, 81.25, 70.65, 120.81, 6.00),
    (174.20, 138.79, 163.60, 63.27, 6.00),
    (81.25, 205.18, 70.65, 120.81, 6.00),
    (174.20, 224.36, 97.20, 101.63, 6.00),
    (293.71, 224.36, 137.04, 5.73, 1.91),
    (293.71, 250.92, 137.04, 179.83, 6.00),
    (81.25, 348.30, 89.83, 82.45, 6.00),
    (193.38, 348.30, 78.02, 82.45, 6.00),
]

def svg_rects(stroke_color: str) -> str:
    return "\n".join(
        f'  <rect x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx:.2f}" fill="none" stroke="{stroke_color}" stroke-width="10.5"/>'
        for x, y, w, h, rx in RECTS
    )

(ICON_DIR / "nyx-icon-dark.svg").write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">\n'
    f'  <rect x="1" y="1" width="510" height="510" rx="114" fill="#09090b"/>\n'
    f'{svg_rects("#ffffff")}\n</svg>\n', encoding="utf-8"
)
(ICON_DIR / "nyx-icon-light.svg").write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">\n'
    f'  <rect x="1" y="1" width="510" height="510" rx="114" fill="#ffffff" stroke="#e4e4e7" stroke-width="2"/>\n'
    f'{svg_rects("#09090b")}\n</svg>\n', encoding="utf-8"
)
adaptive_tiles = "\n".join(
    f'  <rect class="tile" x="{x:.2f}" y="{y:.2f}" width="{w:.2f}" height="{h:.2f}" rx="{rx:.2f}"/>'
    for x, y, w, h, rx in RECTS
)
(ICON_DIR / "nyx-icon.svg").write_text(
    f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 512 512" width="512" height="512">\n'
    f'  <style>\n'
    f'    .bg {{ fill: #09090b; }}\n'
    f'    .tile {{ fill: none; stroke: #ffffff; stroke-width: 10.5; }}\n'
    f'    @media (prefers-color-scheme: light) {{ .bg {{ fill: #ffffff; stroke: #e4e4e7; stroke-width: 2; }} .tile {{ stroke: #09090b; }} }}\n'
    f'  </style>\n'
    f'  <rect class="bg" x="1" y="1" width="510" height="510" rx="114"/>\n'
    f'{adaptive_tiles}\n</svg>\n', encoding="utf-8"
)

for mode in ("dark", "light"):
    for sz in (16, 24, 32, 48, 64, 128, 256, 512):
        subprocess.run(
            ["rsvg-convert", "-w", str(sz), "-h", str(sz), str(ICON_DIR / f"nyx-icon-{mode}.svg"), "-o", str(ICON_DIR / mode / f"product_logo_{sz}.png")],
            check=True,
        )

# Pure alpha-mask Gear & Home favicons (renders black in Light mode, white in Dark mode)
def save_alpha_mask(mask_fn, size: int, out_path: Path):
    ss = max(size * 6, 192)
    mask = Image.new("L", (ss, ss), 0)
    mask_fn(ImageDraw.Draw(mask), ss)
    alpha = mask.resize((size, size), Image.Resampling.LANCZOS)
    rgba = Image.new("RGBA", (size, size), (250, 250, 250, 0))
    rgba.putalpha(alpha)
    rgba.save(out_path)

def draw_gear(d, ss):
    c = ss / 2.0
    for i in range(8):
        ang = i * math.pi / 4.0
        r1, r2, hw = ss * 0.25, ss * 0.43, ss * 0.068
        dx, dy = math.cos(ang), math.sin(ang)
        px, py = -dy, dx
        d.polygon([
            (c + dx*r1 + px*hw, c + dy*r1 + py*hw),
            (c + dx*r2 + px*hw*0.8, c + dy*r2 + py*hw*0.8),
            (c + dx*r2 - px*hw*0.8, c + dy*r2 - py*hw*0.8),
            (c + dx*r1 - px*hw, c + dy*r1 - py*hw),
        ], fill=255)
    d.ellipse([c - ss*0.32, c - ss*0.32, c + ss*0.32, c + ss*0.32], fill=255)
    d.ellipse([c - ss*0.135, c - ss*0.135, c + ss*0.135, c + ss*0.135], fill=0)

def draw_home(d, ss):
    s = ss / 24.0
    d.polygon([
        (3.0*s, 11.5*s), (12.0*s, 3.8*s), (21.0*s, 11.5*s),
        (18.5*s, 11.5*s), (18.5*s, 20.0*s), (5.5*s, 20.0*s), (5.5*s, 11.5*s),
    ], fill=255)
    d.rectangle([9.8*s, 13.8*s, 14.2*s, 20.2*s], fill=0)

for sz in (16, 32):
    save_alpha_mask(draw_gear, sz, ICON_DIR / "favicon" / f"gear_{sz}.png")
    save_alpha_mask(draw_home, sz, ICON_DIR / "favicon" / f"home_{sz}.png")

# Android adaptive + Material You <monochrome> icon XMLs
a_dir = ICON_DIR / "android"
(a_dir / "values/ic_launcher_colors.xml").write_text('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="nyx_icon_bg">#FFFFFF</color>\n    <color name="nyx_icon_fg">#09090B</color>\n</resources>\n')
(a_dir / "values-night/ic_launcher_colors.xml").write_text('<?xml version="1.0" encoding="utf-8"?>\n<resources>\n    <color name="nyx_icon_bg">#09090B</color>\n    <color name="nyx_icon_fg">#FFFFFF</color>\n</resources>\n')
(a_dir / "drawable/ic_launcher_background.xml").write_text('<?xml version="1.0" encoding="utf-8"?>\n<shape xmlns:android="http://schemas.android.com/apk/res/android" android:shape="rectangle">\n    <solid android:color="@color/nyx_icon_bg"/>\n</shape>\n')
(a_dir / "mipmap-anydpi-v26/ic_launcher.xml").write_text('<?xml version="1.0" encoding="utf-8"?>\n<adaptive-icon xmlns:android="http://schemas.android.com/apk/res/android">\n    <background android:drawable="@drawable/ic_launcher_background"/>\n    <foreground android:drawable="@drawable/ic_launcher_foreground"/>\n    <monochrome android:drawable="@drawable/ic_launcher_monochrome"/>\n</adaptive-icon>\n')

scale = 60.0 / 352.0
paths_fg, paths_mono = [], []
for x, y, w, h, _ in RECTS:
    ax = 24.0 + (x - 81.25) * scale
    ay = 24.0 + (y - 81.25) * scale
    aw = max(0.8, w * scale)
    ah = max(0.8, h * scale)
    d = f"M{ax:.2f},{ay:.2f} h{aw:.2f} v{ah:.2f} h{-aw:.2f} Z"
    paths_fg.append(f'    <path android:pathData="{d}" android:strokeWidth="1.9" android:strokeColor="@color/nyx_icon_fg" android:fillColor="#00000000"/>')
    paths_mono.append(f'    <path android:pathData="{d}" android:strokeWidth="1.9" android:strokeColor="#000000" android:fillColor="#00000000"/>')

vec_hdr = '<?xml version="1.0" encoding="utf-8"?>\n<vector xmlns:android="http://schemas.android.com/apk/res/android"\n    android:width="108dp"\n    android:height="108dp"\n    android:viewportWidth="108"\n    android:viewportHeight="108">\n'
(a_dir / "drawable/ic_launcher_foreground.xml").write_text(vec_hdr + "\n".join(paths_fg) + "\n</vector>\n")
(a_dir / "drawable/ic_launcher_monochrome.xml").write_text(vec_hdr + "\n".join(paths_mono) + "\n</vector>\n")
PY_ICONS

# 2. Clean Purple Private Mode HTML
cat << 'INCOG_HTML' > ui/newtab/incognito.html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0" />
  <title>Nyx Private Mode</title>
  <style>
    :root {
      --bg: #0b0614;
      --surface: #150d24;
      --border: #331f57;
      --text: #faf5ff;
      --text-muted: #c4b5fd;
      --purple: #a855f7;
      --purple-soft: rgba(168, 85, 247, 0.14);
    }
    * { box-sizing: border-box; }
    body {
      margin: 0; min-height: 100dvh; display: flex; align-items: center; justify-content: center;
      padding: clamp(1rem, 3.5vw, 2rem) 1.25rem; background: var(--bg); color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
      -webkit-font-smoothing: antialiased;
    }
    .card {
      max-width: 44rem; width: 100%; background: var(--surface);
      border: 1px solid var(--border); border-radius: 24px; padding: clamp(1.2rem, 3vw, 2rem);
      display: flex; flex-direction: column; gap: 1.25rem;
    }
    .pill {
      align-self: flex-start; padding: 0.3rem 0.85rem; border-radius: 9999px;
      background: var(--purple-soft); border: 1px solid var(--purple);
      color: #e9d5ff; font-size: 0.78rem; font-weight: 700;
    }
    h1 { margin: 0; font-size: clamp(1.35rem, 3.5vw, 1.75rem); letter-spacing: -0.03em; }
    .cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr)); gap: 1rem; }
    .box {
      background: rgba(0, 0, 0, 0.28); border: 1px solid var(--border);
      border-radius: 16px; padding: 1rem; font-size: 0.88rem; line-height: 1.5;
    }
    .box h3 { margin: 0 0 0.5rem; font-size: 0.92rem; color: #e9d5ff; }
    ul { margin: 0; padding-left: 1.15rem; color: var(--text-muted); }
    .vpn-box {
      background: var(--purple-soft); border: 1px solid var(--purple);
      border-radius: 16px; padding: 1rem 1.15rem; font-size: 0.88rem; line-height: 1.5;
    }
    .vpn-box strong { color: #ffffff; }
  </style>
</head>
<body>
  <section class="card">
    <span class="pill">Nyx Private Mode</span>
    <h1>You’ve entered Private Mode</h1>
    <div class="cols">
      <div class="box">
        <h3>What Nyx clears automatically</h3>
        <ul>
          <li>Browsing history, search inputs, and open tabs on exit</li>
          <li>Cookies, site storage, cache, and form data</li>
          <li>Temporary permissions granted during this session</li>
        </ul>
      </div>
      <div class="box">
        <h3>How to use Private Mode properly</h3>
        <ul>
          <li>Do <strong>not</strong> log into personal accounts if you want anonymity from websites</li>
          <li>Your ISP can still see your internet traffic and IP address.</li>
          <li>Downloaded files and bookmarks you save manually remain on your device</li>
        </ul>
      </div>
    </div>
    <div class="vpn-box">
      <strong>Network-level privacy recommendation:</strong> Private Mode only protects data stored on your device. For hiding your IP address and network traffic, enable built-in Tor mode or use a trusted privacy network — for example: <strong>Nym</strong>, <strong>IVPN</strong>, or <strong>Tor</strong>.
    </div>
  </section>
</body>
</html>
INCOG_HTML

# 3. Clean Roadmap Checklist
cat << 'ROADMAP' > docs/ROADMAP.md
# Nyx-browser Master Engineering Checklist

## Milestone 1: Clean Base Engine & Git Baseline
- [ ] `ungoogled-chromium` 159.0.8154.58-2 Linux x86_64 (`VA-API`, `lld`, SearXNG default)
- [ ] Git `baseline` snapshot inside `upstream/portablelinux/build/src`

## Milestone 2: Monochrome Design System, Icons & Framing
- [ ] Search lock: **SearXNG, DuckDuckGo, Brave, Startpage** only (no Bing/Google)
- [ ] Zero Chrome/Chromium/Google logos, strings, `9oo91e.qjz9zk`, or cartoon avatars (12+ unique monochrome geometric badges + Profile Customizer)
- [ ] Pure monochrome `ui/color` + `cr_shared_vars` (zero Google Blue) + transparent alpha-mask **Home** & **Gear** favicons + taskbar title **"Nyx"**
- [ ] Brave-style **Left Vertical Tabs** + rounded corners everywhere (no Aura corner glitches) + responsive 260px->4K + `nyx://` alias

## Milestone 3: Nyx WebUI & Proper Settings Placement
- [ ] First-run priority Onboarding (`nyx://newtab` overlay, non-clipping, warning guards) + Home Screen (prominent search, `+` pins, solid opaque modals, Bookmarks sidebar synced with `BookmarkModel`)
- [ ] Always-Dark Purple Private Mode + native `settings-toggle-button` controls cleanly placed in **Privacy**, **Search**, **Autofill**, **Languages**, and **Appearance** (and Settings Search crash fixed)

## Milestone 4: Hardening, Rust Core & Feature Parity
- [ ] `libnyx_core.so`: pre-warmed `adblock-rust` + Search AI-Blocker + tracking param stripper + `.kdbx` KeePass4 vault + auto-updating filter lists
- [ ] Embedded `arti` Tor proxy in Private Mode + `.onion` gate (OFF by default)
- [ ] Local-only extensions by default (`nyx://flags#nyx-enable-webstore`), MV2 restored, GitHub-verified **uBlock Origin** & **SponsorBlock**, YouTube settings, PWAs
- [ ] Brave-style Translate (`https://translate.faresfares.org`), MP4 downloader + Playlist, Vanadium+Tor Blink hardening & **`privacytests.org`** audit

## Milestone 5: Android APK (`nyx-builder`, Material You, UnifiedPush, Keep-Alive, `nyx-dev.apk`), Windows & P2P `iroh` Sync
ROADMAP

git add ui/ docs/ROADMAP.md scripts/init-assets.sh
git commit -m "feat(assets): restore clean icons, transparent favicons, purple incognito & milestone roadmap"
git push
echo "✅ Clean UI assets & roadmap saved and pushed!"
