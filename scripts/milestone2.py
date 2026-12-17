#!/usr/bin/env python3
"""Nyx-browser Milestone 2: Search Lock, Zero-Google/Chrome, Monochrome Design System, Brave Side Tabs, Seamless Rounding & WebUI."""
import json
import math
from pathlib import Path
import re
import shutil
import sys
import urllib.parse
from PIL import Image, ImageDraw

NYX_DIR = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else (NYX_DIR / "upstream/portablelinux/build/src")

# ==============================================================================
# 1. Search Lock: SearXNG, DuckDuckGo, Brave, Startpage ONLY + %s Guide
# ==============================================================================
print("[M2 1/8] Locking search engines to SearXNG, DuckDuckGo, Brave, Startpage...")

eng_path = SRC / "third_party/search_engines_data/resources/definitions/prepopulated_engines.json"
reg_path = SRC / "third_party/search_engines_data/resources/definitions/regional_settings.json"

def replace_json_object(text: str, key: str, replacement: str) -> str:
    m = re.search(rf'"{re.escape(key)}"\s*:\s*\{{', text)
    assert m, f"Missing key {key}"
    b0 = text.index("{", m.start())
    depth, in_str, esc, end_idx = 0, False, False, None
    for i in range(b0, len(text)):
        c = text[i]
        if esc: esc = False; continue
        if c == "\\" and in_str: esc = True; continue
        if c == '"': in_str = not in_str; continue
        if not in_str:
            if c == "{": depth += 1
            elif c == "}":
                depth -= 1
                if depth == 0: end_idx = i + 1; break
    assert end_idx is not None
    return text[:m.start()] + replacement + text[end_idx:]

raw_eng = eng_path.read_text(encoding="utf-8")
searxng_entry = '''"google": {
      "name": "SearXNG",
      "keyword": "search.faresfares.org",
      "favicon_url": "https://search.faresfares.org/favicon.ico",
      "search_url": "https://search.faresfares.org/search?q={searchTerms}",
      "new_tab_url": "https://search.faresfares.org/",
      "type": "SEARCH_ENGINE_GOOGLE",
      "id": 1
    }'''
raw_eng = replace_json_object(raw_eng, "google", searxng_entry)
raw_eng = re.sub(r'("kCurrentDataVersion"\s*:\s*)(\d+)', lambda m: f"{m.group(1)}{int(m.group(2)) + 1}", raw_eng, count=1)
eng_path.write_text(raw_eng, encoding="utf-8")

reg_clean = "\n".join(ln for ln in reg_path.read_text(encoding="utf-8").splitlines() if not ln.lstrip().startswith("//"))
reg_data = json.loads(reg_clean)
for country, cfg in reg_data.get("elements", {}).items():
    if isinstance(cfg, dict) and "search_engines" in cfg:
        cfg["search_engines"] = ["&google", "&duckduckgo", "&brave", "&startpage"]
reg_path.write_text(json.dumps(reg_data, indent=2) + "\n", encoding="utf-8")

edit_dlg = SRC / "chrome/browser/resources/settings/search_page/search_engine_edit_dialog.html.ts"
if edit_dlg.exists():
    dt = edit_dlg.read_text(encoding="utf-8")
    tip = '<div class="secondary" style="font-size:12px;padding:4px 0 8px;">Tip: Search <strong>TEST</strong> on any site, copy the URL, and replace TEST with <strong>%s</strong> (e.g. https://search.faresfares.org/search?q=%s).</div>\n    '
    dt = dt.replace('<cr-input id="suggestionsUrl"', tip + '<cr-input id="suggestionsUrl"', 1)
    edit_dlg.write_text(dt, encoding="utf-8")

# ==============================================================================
# 2. Branding, Mosaic Icons, Transparent Gear/Home Favicons & Nyx Taskbar Title
# ==============================================================================
print("[M2 2/8] Applying Nyx branding, Mosaic vector/PNG icons, transparent Gear/Home favicons & 'Nyx' title...")

(SRC / "chrome/app/theme/chromium/BRANDING").write_text("""COMPANY_FULLNAME=Nyx Project
COMPANY_SHORTNAME=Nyx
PRODUCT_FULLNAME=Nyx
PRODUCT_SHORTNAME=Nyx
PRODUCT_INSTALLER_FULLNAME=Nyx Installer
PRODUCT_INSTALLER_SHORTNAME=Nyx Installer
COPYRIGHT=Copyright @LASTCHANGE_YEAR@ Nyx Browser Contributors.
MAC_BUNDLE_ID=org.nyxbrowser.Nyx
MAC_CREATOR_CODE=Nyx1
MAC_TEAM_ID=
""", encoding="utf-8")

linux_info = SRC / "chrome/installer/linux/common/chromium-browser.info"
if linux_info.exists():
    it = linux_info.read_text(encoding="utf-8")
    it = re.sub(r'^MENUNAME=.*$', 'MENUNAME="Nyx"', it, flags=re.M)
    it = re.sub(r'^SHORTDESC=.*$', 'SHORTDESC="Nyx Privacy Browser"', it, flags=re.M)
    linux_info.write_text(it, encoding="utf-8")

# Skia-safe Mosaic vector .icon (pure MOVE_TO/LINE_TO/CUBIC_TO/CLOSE)
def rect_cmd(x: float, y: float, w: float, h: float) -> list[str]:
    return [f"MOVE_TO, {x:.2f}f, {y:.2f}f,", f"LINE_TO, {x+w:.2f}f, {y:.2f}f,", f"LINE_TO, {x+w:.2f}f, {y+h:.2f}f,", f"LINE_TO, {x:.2f}f, {y+h:.2f}f,", "CLOSE,"]

mosaic_vec_lines = [
    "// Copyright 2026 Nyx Browser Contributors. GPL-2.0-only.",
    "CANVAS_DIMENSIONS, 24,",
    "FILL_RULE_NONZERO,",
    "MOVE_TO, 5.5f, 2.0f,", "LINE_TO, 18.5f, 2.0f,", "CUBIC_TO, 20.43f, 2.0f, 22.0f, 3.57f, 22.0f, 5.5f,",
    "LINE_TO, 22.0f, 18.5f,", "CUBIC_TO, 22.0f, 20.43f, 20.43f, 22.0f, 18.5f, 22.0f,",
    "LINE_TO, 5.5f, 22.0f,", "CUBIC_TO, 3.57f, 22.0f, 2.0f, 20.43f, 2.0f, 18.5f,",
    "LINE_TO, 2.0f, 5.5f,", "CUBIC_TO, 2.0f, 3.57f, 3.57f, 2.0f, 5.5f, 2.0f,", "CLOSE,",
    "MOVE_TO, 4.0f, 5.5f,", "LINE_TO, 4.0f, 18.5f,", "CUBIC_TO, 4.0f, 19.33f, 4.67f, 20.0f, 5.5f, 20.0f,",
    "LINE_TO, 18.5f, 20.0f,", "CUBIC_TO, 19.33f, 20.0f, 20.0f, 19.33f, 20.0f, 18.5f,",
    "LINE_TO, 20.0f, 5.5f,", "CUBIC_TO, 20.0f, 4.67f, 19.33f, 4.0f, 18.5f, 4.0f,",
    "LINE_TO, 5.5f, 4.0f,", "CUBIC_TO, 4.67f, 4.0f, 4.0f, 4.67f, 4.0f, 5.5f,", "CLOSE,",
]
for rx, ry, rw, rh in [(5.5,5.5,2.6,4.7),(9.1,5.5,6.2,2.0),(16.3,5.5,2.2,5.4),(9.1,8.4,6.2,2.5),(5.5,11.1,2.8,4.7),(9.1,11.8,4.2,4.0),(14.3,12.1,4.2,6.4),(5.5,16.6,3.7,1.9),(10.0,16.6,3.3,1.9)]:
    mosaic_vec_lines.extend(rect_cmd(rx, ry, rw, rh))
MOSAIC_ICON = "\n".join(mosaic_vec_lines) + "\n"

for rel_ic in [
    "components/omnibox/browser/vector_icons/chrome_product.icon",
    "components/omnibox/browser/vector_icons/product_chrome_refresh_old.icon",
    "components/omnibox/browser/vector_icons/product_old.icon",
    "chrome/app/vector_icons/chrome_product.icon",
    "components/vector_icons/chromium/product.icon",
    "components/vector_icons/chromium/product_refresh.icon",
]:
    if (SRC / rel_ic).exists():
        (SRC / rel_ic).write_text(MOSAIC_ICON, encoding="utf-8")

settings_icons = SRC / "chrome/browser/resources/settings/icons.html.ts"
if settings_icons.exists():
    sit = settings_icons.read_text(encoding="utf-8")
    nyx_g = (
        '<g id="chrome-product">'
        '<rect x="2" y="2" width="16" height="16" rx="4" fill="none" stroke="currentColor" stroke-width="1.6"/>'
        '<rect x="4.8" y="4.8" width="2.5" height="4.4" rx="0.5"/>'
        '<rect x="8.2" y="4.8" width="7.0" height="2.2" rx="0.5"/>'
        '<rect x="8.2" y="8.0" width="3.8" height="4.0" rx="0.5"/>'
        '<rect x="12.8" y="8.0" width="2.4" height="7.2" rx="0.5"/>'
        '<rect x="4.8" y="10.2" width="2.5" height="5.0" rx="0.5"/>'
        '<rect x="8.2" y="13.0" width="3.8" height="2.2" rx="0.5"/>'
        '</g>'
    )
    sit = re.sub(r'<g id="chrome-product">.*?</g>', nyx_g, sit, flags=re.DOTALL)
    settings_icons.write_text(sit, encoding="utf-8")

icon_dark = NYX_DIR / "ui/icon/dark"
theme_base = SRC / "chrome/app/theme"
for tsz in (16, 32):
    ss = max(tsz * 4, 128)
    s = ss / 512.0
    im = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    dr = ImageDraw.Draw(im)
    dr.rounded_rectangle([1*s, 1*s, 511*s, 511*s], radius=114*s, fill=(9, 9, 11, 255))
    sw = max(1, round((20.0 if tsz <= 24 else 12.0) * s))
    for rx, ry, rw, rh, rr in [
        (81.25,81.25,47.04,101.63,6.0),(149.28,79.93,3.93,104.26,1.31),(174.20,81.25,163.60,36.71,6.0),
        (360.10,81.25,70.65,120.81,6.0),(174.20,138.79,163.60,63.27,6.0),(81.25,205.18,70.65,120.81,6.0),
        (174.20,224.36,97.20,101.63,6.0),(293.71,224.36,137.04,5.73,1.91),(293.71,250.92,137.04,179.83,6.0),
        (81.25,348.30,89.83,82.45,6.0),(193.38,348.30,78.02,82.45,6.0),
    ]:
        dr.rounded_rectangle([rx*s, ry*s, (rx+rw)*s, (ry+rh)*s], radius=max(1, rr*s), outline=(255, 255, 255, 255), width=sw)
    im.resize((tsz, tsz), Image.Resampling.LANCZOS).save(icon_dark / f"product_logo_{tsz}.png")

for sz in (16, 24, 48, 64, 128, 256):
    src_p = icon_dark / f"product_logo_{sz}.png"
    for dst in [theme_base / f"chromium/product_logo_{sz}.png", theme_base / f"chromium/linux/product_logo_{sz}.png"]:
        if src_p.exists() and dst.exists():
            shutil.copy2(src_p, dst)

for src_f, dst_f in [
    (icon_dark / "product_logo_16.png", theme_base / "default_100_percent/chromium/product_logo_16.png"),
    (icon_dark / "product_logo_32.png", theme_base / "default_100_percent/chromium/product_logo_32.png"),
    (icon_dark / "product_logo_16.png", theme_base / "default_100_percent/chromium/linux/product_logo_16.png"),
    (icon_dark / "product_logo_32.png", theme_base / "default_100_percent/chromium/linux/product_logo_32.png"),
    (icon_dark / "product_logo_32.png", theme_base / "default_200_percent/chromium/product_logo_16.png"),
    (icon_dark / "product_logo_64.png", theme_base / "default_200_percent/chromium/product_logo_32.png"),
    (NYX_DIR / "ui/icon/nyx-icon-dark.svg", SRC / "ui/webui/resources/images/chrome_logo_dark.svg"),
    (NYX_DIR / "ui/icon/nyx-icon-dark.svg", theme_base / "chromium/product_logo_animation.svg"),
]:
    if src_f.exists() and dst_f.exists():
        shutil.copy2(src_f, dst_f)

for rel_inc in [
    "chrome/app/vector_icons/incognito.icon",
    "chrome/app/vector_icons/incognito_circle_filled.icon",
    "chrome/app/vector_icons/incognito_old.icon",
    "chrome/app/vector_icons/incognito_refresh_menu_old.icon",
]:
    ip = SRC / rel_inc
    if ip.exists():
        m_dim = re.search(r"CANVAS_DIMENSIONS,\s*(\d+)", ip.read_text(encoding="utf-8"))
        dim = int(m_dim.group(1)) if m_dim else 16
        sc = dim / 16.0
        ip.write_text(
            f"// Copyright 2026 Nyx Browser Contributors. GPL-2.0-only.\n"
            f"CANVAS_DIMENSIONS, {dim},\nFILL_RULE_NONZERO,\n"
            f"MOVE_TO, {8.0*sc:.2f}f, {2.5*sc:.2f}f,\nLINE_TO, {13.5*sc:.2f}f, {5.0*sc:.2f}f,\nLINE_TO, {13.5*sc:.2f}f, {9.5*sc:.2f}f,\n"
            f"CUBIC_TO, {13.5*sc:.2f}f, {12.5*sc:.2f}f, {10.5*sc:.2f}f, {14.5*sc:.2f}f, {8.0*sc:.2f}f, {15.0*sc:.2f}f,\n"
            f"CUBIC_TO, {5.5*sc:.2f}f, {14.5*sc:.2f}f, {2.5*sc:.2f}f, {12.5*sc:.2f}f, {2.5*sc:.2f}f, {9.5*sc:.2f}f,\n"
            f"LINE_TO, {2.5*sc:.2f}f, {5.0*sc:.2f}f,\nCLOSE,\n"
            f"MOVE_TO, {4.0*sc:.2f}f, {6.0*sc:.2f}f,\nLINE_TO, {4.0*sc:.2f}f, {9.5*sc:.2f}f,\n"
            f"CUBIC_TO, {4.0*sc:.2f}f, {11.7*sc:.2f}f, {6.2*sc:.2f}f, {13.2*sc:.2f}f, {8.0*sc:.2f}f, {13.6*sc:.2f}f,\n"
            f"CUBIC_TO, {9.8*sc:.2f}f, {13.2*sc:.2f}f, {12.0*sc:.2f}f, {11.7*sc:.2f}f, {12.0*sc:.2f}f, {9.5*sc:.2f}f,\n"
            f"LINE_TO, {12.0*sc:.2f}f, {6.0*sc:.2f}f,\nLINE_TO, {8.0*sc:.2f}f, {4.2*sc:.2f}f,\nCLOSE,\n",
            encoding="utf-8",
        )


# Pure transparent alpha-mask Gear & Home favicons (crisp black in Light mode, white in Dark mode)
fav_dir = NYX_DIR / "ui/icon/favicon"
for dpi, sz in [("default_100_percent", 16), ("default_200_percent", 32)]:
    if (fav_dir / f"gear_{sz}.png").exists() and (theme_base / f"{dpi}/common/favicon_settings.png").exists():
        shutil.copy2(fav_dir / f"gear_{sz}.png", theme_base / f"{dpi}/common/favicon_settings.png")
    if (fav_dir / f"home_{sz}.png").exists() and (theme_base / f"{dpi}/common/favicon_ntp.png").exists():
        shutil.copy2(fav_dir / f"home_{sz}.png", theme_base / f"{dpi}/common/favicon_ntp.png")
    if (icon_dark / f"product_logo_{sz}.png").exists():
        for rel in [f"{dpi}/common/favicon_bookmarks.png", f"{dpi}/common/favicon_downloads.png", f"{dpi}/chromium/favicon_password_manager.png"]:
            if (theme_base / rel).exists():
                shutil.copy2(icon_dark / f"product_logo_{sz}.png", theme_base / rel)

# Taskbar & New Tab Title -> "Nyx"
ntp_ui = SRC / "chrome/browser/ui/webui/ntp/new_tab_ui.cc"
if ntp_ui.exists():
    nt = ntp_ui.read_text(encoding="utf-8")
    nt = nt.replace("web_ui->OverrideTitle(l10n_util::GetStringUTF16(title_resource_id));", '(void)title_resource_id;\n  web_ui->OverrideTitle(u"Nyx");')
    ntp_ui.write_text(nt, encoding="utf-8")

# ==============================================================================
# 3. Scrub ALL Google/Chrome/Chromium Strings & IDS_NEW_TAB_TITLE
# ==============================================================================
print("[M2 3/8] Scrubbing all Chrome/Chromium/Google/9oo91e.qjz9zk strings...")

def clean_brand_str(t: str) -> str:
    t = t.replace("Manage other Google data", "Manage other browsing data")
    t = t.replace("other Google data", "other browsing data")
    t = t.replace("You and Google", "Profile")
    t = t.replace("Google services", "Browser services")
    t = t.replace("Google Account", "Local Profile")
    t = t.replace("Google Accounts", "Local Profiles")
    t = t.replace("Google Password Manager", "Nyx Vault")
    t = t.replace("Google Safe Browsing", "Nyx Protection")
    t = t.replace("Google Search", "SearXNG")
    t = t.replace("Google Drive", "Cloud Drive")
    t = t.replace("Google Pay", "Payment Vault")
    t = t.replace("Google Lens", "Visual Search")
    t = t.replace("Google LLC", "Nyx Project")
    t = t.replace("Google Chrome", "Nyx")
    t = t.replace("Chrome Web Store", "Extension Store")
    t = t.replace("Google AI", "AI")
    t = t.replace("Google's", "Nyx's")
    t = t.replace("mail.9oo91e.qjz9zk", "mail.example.org")
    t = t.replace("www.9oo91e.qjz9zk", "example.org")
    t = t.replace("9oo91e.qjz9zk", "example.org")
    t = t.replace("ch40m1um.qjz9zk", "nyxbrowser.org")
    t = re.sub(r"\bChromebook\b", "Device", t)
    t = re.sub(r"\bChromium\b(?![.-])", "Nyx", t)
    t = re.sub(r"\bChrome\b(?![.-])", "Nyx", t)
    t = re.sub(r"\bGoogle\b", "Nyx", t)
    return t

def scrub_xml(path: Path, tag: str):
    raw = path.read_text(encoding="utf-8")
    def repl(m):
        parts = re.split(r"(<[^>]+>)", m.group(0))
        for i in range(0, len(parts), 2):
            parts[i] = clean_brand_str(parts[i])
        return "".join(parts)
    updated = re.sub(rf"<{tag}\b.*?</{tag}>", repl, raw, flags=re.DOTALL)
    if path.name == "generated_resources.grd":
        updated = re.sub(r'<message name="IDS_NEW_TAB_TITLE"[^>]*>.*?</message>', '<message name="IDS_NEW_TAB_TITLE" desc="Title of new tab">Nyx</message>', updated, flags=re.DOTALL)
    if "generated_resources" in path.name and path.suffix == ".xtb":
        updated = re.sub(r'<translation id="5948332159074094770"[^>]*>.*?</translation>', '<translation id="5948332159074094770">Nyx</translation>', updated)
    if updated != raw:
        path.write_text(updated, encoding="utf-8")

for p in [
    *list((SRC / "chrome/app").glob("*.grd")),
    *list((SRC / "chrome/app").glob("*.grdp")),
    *list((SRC / "components/strings").glob("*.grd")),
    *list((SRC / "components/strings").glob("*.grdp")),
]:
    scrub_xml(p, "message")

for p in [
    *list((SRC / "chrome/app/resources").glob("*.xtb")),
    *list((SRC / "components/strings").glob("*.xtb")),
]:
    scrub_xml(p, "translation")

# ==============================================================================
# 4. Unique Monochrome Avatars + Clean Profile Customizer + Profile Picker
# ==============================================================================
print("[M2 4/8] Installing 36 unique monochrome avatars, Profile Customizer & monochrome Profile Picker...")

def make_unique_avatar(idx: int, size: int, out_path: Path):
    ss = max(size * 2, 128)
    img = Image.new("RGBA", (ss, ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    c = ss / 2.0
    pad = ss * 0.06
    d.ellipse([pad, pad, ss - pad, ss - pad], fill=(18, 18, 21, 255), outline=(63, 63, 70, 255), width=max(2, int(ss * 0.04)))
    fg = (250, 250, 250, 255)
    w = max(2, int(ss * 0.055))
    def poly(n, r, rot=-math.pi/2.0, fill_it=False):
        pts = [(c + math.cos(rot + i*2*math.pi/n)*r, c + math.sin(rot + i*2*math.pi/n)*r) for i in range(n)]
        if fill_it: d.polygon(pts, fill=fg)
        else: d.polygon(pts, outline=fg, width=w)
    k = idx % 36
    if k == 0:
        d.ellipse([c-ss*0.13, c-ss*0.23, c+ss*0.13, c+ss*0.03], outline=fg, width=w)
        d.arc([c-ss*0.25, c+ss*0.03, c+ss*0.25, c+ss*0.40], 195, 345, fill=fg, width=w)
    elif k == 1:
        d.rounded_rectangle([c-ss*0.21, c-ss*0.21, c-ss*0.03, c+ss*0.21], radius=4, outline=fg, width=w)
        d.rounded_rectangle([c+ss*0.03, c-ss*0.21, c+ss*0.21, c-ss*0.03], radius=4, outline=fg, width=w)
        d.rounded_rectangle([c+ss*0.03, c+ss*0.03, c+ss*0.21, c+ss*0.21], radius=4, outline=fg, width=w)
    elif k == 2:
        d.polygon([(c, c-ss*0.23), (c+ss*0.19, c-ss*0.13), (c+ss*0.14, c+ss*0.14), (c, c+ss*0.24), (c-ss*0.14, c+ss*0.14), (c-ss*0.19, c-ss*0.13)], outline=fg, width=w)
    elif k == 3:
        d.ellipse([c-ss*0.21, c-ss*0.21, c+ss*0.21, c+ss*0.21], outline=fg, width=w)
        d.ellipse([c-ss*0.07, c-ss*0.07, c+ss*0.07, c+ss*0.07], fill=fg)
    elif k == 4: poly(4, ss*0.24, 0)
    elif k == 5:
        d.line([(c-ss*0.17, c-ss*0.11), (c-ss*0.02, c), (c-ss*0.17, c+ss*0.11)], fill=fg, width=w)
        d.line([(c+ss*0.02, c+ss*0.11), (c+ss*0.19, c+ss*0.11)], fill=fg, width=w)
    elif k == 6:
        d.rounded_rectangle([c-ss*0.16, c-ss*0.04, c+ss*0.16, c+ss*0.20], radius=5, outline=fg, width=w)
        d.arc([c-ss*0.10, c-ss*0.21, c+ss*0.10, c+ss*0.03], 180, 360, fill=fg, width=w)
    elif k == 7:
        d.ellipse([c-ss*0.19, c-ss*0.19, c+ss*0.19, c+ss*0.19], outline=fg, width=w)
        d.line([(c, c-ss*0.25), (c, c+ss*0.25)], fill=fg, width=max(1, w-1))
        d.line([(c-ss*0.25, c), (c+ss*0.25, c)], fill=fg, width=max(1, w-1))
    elif k == 8: poly(6, ss*0.23)
    elif k == 9: poly(3, ss*0.24)
    elif k == 10:
        d.arc([c-ss*0.26, c-ss*0.14, c+ss*0.26, c+ss*0.22], 200, 340, fill=fg, width=w)
        d.arc([c-ss*0.26, c-ss*0.22, c+ss*0.26, c+ss*0.14], 20, 160, fill=fg, width=w)
        d.ellipse([c-ss*0.06, c-ss*0.06, c+ss*0.06, c+ss*0.06], fill=fg)
    elif k == 11:
        d.ellipse([c-ss*0.20, c-ss*0.20, c+ss*0.20, c+ss*0.20], fill=fg)
        d.ellipse([c-ss*0.06, c-ss*0.24, c+ss*0.26, c+ss*0.10], fill=(18, 18, 21, 255))
    elif k == 12:
        d.polygon([(c, c-ss*0.24), (c+ss*0.06, c-ss*0.06), (c+ss*0.24, c), (c+ss*0.06, c+ss*0.06), (c, c+ss*0.24), (c-ss*0.06, c+ss*0.06), (c-ss*0.24, c), (c-ss*0.06, c-ss*0.06)], outline=fg, width=w)
    elif k == 13:
        d.ellipse([c-ss*0.22, c-ss*0.10, c-ss*0.04, c+ss*0.08], outline=fg, width=w)
        d.line([(c-ss*0.04, c-ss*0.01), (c+ss*0.22, c-ss*0.01), (c+ss*0.22, c+ss*0.09)], fill=fg, width=w)
        d.line([(c+ss*0.12, c-ss*0.01), (c+ss*0.12, c+ss*0.07)], fill=fg, width=w)
    elif k == 14:
        poly(6, ss*0.22)
        d.line([(c, c), (c, c+ss*0.22)], fill=fg, width=max(1, w-1))
        d.line([(c, c), (c-ss*0.19, c-ss*0.11)], fill=fg, width=max(1, w-1))
        d.line([(c, c), (c+ss*0.19, c-ss*0.11)], fill=fg, width=max(1, w-1))
    elif k == 15:
        for dy in (-ss*0.14, 0, ss*0.14): d.line([(c-ss*0.20, c+dy), (c+ss*0.20, c+dy)], fill=fg, width=w)
    elif k == 16:
        d.line([(c-ss*0.24, c), (c-ss*0.11, c), (c-ss*0.04, c-ss*0.18), (c+ss*0.05, c+ss*0.18), (c+ss*0.12, c), (c+ss*0.24, c)], fill=fg, width=w)
    elif k == 17:
        d.ellipse([c-ss*0.23, c-ss*0.10, c-ss*0.01, c+ss*0.10], outline=fg, width=w)
        d.ellipse([c+ss*0.01, c-ss*0.10, c+ss*0.23, c+ss*0.10], outline=fg, width=w)
    elif k == 18:
        d.polygon([(c+ss*0.04, c-ss*0.23), (c-ss*0.14, c+ss*0.02), (c, c+ss*0.02), (c-ss*0.04, c+ss*0.23), (c+ss*0.14, c-ss*0.02), (c, c-ss*0.02)], outline=fg, width=w)
    elif k == 19: poly(8, ss*0.22, math.pi/8)
    elif k == 20:
        d.ellipse([c-ss*0.21, c-ss*0.21, c+ss*0.21, c+ss*0.21], outline=fg, width=w)
        d.ellipse([c-ss*0.10, c-ss*0.21, c+ss*0.10, c+ss*0.21], outline=fg, width=max(1, w-1))
        d.line([(c-ss*0.21, c), (c+ss*0.21, c)], fill=fg, width=max(1, w-1))
    elif k == 21:
        d.polygon([(c-ss*0.14, c-ss*0.20), (c+ss*0.14, c-ss*0.20), (c+ss*0.14, c+ss*0.20), (c, c+ss*0.09), (c-ss*0.14, c+ss*0.20)], outline=fg, width=w)
    elif k == 22:
        d.polygon([(c-ss*0.16, c-ss*0.20), (c+ss*0.16, c-ss*0.20), (c-ss*0.16, c+ss*0.20), (c+ss*0.16, c+ss*0.20)], outline=fg, width=w)
    elif k == 23:
        d.line([(c-ss*0.15, c-ss*0.12), (c, c-ss*0.02), (c+ss*0.15, c-ss*0.12)], fill=fg, width=w)
        d.line([(c-ss*0.15, c+ss*0.04), (c, c+ss*0.14), (c+ss*0.15, c+ss*0.04)], fill=fg, width=w)
    elif k == 24:
        pts = [(c, c-ss*0.18), (c-ss*0.17, c+ss*0.14), (c+ss*0.17, c+ss*0.14)]
        d.line([pts[0], pts[1], pts[2], pts[0]], fill=fg, width=max(1, w-1))
        for px, py in pts: d.ellipse([px-ss*0.055, py-ss*0.055, px+ss*0.055, py+ss*0.055], fill=fg)
    elif k == 25:
        for r in (ss*0.09, ss*0.17, ss*0.24): d.arc([c-r, c-r, c+r, c+r], 210, 330, fill=fg, width=max(1, w-1))
    elif k == 26: poly(3, ss*0.23, math.pi/2)
    elif k == 27: poly(5, ss*0.23)
    elif k == 28:
        for sx in (-1, 1):
            for sy in (-1, 1):
                x0, y0 = c+(ss*0.03 if sx>0 else -ss*0.19), c+(ss*0.03 if sy>0 else -ss*0.19)
                d.rounded_rectangle([x0, y0, x0+ss*0.16, y0+ss*0.16], radius=3, outline=fg, width=max(1, w-1))
    elif k == 29:
        d.ellipse([c-ss*0.20, c-ss*0.20, c+ss*0.20, c+ss*0.20], outline=fg, width=w)
        d.line([(c-ss*0.14, c+ss*0.14), (c+ss*0.14, c-ss*0.14)], fill=fg, width=w)
    elif k == 30:
        d.ellipse([c-ss*0.20, c-ss*0.20, c+ss*0.20, c+ss*0.20], outline=fg, width=w)
        d.pieslice([c-ss*0.20, c-ss*0.20, c+ss*0.20, c+ss*0.20], 90, 270, fill=fg)
    elif k == 31:
        d.line([(c, c-ss*0.21), (c, c+ss*0.21)], fill=fg, width=w)
        d.line([(c-ss*0.21, c), (c+ss*0.21, c)], fill=fg, width=w)
    elif k == 32:
        d.line([(c-ss*0.19, c-ss*0.08), (c-ss*0.19, c-ss*0.19), (c-ss*0.08, c-ss*0.19)], fill=fg, width=w)
        d.line([(c+ss*0.08, c+ss*0.19), (c+ss*0.19, c+ss*0.19), (c+ss*0.19, c+ss*0.08)], fill=fg, width=w)
        d.line([(c+ss*0.19, c-ss*0.08), (c+ss*0.19, c-ss*0.19), (c+ss*0.08, c-ss*0.19)], fill=fg, width=w)
        d.line([(c-ss*0.08, c+ss*0.19), (c-ss*0.19, c+ss*0.19), (c-ss*0.19, c+ss*0.08)], fill=fg, width=w)
    elif k == 33:
        for i, h in enumerate((0.10, 0.17, 0.24)):
            bx = c - ss*0.14 + i*ss*0.14
            d.line([(bx, c+ss*0.16), (bx, c+ss*0.16-ss*h*1.4)], fill=fg, width=w)
    elif k == 34:
        d.ellipse([c-ss*0.22, c-ss*0.10, c+ss*0.22, c+ss*0.10], outline=fg, width=max(1, w-1))
        d.ellipse([c-ss*0.07, c-ss*0.07, c+ss*0.07, c+ss*0.07], fill=fg)
    else:
        poly(6, ss*0.21); poly(6, ss*0.09, fill_it=True)
    img.resize((size, size), Image.Resampling.LANCZOS).save(out_path)

all_av_pngs = sorted(set(list(theme_base.rglob("*avatar_*.png")) + list(theme_base.rglob("*modern_avatars/**/*.png"))))
unique_names = sorted({p.name for p in all_av_pngs})
name_to_idx = {name: i for i, name in enumerate(unique_names)}
av_cache = NYX_DIR / "ui/icon/avatars_unique"
av_cache.mkdir(parents=True, exist_ok=True)
for av_png in all_av_pngs:
    try:
        with Image.open(av_png) as orig:
            w_px, h_px = orig.size
    except Exception:
        continue
    if w_px != h_px or w_px < 16:
        continue
    g_idx = name_to_idx[av_png.name]
    cached = av_cache / f"u_{g_idx}_{w_px}.png"
    if not cached.exists():
        make_unique_avatar(g_idx, w_px, cached)
    shutil.copy2(cached, av_png)

# Profile Picker monochrome + inline Nyx Mosaic SVG
nyx_svg_inline = (NYX_DIR / "ui/icon/nyx-icon-dark.svg").read_text(encoding="utf-8").strip()
pp_dir = SRC / "chrome/browser/resources/signin/profile_picker"
pp_html = pp_dir / "profile_picker_main_view.html.ts"
if pp_html.exists():
    pt = pp_html.read_text(encoding="utf-8")
    nyx_logo = nyx_svg_inline.replace("<svg ", '<svg id="pickerLogo" @click="${this.onProductLogoClick_}" ', 1)
    pt = re.sub(r'<img id="pickerLogo"[^>]*>', nyx_logo, pt, flags=re.DOTALL)
    pp_html.write_text(pt, encoding="utf-8")

pp_app_css = pp_dir / "profile_picker_app.css"
if pp_app_css.exists():
    act = pp_app_css.read_text(encoding="utf-8")
    act = act.replace(":host {\n  display: block;\n  height: 100%;\n}", ":host {\n  background: #f4f4f6;\n  display: block;\n  height: 100%;\n}\n\n@media (prefers-color-scheme: dark) {\n  :host {\n    background: #000;\n  }\n}")
    act = re.sub(r"content: url\([^)]+\);", "display: none;", act)
    act = re.sub(r"background-image: url\([^)]+\);", "background-image: none;", act)
    pp_app_css.write_text(act, encoding="utf-8")

pp_main_css = pp_dir / "profile_picker_main_view.css"
if pp_main_css.exists():
    mct = pp_main_css.read_text(encoding="utf-8")
    mct = mct.replace("--profile-item-background: var(--google-grey-50);", "--profile-item-background: #fff;")
    mct = mct.replace("#pickerLogo {\n  height: var(--picker-logo-height);\n}", "#pickerLogo {\n  display: block;\n  height: 52px;\n  margin: 0 auto 12px;\n  width: 52px;\n}")
    pp_main_css.write_text(mct, encoding="utf-8")

# ProfileMenuView: strip Google account buttons
pmv = SRC / "chrome/browser/ui/views/profiles/profile_menu_view.cc"
if pmv.exists():
    pmt = pmv.read_text(encoding="utf-8")
    for sig in ["void ProfileMenuView::MaybeBuildChromeAccountSettingsButton() {", "void ProfileMenuView::MaybeBuildManageGoogleAccountButton() {"]:
        if sig in pmt and f"{sig}\n  return;" not in pmt:
            pmt = pmt.replace(sig, f"{sig}\n  return;", 1)
    pmv.write_text(pmt, encoding="utf-8")

# Bespoke Nyx Profile Customizer (ESLint + Stylelint clean, 12 unique badges, 64px grid)
mp_dir = SRC / "chrome/browser/resources/settings/people_page"
(mp_dir / "manage_profile.html.ts").write_text("""// Copyright 2026 Nyx Browser Contributors. GPL-2.0-only.
import {html} from '//resources/lit/v3_0/lit.rollup.js';

import type {SettingsManageProfileElement} from './manage_profile.js';

export function getHtml(this: SettingsManageProfileElement) {
  return html`<!--_html_template_start_-->
<settings-subpage page-title="$i18n{editPerson}" route-path="${this.routePath}">
  <div class="nyx-card">
    <h1 class="nyx-card-title">$i18n{nameYourProfile}</h1>
    <p class="nyx-card-sub">Set a local label for this browser profile.</p>
    <cr-input id="nameInput" .value="${this.profileName_}"
        pattern="${this.pattern_}" @change="${this.onNameInputChange_}"
        @keydown="${this.onNameInputKeydown_}" maxlength="500"
        aria-label="$i18n{nameInputLabel}" auto-validate required
        spellcheck="false" ?disabled="${this.hasEnterpriseLabel_}">
    </cr-input>
  </div>

  <div class="nyx-card">
    <h1 class="nyx-card-title">Profile Palette</h1>
    <p class="nyx-card-sub">Nyx uses pure Zinc/Obsidian monochrome in standard windows and Deep Purple in Incognito.</p>
    <div class="nyx-palette-row">
      <div class="nyx-swatch nyx-swatch-dark">Obsidian Dark</div>
      <div class="nyx-swatch nyx-swatch-light">Zinc Light</div>
      <div class="nyx-swatch nyx-swatch-private">Incognito Purple</div>
    </div>
  </div>

  <div class="nyx-card">
    <h1 class="nyx-card-title">Profile Badge</h1>
    <p class="nyx-card-sub">Choose a minimalist monochrome identity badge.</p>
    <div class="nyx-avatar-grid">
      ${this.availableIcons.map((icon) => html`
        <button type="button"
            class="nyx-avatar-btn ${this.isAvatarSelected_(icon) ? 'selected' : ''}"
            data-index="${icon.index}"
            @click="${this.onAvatarClick_}">
          <img src="${icon.url}" alt="${icon.label}" />
        </button>
      `)}
    </div>
  </div>
</settings-subpage>
<!--_html_template_end_-->`;
}
""", encoding="utf-8")

(mp_dir / "manage_profile.css").write_text("""/* Copyright 2026 Nyx Browser Contributors. GPL-2.0-only. */
/* #css_wrapper_metadata_start
 * #type=style-lit
 * #import=../settings_shared_lit.css.js
 * #scheme=relative
 * #include=settings-shared-lit
 * #css_wrapper_metadata_end */

:host {
  display: block;
}

.nyx-card {
  background: var(--cr-card-background-color, #121215);
  border: 1px solid var(--md-toolbar-border, #27272a);
  border-radius: 20px;
  padding: 20px;
  margin: 0 0 16px;
}

.nyx-card-title {
  margin: 0 0 4px;
  font-size: 15px;
  font-weight: 700;
  letter-spacing: -0.02em;
  color: var(--cr-primary-text-color, #fafafa);
}

.nyx-card-sub {
  margin: 0 0 14px;
  font-size: 13px;
  color: var(--cr-secondary-text-color, #a1a1aa);
}

.nyx-palette-row {
  display: flex;
  flex-wrap: wrap;
  gap: 10px;
}

.nyx-swatch {
  border-radius: 9999px;
  padding: 8px 18px;
  font-size: 12.5px;
  font-weight: 700;
  border: 1px solid #3f3f46;
}

.nyx-swatch-dark {
  background: #09090b;
  color: #fafafa;
}

.nyx-swatch-light {
  background: #f4f4f6;
  color: #09090b;
  border-color: #d4d4d8;
}

.nyx-swatch-private {
  background: #150d24;
  color: #c4b5fd;
  border-color: #331f57;
}

.nyx-avatar-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(60px, 1fr));
  gap: 12px;
  max-width: 460px;
}

.nyx-avatar-btn {
  width: 60px;
  height: 60px;
  border-radius: 50%;
  border: 2px solid transparent;
  background: #18181d;
  cursor: pointer;
  padding: 4px;
  display: flex;
  align-items: center;
  justify-content: center;
  transition: transform 0.14s ease, border-color 0.14s ease;
}

.nyx-avatar-btn:hover {
  transform: scale(1.06);
}

.nyx-avatar-btn.selected {
  border-color: var(--cr-primary-text-color, #fafafa);
  background: #27272a;
}

.nyx-avatar-btn img {
  width: 100%;
  height: 100%;
  border-radius: 50%;
  display: block;
}

cr-input {
  max-width: 360px;
}
""", encoding="utf-8")

(mp_dir / "manage_profile.ts").write_text("""// Copyright 2026 Nyx Browser Contributors. GPL-2.0-only.
import 'chrome://resources/cr_elements/cr_input/cr_input.js';
import '../settings_page/settings_subpage.js';

import type {ProfileInfo} from '/shared/settings/people_page/profile_info_browser_proxy.js';
import {ProfileInfoBrowserProxyImpl} from '/shared/settings/people_page/profile_info_browser_proxy.js';
import type {CrInputElement} from 'chrome://resources/cr_elements/cr_input/cr_input.js';
import type {AvatarIcon} from 'chrome://resources/cr_elements/cr_profile_avatar_selector/cr_profile_avatar_selector.js';
import {WebUiListenerMixinLit} from 'chrome://resources/cr_elements/web_ui_listener_mixin_lit.js';
import {CrLitElement} from 'chrome://resources/lit/v3_0/lit.rollup.js';

import {loadTimeData} from '../i18n_setup.js';
import {routes} from '../route.js';
import type {Route} from '../router.js';
import {Router} from '../router.js';
import {SettingsViewMixinLit} from '../settings_page/settings_view_mixin_lit.js';

import {getCss} from './manage_profile.css.js';
import {getHtml} from './manage_profile.html.js';
import type {ManageProfileBrowserProxy} from './manage_profile_browser_proxy.js';
import {ManageProfileBrowserProxyImpl} from './manage_profile_browser_proxy.js';

const SettingsManageProfileElementBase =
    SettingsViewMixinLit(WebUiListenerMixinLit(CrLitElement));

export interface SettingsManageProfileElement {
  $: {
    nameInput: CrInputElement,
  };
}

export class SettingsManageProfileElement extends
    SettingsManageProfileElementBase {
  static get is() {
    return 'settings-manage-profile';
  }

  static override get styles() {
    return getCss();
  }

  override render() {
    return getHtml.bind(this)();
  }

  static override get properties() {
    return {
      profileAvatar_: {type: Object},
      profileName_: {type: String},
      availableIcons: {type: Array},
      hasEnterpriseLabel_: {type: Boolean},
      pattern_: {type: String},
    };
  }

  protected accessor profileAvatar_: AvatarIcon|null = null;
  protected accessor profileName_: string = '';
  accessor availableIcons: AvatarIcon[] = [];
  protected accessor hasEnterpriseLabel_: boolean =
      loadTimeData.getBoolean('hasEnterpriseLabel');
  protected accessor pattern_: string = '.*\\\\S.*';
  private browserProxy_: ManageProfileBrowserProxy =
      ManageProfileBrowserProxyImpl.getInstance();

  override connectedCallback() {
    super.connectedCallback();
    const setIcons = (icons: AvatarIcon[]) => {
      this.availableIcons = icons.slice(0, 12);
    };
    this.addWebUiListener('available-icons-changed', setIcons);
    this.browserProxy_.getAvailableIcons().then(setIcons);

    const onInfo = (info: ProfileInfo) => {
      this.profileName_ = info.name;
    };
    ProfileInfoBrowserProxyImpl.getInstance().getProfileInfo().then(onInfo);
    this.addWebUiListener('profile-info-changed', onInfo);
  }

  override currentRouteChanged(newRoute: Route, oldRoute?: Route) {
    super.currentRouteChanged(newRoute, oldRoute);
    if (Router.getInstance().getCurrentRoute() === routes.MANAGE_PROFILE &&
        this.profileName_) {
      this.$.nameInput.value = this.profileName_;
    }
  }

  override focusBackButton() {
    this.shadowRoot.querySelector('settings-subpage')!.focusBackButton();
  }

  protected isAvatarSelected_(icon: AvatarIcon): boolean {
    return !!this.profileAvatar_ && this.profileAvatar_.index === icon.index;
  }

  protected onAvatarClick_(e: Event) {
    const idx = Number((e.currentTarget as HTMLElement).dataset['index']);
    const chosen = this.availableIcons.find((i) => i.index === idx);
    if (!chosen) {
      return;
    }
    this.profileAvatar_ = chosen;
    this.browserProxy_.setProfileIconToDefaultAvatar(chosen.index);
  }

  protected onNameInputChange_() {
    const name = this.$.nameInput.value;
    if (name && name.trim()) {
      this.browserProxy_.setProfileName(name.trim());
    }
  }

  protected onNameInputKeydown_(e: KeyboardEvent) {
    if (e.key === 'Escape') {
      Router.getInstance().navigateToPreviousRoute();
    }
  }
}

declare global {
  interface HTMLElementTagNameMap {
    'settings-manage-profile': SettingsManageProfileElement;
  }
}

customElements.define(
    SettingsManageProfileElement.is, SettingsManageProfileElement);
""", encoding="utf-8")

# ==============================================================================
# 5. 100% Monochrome ThemeService + ui/color + chrome/color + Zero-Blue CSS
# ==============================================================================
print("[M2 5/8] Enforcing 100% monochrome ThemeService, ColorMixers, Settings & Incognito Purple...")

ts_cc = SRC / "chrome/browser/themes/theme_service.cc"
tst = ts_cc.read_text(encoding="utf-8")
tst = tst.replace(
    "  if (is_incognito) {\n    key.user_color_source = ui::ColorProviderKey::UserColorSource::kGrayscale;",
    "  if (is_incognito) {\n    key.user_color = SkColorSetRGB(0xA8, 0x55, 0xF7);\n    key.user_color_source = ui::ColorProviderKey::UserColorSource::kAccent;",
    1,
)
tst = tst.replace(
    "  return key;\n}",
    """  if (!is_incognito) {
    key.custom_theme = nullptr;
    key.user_color = std::nullopt;
    key.user_color_source = ui::ColorProviderKey::UserColorSource::kGrayscale;
  }
  return key;
}""",
    1,
)
ts_cc.write_text(tst, encoding="utf-8")

ui_ids_txt = (SRC / "ui/color/color_id.h").read_text(encoding="utf-8")
chrome_ids_txt = (SRC / "chrome/browser/ui/color/chrome_color_id.h").read_text(encoding="utf-8")
def id_expr(sym):
    if re.search(rf"\b{re.escape(sym)}\b", ui_ids_txt): return f"ui::{sym}"
    if re.search(rf"\b{re.escape(sym)}\b", chrome_ids_txt): return sym
    return None

# ui/color/color_mixers.cc (runs last on ui::ColorProvider)
ui_tokens = [
    ("kColorSysPrimary", "accent"), ("kColorSysOnPrimary", "on_accent"),
    ("kColorSysPrimaryContainer", "hover"), ("kColorSysOnPrimaryContainer", "fg"),
    ("kColorSysSecondary", "dim"), ("kColorSysOnSecondary", "bg"),
    ("kColorSysSecondaryContainer", "hover"), ("kColorSysOnSecondaryContainer", "fg"),
    ("kColorSysTonalContainer", "surf2"), ("kColorSysOnTonalContainer", "fg"),
    ("kColorSysSurface", "bg"), ("kColorSysSurface1", "surf"), ("kColorSysSurface2", "bg"),
    ("kColorSysSurface3", "surf2"), ("kColorSysSurface4", "surf2"), ("kColorSysSurface5", "hover"),
    ("kColorSysBase", "surf"), ("kColorSysBaseContainer", "surf2"),
    ("kColorSysSurfaceContainerLowest", "bg"), ("kColorSysSurfaceContainerLow", "surf"),
    ("kColorSysSurfaceContainer", "surf"), ("kColorSysSurfaceContainerHigh", "surf2"),
    ("kColorSysSurfaceContainerHighest", "hover"), ("kColorSysOnSurface", "fg"),
    ("kColorSysOnSurfaceVariant", "dim"), ("kColorSysOutline", "border"),
    ("kColorSysStateFocusRing", "accent"), ("kColorSysStateFocusHighlight", "hover"),
    ("kColorSysStateHoverOnSubtle", "hover"), ("kColorSysStateHoverOnProminent", "hover"),
    ("kColorSysStateRipplePrimary", "hover"),
    ("kColorMenuBackground", "surf"), ("kColorMenuBorder", "border"),
    ("kColorMenuItemBackgroundSelected", "hover"), ("kColorMenuItemBackgroundHighlighted", "hover"),
    ("kColorMenuItemForeground", "fg"), ("kColorMenuItemForegroundSelected", "fg"),
    ("kColorMenuSeparator", "border"), ("kColorDialogBackground", "surf"),
    ("kColorDialogForeground", "fg"), ("kColorBubbleBackground", "surf"),
    ("kColorButtonBackgroundProminent", "accent"), ("kColorButtonForegroundProminent", "on_accent"),
    ("kColorButtonForeground", "fg"), ("kColorButtonBorder", "border"),
    ("kColorChipBackgroundSelected", "accent"), ("kColorChipForegroundSelected", "on_accent"),
    ("kColorChipIconSelected", "on_accent"),
    ("kColorRadioButtonForegroundChecked", "accent"), ("kColorRadioButtonForegroundUnchecked", "dim"),
    ("kColorToggleButtonTrackOn", "accent"), ("kColorToggleButtonThumbOn", "on_accent"),
    ("kColorToggleButtonThumbOnHover", "on_accent"),
    ("kColorToggleButtonTrackOff", "border"), ("kColorToggleButtonThumbOff", "dim"),
    ("kColorFocusableBorderFocused", "accent"), ("kColorLinkForegroundDefault", "fg"),
    ("kColorAppMenuProfileRowBackground", "surf2"), ("kColorAppMenuProfileRowChipBackground", "hover"),
    ("kColorAppMenuProfileRowChipHovered", "hover"), ("kColorAppMenuRowBackgroundHovered", "hover"),
]
ui_lines = "\n".join(f"  mixer[{s}] = {{{v}}};" for s, v in ui_tokens if re.search(rf"\b{re.escape(s)}\b", ui_ids_txt))

ui_mix = SRC / "ui/color/color_mixers.cc"
umt = ui_mix.read_text(encoding="utf-8")
umt = umt.replace('#include "ui/color/ui_color_mixer.h"', '#include "ui/color/ui_color_mixer.h"\n#include "third_party/skia/include/core/SkColor.h"\n#include "ui/color/color_id.h"\n#include "ui/color/color_mixer.h"\n#include "ui/color/color_provider.h"\n#include "ui/color/color_recipe.h"', 1)
umt = umt.replace("void AddColorMixers(", f"""namespace {{
void AddNyxUiPostMixer(ColorProvider* provider, const ColorProviderKey& key) {{
  const bool dark = key.color_mode == ColorProviderKey::ColorMode::kDark;
  ColorMixer& mixer = provider->AddMixer();
  const SkColor bg = dark ? SkColorSetRGB(0x00, 0x00, 0x00) : SkColorSetRGB(0xF4, 0xF4, 0xF6);
  const SkColor surf = dark ? SkColorSetRGB(0x12, 0x12, 0x15) : SkColorSetRGB(0xFF, 0xFF, 0xFF);
  const SkColor surf2 = dark ? SkColorSetRGB(0x1A, 0x1A, 0x1F) : SkColorSetRGB(0xFA, 0xFA, 0xFA);
  const SkColor hover = dark ? SkColorSetRGB(0x23, 0x23, 0x29) : SkColorSetRGB(0xEA, 0xEA, 0xEF);
  const SkColor fg = dark ? SkColorSetRGB(0xFA, 0xFA, 0xFA) : SkColorSetRGB(0x09, 0x09, 0x0B);
  const SkColor dim = dark ? SkColorSetRGB(0xA1, 0xA1, 0xAA) : SkColorSetRGB(0x71, 0x71, 0x7A);
  const SkColor border = dark ? SkColorSetRGB(0x27, 0x27, 0x2A) : SkColorSetRGB(0xE4, 0xE4, 0xE7);
  const SkColor accent = dark ? SkColorSetRGB(0xFA, 0xFA, 0xFA) : SkColorSetRGB(0x09, 0x09, 0x0B);
  const SkColor on_accent = dark ? SkColorSetRGB(0x09, 0x09, 0x0B) : SkColorSetRGB(0xFF, 0xFF, 0xFF);

{ui_lines}
}}
}}  // namespace

void AddColorMixers(""", 1)
umt = umt.replace("  AddNativePostprocessingMixer(provider, key);\n}", "  AddNativePostprocessingMixer(provider, key);\n  AddNyxUiPostMixer(provider, key);\n}", 1)
ui_mix.write_text(umt, encoding="utf-8")

# chrome/browser/ui/color/chrome_color_mixers.cc (Zinc/Obsidian + Always-Dark Purple Incognito)
chrome_tokens = [
    ("kColorFrameActive", "bg_frame"), ("kColorFrameInactive", "bg_frame"),
    ("kColorToolbar", "bg_surface"), ("kColorTabBackgroundActiveFrameActive", "bg_surface"),
    ("kColorTabBackgroundInactiveFrameActive", "bg_frame"), ("kColorTabBackgroundActiveFrameInactive", "bg_surface"),
    ("kColorTabBackgroundInactiveFrameInactive", "bg_frame"), ("kColorTabForegroundActiveFrameActive", "fg"),
    ("kColorTabForegroundInactiveFrameActive", "dim"), ("kColorToolbarText", "fg"),
    ("kColorToolbarButtonIcon", "fg"), ("kColorToolbarButtonIconHovered", "fg"),
    ("kColorToolbarSeparator", "border"), ("kColorToolbarContentAreaSeparator", "border"),
    ("kColorToolbarSearchFieldBackground", "bg_surface2"), ("kColorToolbarSearchFieldTextColor", "fg"),
    ("kColorOmniboxText", "fg"), ("kColorOmniboxTextDimmed", "dim"),
    ("kColorLocationBarBackground", "bg_surface2"), ("kColorLocationBarBackgroundHovered", "bg_hover"),
    ("kColorLocationBarBorder", "border"), ("kColorSidePanelBackground", "bg_surface"),
    ("kColorSidePanelContentBackground", "bg_frame"), ("kColorSidePanelCardBackground", "bg_surface"),
    ("kColorSidePanelHeaderButtonIcon", "fg"), ("kColorBookmarkBarBackground", "bg_surface"),
    ("kColorAppMenuHighlightDefault", "bg_surface2"), ("kColorAppMenuHighlightPrimary", "bg_surface2"),
    ("kColorAppMenuExpandedForegroundDefault", "fg"), ("kColorAppMenuExpandedForegroundPrimary", "fg"),
    ("kColorAppMenuChipBackground", "bg_hover"), ("kColorAppMenuChipBackgroundHovered", "bg_hover"),
    ("kColorAppMenuChipForeground", "fg"), ("kColorAppMenuYourChromeBackground", "bg_surface2"),
    ("kColorAppMenuYourChromeForeground", "fg"), ("kColorAppMenuBlockButtonBackground", "bg_surface2"),
    ("kColorAppMenuBlockButtonBackgroundHovered", "bg_hover"), ("kColorAppMenuBlockButtonBorder", "border"),
    ("kColorAppMenuBlockButtonForeground", "fg"), ("kColorAppMenuFooterButtonForeground", "fg"),
    ("kColorAppMenuFooterButtonBackgroundHovered", "bg_hover"), ("kColorAppMenuZoomButtonBackground", "bg_surface2"),
    ("kColorAppMenuZoomButtonHover", "bg_hover"), ("kColorAvatarButtonHighlightDefault", "bg_surface2"),
    ("kColorAvatarButtonHighlightDefaultForeground", "fg"), ("kColorAvatarIconGuest", "fg"),
    ("kColorAvatarIconIncognito", "accent"), ("kColorSettingsWebuiPageBackground", "bg_frame"),
    ("kColorWebuiPageBackground", "bg_frame"), ("kColorSettingsSectionBackground", "bg_surface"),
    ("kColorSettingsTitleText", "fg"), ("kColorSettingsRowBackgroundHovered", "bg_hover"),
    ("kColorSettingsRowBackgroundActive", "bg_surface2"), ("kColorSettingsNavMenuItemBackground", "bg_hover"),
    ("kColorSettingsNavMenuItemForeground", "dim"), ("kColorSettingsNavMenuItemForegroundSelected", "fg"),
    ("kColorSettingsNavMenuItemIcon", "dim"), ("kColorThrobber", "fg"),
] + ui_tokens
ch_lines = "\n".join(f"  mixer[{id_expr(s)}] = {{{v}}};" for s, v in chrome_tokens if id_expr(s))

ch_mix = SRC / "chrome/browser/ui/color/chrome_color_mixers.cc"
cmt = ch_mix.read_text(encoding="utf-8")
cmt = cmt.replace(
    '#include "ui/color/color_provider_utils.h"',
    '#include "ui/color/color_provider_utils.h"\n#include "build/build_config.h"\n#include "chrome/browser/ui/color/chrome_color_id.h"\n#include "third_party/skia/include/core/SkColor.h"\n#include "ui/color/color_id.h"\n#include "ui/color/color_mixer.h"\n#include "ui/color/color_provider.h"\n#include "ui/color/color_recipe.h"',
    1,
)
cmt = cmt.replace(
    "void AddChromeColorMixers(",
    f"""namespace {{
void AddNyxChromeMixer(ui::ColorProvider* provider, const ui::ColorProviderKey& key) {{
#if !BUILDFLAG(IS_ANDROID)
  const bool dark_mode = key.color_mode == ui::ColorProviderKey::ColorMode::kDark;
  const bool is_incognito = dark_mode && key.user_color.has_value() &&
                            *key.user_color == SkColorSetRGB(0xA8, 0x55, 0xF7);
  ui::ColorMixer& mixer = provider->AddMixer();
  const SkColor bg_frame = is_incognito ? SkColorSetRGB(0x0B, 0x06, 0x14) : (dark_mode ? SkColorSetRGB(0x00, 0x00, 0x00) : SkColorSetRGB(0xF4, 0xF4, 0xF6));
  const SkColor bg_surface = is_incognito ? SkColorSetRGB(0x15, 0x0D, 0x24) : (dark_mode ? SkColorSetRGB(0x12, 0x12, 0x15) : SkColorSetRGB(0xFF, 0xFF, 0xFF));
  const SkColor bg_surface2 = is_incognito ? SkColorSetRGB(0x1E, 0x12, 0x33) : (dark_mode ? SkColorSetRGB(0x1A, 0x1A, 0x1F) : SkColorSetRGB(0xFA, 0xFA, 0xFA));
  const SkColor bg_hover = is_incognito ? SkColorSetRGB(0x2B, 0x19, 0x47) : (dark_mode ? SkColorSetRGB(0x23, 0x23, 0x29) : SkColorSetRGB(0xEA, 0xEA, 0xEF));
  const SkColor fg = is_incognito ? SkColorSetRGB(0xFA, 0xF5, 0xFF) : (dark_mode ? SkColorSetRGB(0xFA, 0xFA, 0xFA) : SkColorSetRGB(0x09, 0x09, 0x0B));
  const SkColor dim = is_incognito ? SkColorSetRGB(0xC4, 0xB5, 0xFD) : SkColorSetRGB(0x71, 0x71, 0x7A);
  const SkColor border = is_incognito ? SkColorSetRGB(0x33, 0x1F, 0x57) : (dark_mode ? SkColorSetRGB(0x27, 0x27, 0x2A) : SkColorSetRGB(0xE4, 0xE4, 0xE7));
  const SkColor accent = is_incognito ? SkColorSetRGB(0xA8, 0x55, 0xF7) : (dark_mode ? SkColorSetRGB(0xFA, 0xFA, 0xFA) : SkColorSetRGB(0x09, 0x09, 0x0B));
  const SkColor on_accent = is_incognito ? SkColorSetRGB(0x0B, 0x06, 0x14) : (dark_mode ? SkColorSetRGB(0x09, 0x09, 0x0B) : SkColorSetRGB(0xFF, 0xFF, 0xFF));
  const SkColor bg = bg_frame;
  const SkColor surf = bg_surface;
  const SkColor surf2 = bg_surface2;
  const SkColor hover = bg_hover;

{ch_lines}
#endif
}}
}}  // namespace

void AddChromeColorMixers(""",
    1,
)
cmt = cmt.replace(
    "  if (key.app_controller) {\n    key.app_controller->AddColorMixers(provider, key);\n  }\n}",
    "  if (key.app_controller) {\n    key.app_controller->AddColorMixers(provider, key);\n  }\n  AddNyxChromeMixer(provider, key);\n}",
    1,
)
ch_mix.write_text(cmt, encoding="utf-8")

# Wipe ALL Google Blue fallbacks & style WebUI elements cleanly (stylelint-compliant!)
sv = SRC / "ui/webui/resources/cr_elements/cr_shared_vars.css"
if sv.exists():
    svt = sv.read_text(encoding="utf-8")
    for k, v in {
        "232, 240, 254": "244, 244, 246", "210, 227, 252": "228, 228, 231",
        "174, 203, 250": "212, 212, 216", "138, 180, 248": "250, 250, 250",
        "102, 157, 246": "161, 161, 170", "66, 133, 244": "113, 113, 122",
        "26, 115, 232": "9, 9, 11", "25, 103, 210": "9, 9, 11",
        "24, 90, 188": "24, 24, 27", "23, 78, 166": "9, 9, 11",
        "168, 199, 250": "250, 250, 250", "6, 46, 111": "9, 9, 11",
        "11, 87, 208": "9, 9, 11", "0, 74, 119": "39, 39, 42",
        "194, 231, 255": "250, 250, 250", "211, 227, 253": "228, 228, 231",
        "124, 172, 248": "161, 161, 170", "236, 239, 247": "244, 244, 246",
        "168, 203, 250": "250, 250, 250", "4, 125, 183": "63, 63, 70",
        "40, 41, 44": "18, 18, 21", "32, 33, 36": "0, 0, 0",
    }.items():
        svt = svt.replace(k, v)
    sv.write_text(svt, encoding="utf-8")

cr_btn = SRC / "ui/webui/resources/cr_elements/cr_button/cr_button.css"
if cr_btn.exists():
    cbt = cr_btn.read_text(encoding="utf-8")
    cbt = cbt.replace("--cr-button-border-color:  var(--color-button-border,\n      var(--cr-fallback-color-tonal-outline));", "--cr-button-border-color: var(--md-toolbar-border, #3f3f46);")
    cbt = cbt.replace("--cr-button-text-color: var(--color-button-foreground,\n      var(--cr-fallback-color-primary));", "--cr-button-text-color: var(--cr-primary-text-color, #fafafa);")
    cr_btn.write_text(cbt, encoding="utf-8")

cr_tog = SRC / "ui/webui/resources/cr_elements/cr_toggle/cr_toggle.css"
if cr_tog.exists():
    ctt = cr_tog.read_text(encoding="utf-8")
    ctt = ctt.replace("--cr-toggle-bar-width: 26px;", "--cr-toggle-bar-width: 40px;")
    ctt = ctt.replace("--cr-toggle-knob-diameter: 8px;", "--cr-toggle-knob-diameter: 16px;")
    ctt = ctt.replace("--cr-toggle-knob-diameter: 12px;", "--cr-toggle-knob-diameter: 16px;")
    ctt = ctt.replace("--cr-toggle-knob-diameter: 10px;", "--cr-toggle-knob-diameter: 17px;")
    ctt = ctt.replace("--cr-toggle-knob-diameter: 14px;", "--cr-toggle-knob-diameter: 17px;")
    ctt = ctt.replace("  height: 16px;\n", "  height: 22px;\n")
    ctt = ctt.replace("--cr-toggle-knob-center-edge-distance_: 8px;", "--cr-toggle-knob-center-edge-distance_: 11px;")
    cr_tog.write_text(ctt, encoding="utf-8")

nav_css = SRC / "ui/webui/resources/cr_elements/cr_nav_menu_item_style_lit.css"
if nav_css.exists():
    nc = nav_css.read_text(encoding="utf-8")
    nc = nc.replace("  border-end-end-radius: 100px;\n  border-start-end-radius: 100px;", "  border-radius: 9999px;")
    nc = nc.replace("--cr-nav-menu-item-color-selected: var(--google-blue-700);", "--cr-nav-menu-item-color-selected: #09090b;")
    nc = nc.replace("--cr-nav-menu-item-background-color-selected: var(--google-blue-50);", "--cr-nav-menu-item-background-color-selected: #e4e4e7;")
    nc = nc.replace("--cr-nav-menu-item-icon-color-selected: var(--google-blue-600);", "--cr-nav-menu-item-icon-color-selected: #09090b;")
    nc = nc.replace("--cr-nav-menu-item-color-selected: var(--google-grey-900);", "--cr-nav-menu-item-color-selected: #fafafa;")
    nc = nc.replace("--cr-nav-menu-item-background-color-selected: var(--google-blue-300);", "--cr-nav-menu-item-background-color-selected: #27272a;")
    nc = nc.replace("--cr-nav-menu-item-icon-color-selected: black;", "--cr-nav-menu-item-icon-color-selected: #fafafa;")
    nc = nc.replace("margin-inline-end: 2px;\n  margin-inline-start: 1px;", "margin-inline: 8px;\n  margin-block: 2px;")
    nav_css.write_text(nc, encoding="utf-8")

cr_dlg = SRC / "ui/webui/resources/cr_elements/cr_dialog/cr_dialog.css"
if cr_dlg.exists():
    cr_dlg.write_text(cr_dlg.read_text(encoding="utf-8").replace("border-radius: var(--cr-dialog-border-radius, 8px);", "border-radius: var(--cr-dialog-border-radius, 22px);"), encoding="utf-8")

md_css = SRC / "ui/webui/resources/css/md_colors.css"
if md_css.exists():
    md_css.write_text("""/* Copyright 2026 Nyx Browser Contributors. GPL-2.0-only. */

html {
  --md-background-color: #f4f4f6;
  --md-loading-message-color: #71717a;
  --md-toolbar-height: 56px;
  --md-toolbar-border: 1px solid #e4e4e7;
  --cr-primary-text-color: #09090b;
  --cr-secondary-text-color: #71717a;
  --cr-card-background-color: #fff;
  --cr-card-border-radius: 20px;
  --cr-separator-line: 1px solid #e4e4e7;
  --cr-checked-color: #09090b;
  --cr-focused-item-color: rgba(9, 9, 11, 0.08);
  --cr-focus-outline-color: rgba(9, 9, 11, 0.35);
}

@media (prefers-color-scheme: dark) {
  html {
    --md-background-color: #000;
    --md-loading-message-color: #a1a1aa;
    --md-toolbar-border: 1px solid #27272a;
    --cr-primary-text-color: #fafafa;
    --cr-secondary-text-color: #a1a1aa;
    --cr-card-background-color: #121215;
    --cr-separator-line: 1px solid #27272a;
    --cr-checked-color: #fafafa;
    --cr-focused-item-color: rgba(255, 255, 255, 0.08);
    --cr-focus-outline-color: rgba(255, 255, 255, 0.35);
  }
}
""", encoding="utf-8")

# Monochrome Settings SVGs
color_hex_map = {
    "#4285f4": "#a1a1aa", "#1a73e8": "#fafafa", "#8ab4f8": "#fafafa",
    "#1967d2": "#71717a", "#1976d2": "#71717a", "#669df6": "#d4d4d8",
    "#3a7bee": "#52525b", "#185abc": "#52525b", "#174ea6": "#3f3f46",
    "#d2e3fc": "#27272a", "#d6e7fb": "#27272a", "#ceead6": "#27272a",
    "#34a751": "#71717a", "#81c995": "#a1a1aa", "#4bb869": "#71717a",
    "#1e8e3e": "#52525b", "#188038": "#52525b", "#f7bb2a": "#a1a1aa",
    "#f9ab00": "#a1a1aa", "#fcc934": "#d4d4d8", "#ea8600": "#71717a",
    "#e54440": "#71717a", "#f18a81": "#a1a1aa", "#4b87f1": "#a1a1aa",
}
for svg_p in [*list((SRC / "chrome/browser/resources/settings/images").rglob("*.svg")), SRC / "chrome/browser/resources/settings/privacy_page/security/fingerprint_icons.html"]:
    if svg_p.exists():
        st = svg_p.read_text(encoding="utf-8")
        nst = st
        for k, v in color_hex_map.items():
            nst = re.sub(re.escape(k), v, nst, flags=re.IGNORECASE)
        if nst != st:
            svg_p.write_text(nst, encoding="utf-8")

# ==============================================================================
# 6. Clean Settings Layout, Hide Related Services & Fix Settings Search Crash
# ==============================================================================
print("[M2 6/8] Cleaning Settings cards, search bar, responsiveness & fixing Settings search...")

gear_svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><style>circle,path{stroke:#09090b}@media(prefers-color-scheme:dark){circle,path{stroke:#fafafa}}</style><circle cx="12" cy="12" r="3" fill="none" stroke-width="2.1"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.77 1 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z" fill="none" stroke-width="1.9"/></svg>'
s_html = SRC / "chrome/browser/resources/settings/settings.html"
if s_html.exists():
    st = s_html.read_text(encoding="utf-8")
    st = st.replace("<head>", f'<head>\n  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,{urllib.parse.quote(gear_svg)}" />', 1)
    st = st.replace("</style>", "  html, body { background: var(--md-background-color); font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', Roboto, sans-serif; }\n  </style>", 1)
    s_html.write_text(st, encoding="utf-8")

sec_css = SRC / "chrome/browser/resources/settings/settings_page/settings_section.css"
if sec_css.exists():
    sct = sec_css.read_text(encoding="utf-8")
    sct = sct.replace(":host {\n  display: flex;\n  flex-direction: column;\n  outline: none;\n  position: relative;\n}",
                      ":host {\n  display: flex;\n  flex-direction: column;\n  outline: none;\n  position: relative;\n}\n\n:host([hidden]) {\n  display: none !important;\n}", 1)
    sct = sct.replace("#card {\n  background-color: var(--cr-card-background-color);\n  border-radius: var(--cr-card-border-radius);\n  box-shadow: var(--cr-card-shadow);\n  flex: 1;\n  overflow: hidden;\n}",
                      "#card {\n  background-color: var(--cr-card-background-color);\n  border: var(--md-toolbar-border, 1px solid #27272a);\n  border-radius: 20px;\n  box-shadow: none;\n  flex: 1;\n  overflow: hidden;\n}", 1)
    sec_css.write_text(sct, encoding="utf-8")

sui_css = SRC / "chrome/browser/resources/settings/settings_ui/settings_ui.css"
if sui_css.exists():
    sut = sui_css.read_text(encoding="utf-8")
    sut = sut.replace("#left,\n#main,\n#right {\n  flex: 1 1 0;\n}", "#right {\n  display: none;\n}", 1)
    sut = sut.replace("#left {\n  height: 100%;\n  position: sticky;\n  top: 0;\n}", "#left {\n  flex: 0 0 auto;\n  height: 100%;\n  position: sticky;\n  top: 0;\n}", 1)
    sut = sut.replace("#main {\n  flex-basis: var(--settings-main-basis);\n}", "#main {\n  box-sizing: border-box;\n  flex: 1 1 auto;\n  margin-inline: auto;\n  max-width: 760px;\n  min-width: 0;\n  padding: 0 20px;\n}", 1)
    sut = sut.replace(":host-context([settings-refresh-2026]) cr-toolbar::part(search-field) {\n  height: 28px;\n  padding: 4px 10px;\n}", ":host-context([settings-refresh-2026]) cr-toolbar::part(search-field) {\n  background: var(--md-background-color);\n  border: var(--md-toolbar-border);\n  border-radius: 9999px;\n  height: 40px;\n  max-width: 540px;\n  padding: 4px 16px;\n  width: 100%;\n}", 1)
    sut += "\n@media (max-width: 900px) {\n  #left {\n    display: none;\n  }\n\n  #main {\n    padding: 0 10px;\n  }\n}\n"
    sui_css.write_text(sut, encoding="utf-8")

sm_html = SRC / "chrome/browser/resources/settings/settings_menu/settings_menu.html.ts"
if sm_html.exists():
    smh = sm_html.read_text(encoding="utf-8")
    smh = smh.replace('<cr-icon icon="cr:chrome-product"></cr-icon>', '<cr-icon icon="cr:settings-filled"></cr-icon>')
    smh = smh.replace('?hidden="${!this.showAiPageMenuItem_()}"', "hidden")
    sm_html.write_text(smh, encoding="utf-8")

ppl_html = SRC / "chrome/browser/resources/settings/people_page/people_page.html.ts"
if ppl_html.exists():
    pt = ppl_html.read_text(encoding="utf-8")
    pt = pt.replace("this.shouldShowSyncAccountControl_()", "false")
    pt = pt.replace('?hidden="${this.shouldHideSyncSetupLinkRow_()}"', "hidden")
    pt = pt.replace('?hidden="${!this.shouldHideSyncSetupLinkRow_()}"', "hidden")
    pt = pt.replace('?hidden="${!this.shouldShowGoogleAccount_}"', "hidden")
    pt = pt.replace("hidden hidden", "hidden")
    ppl_html.write_text(pt, encoding="utf-8")

for af_rel in ["chrome/browser/resources/settings/autofill_page/autofill_page.html.ts", "chrome/browser/resources/settings/autofill_page/autofill_page_v2.html.ts"]:
    af_p = SRC / af_rel
    if af_p.exists():
        af_p.write_text(af_p.read_text(encoding="utf-8").replace('<settings-section page-title="$i18n{yourSavedInfoRelatedServicesTitle}">', '<settings-section hidden page-title="$i18n{yourSavedInfoRelatedServicesTitle}">'), encoding="utf-8")

# Fix generated.safe_browsing Settings Search crash cleanly
sh_ts = SRC / "chrome/browser/resources/settings/safety_hub/safety_hub_page.ts"
if sh_ts.exists():
    sht = sh_ts.read_text(encoding="utf-8")
    sht = sht.replace("'generated.safe_browsing': 'safeBrowsingPref_',", "")
    sh_ts.write_text(sht, encoding="utf-8")

pg_ts = SRC / "chrome/browser/resources/settings/privacy_page/privacy_guide/privacy_guide_page.ts"
if pg_ts.exists():
    pgt = pg_ts.read_text(encoding="utf-8")
    pgt = pgt.replace("      'generated.safe_browsing',\n", "")
    pgt = re.sub(r"PrefService\.getInstance\(\)\s*\.getPref<SafeBrowsingSetting>\(\s*'generated\.safe_browsing'\s*\)\s*\.value", "0 as SafeBrowsingSetting", pgt)
    pg_ts.write_text(pgt, encoding="utf-8")

# ==============================================================================
# 7. Brave-Style Left Vertical Tabs, Rounded Corners & Seamless Inner Frame
# ==============================================================================
print("[M2 7/8] Enabling Brave-style Left Vertical Tabs, 4-corner Linux rounding & seamless viewport...")

tab_prefs = SRC / "chrome/browser/ui/tabs/tab_strip_prefs.cc"
tab_prefs.write_text(tab_prefs.read_text(encoding="utf-8").replace("registry->RegisterBooleanPref(prefs::kVerticalTabsEnabled, false);", "registry->RegisterBooleanPref(prefs::kVerticalTabsEnabled, true);"), encoding="utf-8")

lc_cc = SRC / "chrome/browser/ui/layout_constants.cc"
if lc_cc.exists():
    lt = lc_cc.read_text(encoding="utf-8")
    lt = lt.replace("case LayoutConstant::kVerticalTabMinWidth:\n      return 32;", "case LayoutConstant::kVerticalTabMinWidth:\n      return 44;")
    lt = lt.replace("case LayoutConstant::kVerticalTabPinnedHeight:\n      return 32;", "case LayoutConstant::kVerticalTabPinnedHeight:\n      return 40;")
    lt = lt.replace("case LayoutConstant::kVerticalTabStripButtonIconSize:\n      return 20;", "case LayoutConstant::kVerticalTabStripButtonIconSize:\n      return 18;")
    lc_cc.write_text(lt, encoding="utf-8")

app_html = SRC / "chrome/browser/resources/settings/appearance_page/appearance_page.html.ts"
if app_html.exists():
    at = app_html.read_text(encoding="utf-8")
    anchor = 'label="$i18n{showVerticalTabsExpandOnHover}">\n        </settings-toggle-button>\n      ` : \'\'}'
    if anchor in at:
        at = at.replace(anchor, anchor + '''
      <settings-toggle-button id="nyxPinEverythingMenu"
          pref-key="everything_menu.pinned_to_tabstrip"
          label="Show tab overview button in sidebar">
      </settings-toggle-button>
      <settings-toggle-button id="nyxSidePanelAlignment"
          pref-key="side_panel.is_right_aligned"
          label="Show side panel (bookmarks &amp; tools) on right side">
      </settings-toggle-button>''', 1)
        app_html.write_text(at, encoding="utf-8")

bfv = SRC / "chrome/browser/ui/views/frame/browser_frame_view_linux.cc"
if bfv.exists():
    bt = bfv.read_text(encoding="utf-8")
    bt = bt.replace("  float radius = GetRestoredCornerRadiusDip();\n", "").replace("    const float radius_dip = GetRestoredCornerRadiusDip();\n", "")
    bt = bt.replace("gfx::RoundedCornersF(radius, radius, 0, 0)", "gfx::RoundedCornersF(14.f)").replace("gfx::RoundedCornersF(radius_dip, radius_dip, 0, 0)", "gfx::RoundedCornersF(14.f)")
    bfv.write_text(bt, encoding="utf-8")

menu_cfg = SRC / "ui/views/controls/menu/menu_config.cc"
if menu_cfg.exists():
    menu_cfg.write_text(menu_cfg.read_text(encoding="utf-8").replace("  return corner_radius;", "  return 16;").replace("    return auxiliary_corner_radius;", "    return 16;"), encoding="utf-8")

layout_prov = SRC / "ui/views/layout/layout_provider.cc"
if layout_prov.exists():
    lpt = layout_prov.read_text(encoding="utf-8")
    lpt = lpt.replace("    case ShapeSysTokens::kXSmall:\n      return 4;", "    case ShapeSysTokens::kXSmall:\n      return 8;")
    lpt = lpt.replace("    case ShapeSysTokens::kSmall:\n      return 8;", "    case ShapeSysTokens::kSmall:\n      return 12;")
    lpt = lpt.replace("    case ShapeSysTokens::kMediumSmall:\n      return 12;", "    case ShapeSysTokens::kMediumSmall:\n      return 16;")
    lpt = lpt.replace("    case ShapeSysTokens::kMedium:\n      return 16;", "    case ShapeSysTokens::kMedium:\n      return 20;")
    layout_prov.write_text(lpt, encoding="utf-8")

# Seamless inner background behind webview (zero Aura X11/Wayland checkerboard cutouts!)
mcbv = SRC / "chrome/browser/ui/views/frame/multi_contents_background_view.cc"
if mcbv.exists():
    mcbt = mcbv.read_text(encoding="utf-8")
    mcbt = mcbt.replace("ThemedBackground::PaintBackground(canvas, this, browser_view_);", "ThemedBackground::PaintBackground(canvas, this, browser_view_, ThemedBackground::ThemeChoice::kToolbarTheme);")
    mcbt = mcbt.replace("ThemedBackground::GetBackgroundColor(this, browser_view_)", "ThemedBackground::GetBackgroundColor(this, browser_view_, ThemedBackground::ThemeChoice::kToolbarTheme)")
    mcbv.write_text(mcbt, encoding="utf-8")

mcv = SRC / "chrome/browser/ui/views/frame/multi_contents_view.cc"
if mcv.exists():
    mcvt = mcv.read_text(encoding="utf-8")
    mcvt = mcvt.replace("  const bool show_background =\n      drop_target_view_->GetVisible() || IsInSplitView();", "  const bool show_background = true;")
    mcvt = mcvt.replace("  background_view_->SetRoundedCorners(radii);", "  background_view_->SetRoundedCorners(gfx::RoundedCornersF());")
    mcvt = mcvt.replace("  contents_separators_.corner_separator->SetProperty(\n      views::kElementIdentifierKey, kContentsSeparatorTopCornerElementId);", "  contents_separators_.corner_separator->SetProperty(\n      views::kElementIdentifierKey, kContentsSeparatorTopCornerElementId);\n  contents_separators_.corner_separator->SetVisible(false);")
    mcv.write_text(mcvt, encoding="utf-8")

# ==============================================================================
# 8. nyx:// Scheme Alias, Kill ungoogled-first-run & Bundle Nyx WebUI
# ==============================================================================
print("[M2 8/8] Wiring nyx:// scheme, killing ungoogled-first-run & bundling Nyx WebUI...")

cbm = SRC / "chrome/browser/chrome_browser_main.cc"
cbm.write_text(cbm.read_text(encoding="utf-8").replace('browser_creator_->AddFirstRunTabs({GURL("chrome://ungoogled-first-run")});', 'browser_creator_->AddFirstRunTabs({GURL("chrome://newtab")});'), encoding="utf-8")

uf = SRC / "components/url_formatter/url_fixer.cc"
if uf.exists():
    uft = uf.read_text(encoding="utf-8")
    uft = uft.replace("(scheme == url::kAboutScheme) || (scheme == kChromeUIScheme);", '(scheme == url::kAboutScheme) || (scheme == kChromeUIScheme) || (scheme == "nyx");', 1)
    uft = uft.replace("std::string url(scheme == url::kAboutScheme ? kChromeUIScheme : scheme);", 'std::string url((scheme == url::kAboutScheme || scheme == "nyx") ? kChromeUIScheme : scheme);', 1)
    uf.write_text(uft, encoding="utf-8")

lbm = SRC / "components/omnibox/browser/location_bar_model_impl.cc"
if lbm.exists():
    lt = lbm.read_text(encoding="utf-8")
    old_fmt = """  const std::u16string formatted_text =
      delegate_->FormattedStringWithEquivalentMeaning(
          url, url_formatter::FormatUrl(url, format_types,
                                        base::UnescapeRule::NORMAL, nullptr,
                                        nullptr, nullptr));"""
    new_fmt = """  std::u16string formatted_text =
      delegate_->FormattedStringWithEquivalentMeaning(
          url, url_formatter::FormatUrl(url, format_types,
                                        base::UnescapeRule::NORMAL, nullptr,
                                        nullptr, nullptr));
  if (url.SchemeIs("chrome") && formatted_text.starts_with(u"chrome://")) {
    formatted_text.replace(0, 9, u"nyx://");
  }"""
    if old_fmt in lt:
        lbm.write_text(lt.replace(old_fmt, new_fmt, 1), encoding="utf-8")

# Always route chrome://newtab to Nyx NewTabPageUI
search_cc = SRC / "chrome/browser/search/search.cc"
stxt = search_cc.read_text(encoding="utf-8")
stxt = stxt.replace("const GURL local_url(default_is_google\n                             ? chrome::ChromeUINewTabPageURLAsGURL()\n                             : GURL(chrome::kChromeUINewTabPageThirdPartyURL));", "const GURL local_url(chrome::ChromeUINewTabPageURLAsGURL());")
stxt = stxt.replace("    const bool default_is_google = DefaultSearchProviderIsGoogle(profile);\n", "")
search_cc.write_text(stxt, encoding="utf-8")

# Bundle Nyx Onboarding + Home Screen into chrome://new-tab-page (TrustedTypes-safe, scoped CSS!)
ntp_res = SRC / "chrome/browser/resources/new_tab_page"
onb_raw = (NYX_DIR / "ui/onboarding/index.html").read_text(encoding="utf-8")
nt_raw = (NYX_DIR / "ui/newtab/index.html").read_text(encoding="utf-8")

onb_css = re.search(r"<style>(.*?)</style>", onb_raw, flags=re.DOTALL).group(1)
onb_body = re.search(r"<body>(.*?)<script>", onb_raw, flags=re.DOTALL).group(1).strip()
onb_js = re.search(r"<script>(.*)</script>", onb_raw, flags=re.DOTALL).group(1).strip()

nt_css = re.search(r"<style>(.*?)</style>", nt_raw, flags=re.DOTALL).group(1)
nt_body = re.search(r"<body>(.*?)<script>", nt_raw, flags=re.DOTALL).group(1).strip()
nt_js = re.search(r"<script>(.*)</script>", nt_raw, flags=re.DOTALL).group(1).strip()

# Prevent duplicate body/html rules from colliding & make Onboarding scroll cleanly from top
onb_css_scoped = onb_css.replace("html, body {", "#nyxOnboardingRoot_noop {").replace("body {", "#nyxOnboardingRoot {")
nt_body = nt_body.replace('<a class="btn" href="../onboarding/index.html">Run Setup</a>', '<button class="btn" id="runSetupBtn" type="button">Run Setup</button>')

home_svg = '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24"><style>path{fill:#09090b}@media(prefers-color-scheme:dark){path{fill:#fafafa}}</style><path d="M12 3.5L3 11.2H5.5V20H10V14.2H14V20H18.5V11.2H21L12 3.5Z"/></svg>'

combined_css = f"""{nt_css}

#nyxOnboardingRoot {{
  position: fixed; inset: 0; z-index: 120; overflow-y: auto;
  background: var(--bg); color: var(--text);
  display: none; flex-direction: column; align-items: center; justify-content: flex-start;
  padding: max(1.25rem, env(safe-area-inset-top) + 1rem) clamp(0.75rem, 3vw, 1.5rem) max(3.5rem, env(safe-area-inset-bottom) + 2rem);
  text-align: center;
}}
html[data-onboarding="1"] #nyxOnboardingRoot {{ display: flex; }}
html[data-onboarding="1"] #nyxHomeRoot {{ display: none !important; }}
{onb_css_scoped}
"""
(ntp_res / "nyx_newtab.css").write_text(combined_css, encoding="utf-8")

combined_html = f"""<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <link rel="icon" type="image/svg+xml" href="data:image/svg+xml,{urllib.parse.quote(home_svg)}" />
  <link rel="stylesheet" href="nyx_newtab.css" />
  <title>Nyx</title>
</head>
<body>
  <div id="nyxOnboardingRoot">
{onb_body}
  </div>
  <div id="nyxHomeRoot">
{nt_body}
  </div>
  <script src="nyx_newtab.js"></script>
</body>
</html>
"""
(ntp_res / "new_tab_page.html").write_text(combined_html, encoding="utf-8")

# Merge JS cleanly inside separate scopes sharing store/root
nt_js_clean = nt_js.replace('window.location.replace("../onboarding/index.html");', 'root.dataset.onboarding = "1";')
onb_js_inner = re.sub(r'function nyxSvg.*?const store = \{.*?\};', '', onb_js, flags=re.DOTALL)
onb_js_inner = onb_js_inner.replace('window.location.href = "../newtab/index.html";', 'delete root.dataset.onboarding;')

(ntp_res / "nyx_newtab.js").write_text(
    nt_js_clean + "\n\n(() => {\n  const rsb = document.getElementById('runSetupBtn');\n  if (rsb) rsb.onclick = () => { settingsModal.classList.remove('open'); root.dataset.onboarding = '1'; };\n})();\n\n(() => {\n" + onb_js_inner + "\n})();\n",
    encoding="utf-8",
)

ntp_gn = ntp_res / "BUILD.gn"
btxt = ntp_gn.read_text(encoding="utf-8")
if 'generate_grd("nyx_grdp")' not in btxt:
    btxt = btxt.replace("  extra_grdp_deps = [", '  extra_grdp_deps = [\n    ":nyx_grdp",', 1)
    btxt = btxt.replace("  extra_grdp_files = [", '  extra_grdp_files = [\n    "$target_gen_dir/nyx_resources.grdp",', 1)
    btxt += """
generate_grd("nyx_grdp") {
  grd_prefix = "new_tab_page"
  out_grd = "$target_gen_dir/nyx_resources.grdp"
  input_files = [
    "nyx_newtab.css",
    "nyx_newtab.js",
  ]
  input_files_base_dir = rebase_path(".", "//")
}
"""
    ntp_gn.write_text(btxt, encoding="utf-8")

ntp_ui_cc = SRC / "chrome/browser/ui/webui/new_tab_page/new_tab_page_ui.cc"
utxt = ntp_ui_cc.read_text(encoding="utf-8")
utxt = utxt.replace(
    '      network::mojom::CSPDirectiveName::MediaSrc,\n      "media-src blob: data: \'self\';");',
    '      network::mojom::CSPDirectiveName::MediaSrc,\n      "media-src blob: data: \'self\';");\n  source->OverrideContentSecurityPolicy(\n      network::mojom::CSPDirectiveName::ImgSrc,\n      "img-src https: data: blob: chrome: \'self\';");\n  source->OverrideContentSecurityPolicy(\n      network::mojom::CSPDirectiveName::StyleSrc,\n      "style-src \'unsafe-inline\' \'self\';");',
    1,
)
ntp_ui_cc.write_text(utxt, encoding="utf-8")

# Bundle Nyx Incognito page
purple_shield_svg = (
    '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 24 24">'
    '<rect width="24" height="24" rx="6" fill="#150d24"/>'
    '<path d="M12 3L18 5.5V11C18 15.5 15.5 19.5 12 21C8.5 19.5 6 15.5 6 11V5.5L12 3Z" fill="none" stroke="#a855f7" stroke-width="2"/>'
    '</svg>'
)
purple_uri = "data:image/svg+xml," + urllib.parse.quote(purple_shield_svg)
incog_src = (NYX_DIR / "ui/newtab/incognito.html").read_text(encoding="utf-8")
incog_src = incog_src.replace('<html lang="en">', '<html dir="$i18n{textdirection}" lang="$i18n{language}">').replace('<title>Nyx Incognito</title>', '<title>$i18n{title}</title>')
incog_src = incog_src.replace("<head>", f'<head>\n  <link rel="icon" type="image/svg+xml" href="{purple_uri}" />', 1)
incog_src = re.sub(
    r"body\s*\{[^}]*\}",
    "body { margin: 0; min-height: 100dvh; display: flex; flex-direction: column; align-items: center; justify-content: flex-start; padding: clamp(1rem, 3.5vw, 2.5rem); box-sizing: border-box; background: var(--bg); color: var(--text); font-family: -apple-system, BlinkMacSystemFont, \"Inter\", \"Segoe UI\", Roboto, sans-serif; }",
    incog_src, count=1,
)
incog_src = re.sub(
    r"\.card\s*\{[^}]*\}",
    ".card { max-width: 44rem; width: 100%; margin: auto; box-sizing: border-box; background: var(--surface); border: 1px solid var(--border); border-radius: clamp(18px, 3vw, 24px); padding: clamp(1.1rem, 3vw, 2rem); display: flex; flex-direction: column; gap: 1.15rem; }",
    incog_src, count=1,
)
(SRC / "chrome/browser/resources/new_tab_page_incognito_guest/incognito_tab.html").write_text(incog_src, encoding="utf-8")

print("✅ Milestone 2 applied cleanly from pristine baseline!")
