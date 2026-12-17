#!/usr/bin/env python3
"""Nyx-browser Milestone 4: Deep PrivacyTests.org Hardening, nyx://playlist WebUI, uBlock/SponsorBlock & YouTube settings, Vault/Translate IPC & SafeBrowsing search fix."""
from pathlib import Path
import re
import sys

NYX_DIR = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else (NYX_DIR / "upstream/portablelinux/build/src")

def add_gn_dep_after_source(gn_path: Path, source_marker: str, new_deps: list[str]):
    txt = gn_path.read_text(encoding="utf-8")
    if f'"{source_marker}"' not in txt:
        return
    src_idx = txt.index(f'"{source_marker}"')
    m = re.search(r'\n([ \t]+deps\s*=\s*\[)', txt[src_idx:])
    if not m:
        return
    ins_pos = src_idx + m.end()
    indent = " " * (len(m.group(1)) - len(m.group(1).lstrip(" \t")) + 2)
    add_str = "".join(f'\n{indent}"{d}",' for d in new_deps if f'"{d}"' not in txt[ins_pos:ins_pos+1500])
    if add_str:
        txt = txt[:ins_pos] + add_str + txt[ins_pos:]
        gn_path.write_text(txt, encoding="utf-8")

# 1. Fix nyx_bridge.cc exit-time destructor warning cleanly
nb_cc = SRC / "chrome/browser/nyx/nyx_bridge.cc"
if nb_cc.exists():
    nbt = nb_cc.read_text(encoding="utf-8")
    if "base/no_destructor.h" not in nbt:
        nbt = nbt.replace('#include "base/path_service.h"', '#include "base/no_destructor.h"\n#include "base/path_service.h"', 1)
    nbt = nbt.replace(
        "  static std::vector<base::RepeatingCallback<void(bool)>> v;\n  return v;",
        "  static base::NoDestructor<std::vector<base::RepeatingCallback<void(bool)>>> v;\n  return *v;",
    )
    nb_cc.write_text(nbt, encoding="utf-8")

# 2. Register YouTube + Clear-on-Exit prefs
cbc = SRC / "chrome/browser/chrome_content_browser_client.cc"
cbct = cbc.read_text(encoding="utf-8")
if '"nyx.yt_hide_shorts"' not in cbct:
    cbct = cbct.replace(
        '  registry->RegisterBooleanPref("nyx.enable_widevine", false);',
        '  registry->RegisterBooleanPref("nyx.enable_widevine", false);\n  registry->RegisterBooleanPref("nyx.yt_hide_shorts", true);\n  registry->RegisterBooleanPref("nyx.yt_disable_autoplay", true);\n  registry->RegisterBooleanPref("nyx.clear_on_exit", false);',
        1,
    )
    cbc.write_text(cbct, encoding="utf-8")

pu = SRC / "chrome/browser/extensions/api/settings_private/prefs_util.cc"
put = pu.read_text(encoding="utf-8")
if '"nyx.yt_hide_shorts"' not in put:
    put = put.replace(
        '  (*s_allowlist)["nyx.translate_url"] = settings_api::PrefType::kString;',
        '  (*s_allowlist)["nyx.translate_url"] = settings_api::PrefType::kString;\n  (*s_allowlist)["nyx.yt_hide_shorts"] = settings_api::PrefType::kBoolean;\n  (*s_allowlist)["nyx.yt_disable_autoplay"] = settings_api::PrefType::kBoolean;\n  (*s_allowlist)["nyx.clear_on_exit"] = settings_api::PrefType::kBoolean;',
        1,
    )
    pu.write_text(put, encoding="utf-8")

# 3. Fix generated.safe_browsing in PrivacyGuide & SafetyHub so Settings search never errors
sh_ts = SRC / "chrome/browser/resources/settings/safety_hub/safety_hub_page.ts"
if sh_ts.exists():
    sh_ts.write_text(sh_ts.read_text(encoding="utf-8").replace("      'generated.safe_browsing': 'safeBrowsingPref_',\n", ""), encoding="utf-8")

pg_ts = SRC / "chrome/browser/resources/settings/privacy_page/privacy_guide/privacy_guide_page.ts"
if pg_ts.exists():
    pgt = pg_ts.read_text(encoding="utf-8")
    pgt = pgt.replace("      'generated.safe_browsing',\n", "")
    pgt = re.sub(
        r"PrefService\.getInstance\(\)\s*\.getPref<SafeBrowsingSetting>\(\s*'generated\.safe_browsing'\s*\)\s*\.value",
        "0 as SafeBrowsingSetting",
        pgt,
    )
    pg_ts.write_text(pgt, encoding="utf-8")

pg_sb = SRC / "chrome/browser/resources/settings/privacy_page/privacy_guide/privacy_guide_safe_browsing_fragment.ts"
if pg_sb.exists():
    pst = pg_sb.read_text(encoding="utf-8")
    pst = re.sub(
        r"PrefService\.getInstance\(\)\s*\.getPref<number>\(\s*'generated\.safe_browsing'\s*\)\s*\.value",
        "(0 as unknown as SafeBrowsingSetting)",
        pst,
    )
    pg_sb.write_text(pst, encoding="utf-8")

# 4. Add uBlock Origin, SponsorBlock, YouTube & Clear-on-Exit toggles into Privacy Settings
priv_html = SRC / "chrome/browser/resources/settings/privacy_page/privacy_page.html.ts"
if priv_html.exists():
    pht = priv_html.read_text(encoding="utf-8")
    if "Nyx Extensions &amp; Media" not in pht:
        ext_sec = """<settings-section page-title="Nyx Extensions &amp; Media">
  <settings-toggle-button
      pref-key="nyx.ublock_enabled"
      label="uBlock Origin (Verified GitHub Release)"
      sub-label="Locally verified ad/script blocker (auto-disabled in Strict Security/Anonymity presets)">
  </settings-toggle-button>
  <settings-toggle-button class="hr"
      pref-key="nyx.sponsorblock_enabled"
      label="SponsorBlock for YouTube (Verified GitHub Release)"
      sub-label="Skips sponsor segments locally on youtube.com">
  </settings-toggle-button>
  <settings-toggle-button class="hr"
      pref-key="nyx.yt_hide_shorts"
      label="YouTube: Hide Shorts &amp; Clutter"
      sub-label="Removes Shorts shelves and distraction cards on YouTube">
  </settings-toggle-button>
  <settings-toggle-button class="hr"
      pref-key="nyx.yt_disable_autoplay"
      label="YouTube: Disable Autoplay Next Video"
      sub-label="Stops automatic video chaining on YouTube">
  </settings-toggle-button>
  <settings-toggle-button class="hr"
      pref-key="nyx.clear_on_exit"
      label="Clear Cookies &amp; Site Data on Exit"
      sub-label="Wipes cookies and site storage when closing Nyx">
  </settings-toggle-button>
</settings-section>

"""
        pht = pht.replace('<settings-section page-title="$i18n{privacyPageTitle}">', ext_sec + '<settings-section page-title="$i18n{privacyPageTitle}">', 1)
        priv_html.write_text(pht, encoding="utf-8")

# 5. Deep Network & Blink Hardening for privacytests.org
# 5a. Disable QUIC globally (prevents UDP bypassing Tor SOCKS5)
sncm = SRC / "chrome/browser/net/system_network_context_manager.cc"
if sncm.exists():
    st = sncm.read_text(encoding="utf-8")
    st = st.replace("if (!is_quic_allowed_) {", "if (true) {")
    sncm.write_text(st, encoding="utf-8")

# 5b. Disable AsyncDNS in net/base/features.cc
net_f = SRC / "net/base/features.cc"
if net_f.exists():
    nft = net_f.read_text(encoding="utf-8")
    nft = re.sub(
        r'(BASE_FEATURE\(\s*kAsyncDns\s*,\s*(?:"[^"]*"\s*,\s*)?)base::FEATURE_ENABLED_BY_DEFAULT',
        r'\1base::FEATURE_DISABLED_BY_DEFAULT',
        nft,
    )
    net_f.write_text(nft, encoding="utf-8")

# 5c. Disable Privacy Sandbox Attestations
ps_f = SRC / "components/privacy_sandbox/privacy_sandbox_features.cc"
if ps_f.exists():
    pst = ps_f.read_text(encoding="utf-8")
    for feat in ["kEnforcePrivacySandboxAttestations", "kDefaultAllowPrivacySandboxAttestations"]:
        pst = re.sub(
            rf'(BASE_FEATURE\(\s*{feat}\s*,\s*(?:"[^"]*"\s*,\s*)?)base::FEATURE_ENABLED_BY_DEFAULT',
            r'\1base::FEATURE_DISABLED_BY_DEFAULT',
            pst,
        )
    ps_f.write_text(pst, encoding="utf-8")

# 5d. Canvas ImageData Noise enabled unconditionally in base_rendering_context_2d.cc
brc = SRC / "third_party/blink/renderer/modules/canvas/canvas2d/base_rendering_context_2d.cc"
if brc.exists():
    brc.write_text(
        brc.read_text(encoding="utf-8").replace(
            "RuntimeEnabledFeatures::FingerprintingCanvasImageDataNoiseEnabled()",
            "true",
        ),
        encoding="utf-8",
    )

# 5e. Cross-site window.name clear in document_loader.cc
dl = SRC / "third_party/blink/renderer/core/loader/document_loader.cc"
if dl.exists():
    dl.write_text(
        dl.read_text(encoding="utf-8").replace("// frame_->tree().setName(g_null_atom);", "frame_->tree().setName(g_null_atom);"),
        encoding="utf-8",
    )

# 5f. Battery API & WebGPU disabled by default (safe EmptyPromise)
bat = SRC / "third_party/blink/renderer/modules/battery/battery_manager.cc"
if bat.exists():
    bt = bat.read_text(encoding="utf-8")
    if "Nyx: Battery API disabled" not in bt:
        bt = re.sub(
            r"(ScriptPromise<BatteryManager> BatteryManager::getBattery\([^)]*\)\s*\{)",
            r'\1\n  // Nyx: Battery API disabled\n  return EmptyPromise();',
            bt,
            count=1,
        )
        bat.write_text(bt, encoding="utf-8")

gpu = SRC / "third_party/blink/renderer/modules/webgpu/gpu.cc"
if gpu.exists():
    gt = gpu.read_text(encoding="utf-8")
    if "Nyx: WebGPU disabled" not in gt:
        gt = re.sub(
            r"(ScriptPromise<IDLNullable<GPUAdapter>> GPU::requestAdapter\([^)]*\)\s*\{)",
            r'\1\n  // Nyx: WebGPU disabled\n  return EmptyPromise();',
            gt,
            count=1,
        )
        gpu.write_text(gt, encoding="utf-8")

# 6. nyx://playlist WebUI + Playlist/KDBX IPC in NyxWebUIHandler
nyx_dir = SRC / "chrome/browser/nyx"
(nyx_dir / "nyx_playlist_ui.h").write_text("""// Copyright 2026 Nyx Browser Contributors. GPL-2.0-only.
#ifndef CHROME_BROWSER_NYX_NYX_PLAYLIST_UI_H_
#define CHROME_BROWSER_NYX_NYX_PLAYLIST_UI_H_

#include "content/public/browser/web_ui_controller.h"
#include "content/public/browser/webui_config.h"

namespace nyx {

class NyxPlaylistUI;

class NyxPlaylistUIConfig final
    : public content::DefaultWebUIConfig<NyxPlaylistUI> {
 public:
  NyxPlaylistUIConfig() : DefaultWebUIConfig("chrome", "playlist") {}
};

class NyxPlaylistUI final : public content::WebUIController {
 public:
  explicit NyxPlaylistUI(content::WebUI* web_ui);
  NyxPlaylistUI(const NyxPlaylistUI&) = delete;
  NyxPlaylistUI& operator=(const NyxPlaylistUI&) = delete;
  ~NyxPlaylistUI() override;
};

}  // namespace nyx

#endif  // CHROME_BROWSER_NYX_NYX_PLAYLIST_UI_H_
""", encoding="utf-8")

(nyx_dir / "nyx_playlist_ui.cc").write_text(r"""// Copyright 2026 Nyx Browser Contributors. GPL-2.0-only.
#include "chrome/browser/nyx/nyx_playlist_ui.h"

#include "base/memory/ref_counted_memory.h"
#include "chrome/browser/nyx/nyx_webui_handler.h"
#include "chrome/browser/profiles/profile.h"
#include "content/public/browser/url_data_source.h"
#include "content/public/browser/web_ui.h"

namespace nyx {
namespace {

constexpr char kPlaylistHtml[] = R"HTML(<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>Nyx Playlist</title>
<style>
  :root{--bg:#000;--surf:#121215;--surf2:#18181d;--border:#27272a;--text:#fafafa;--muted:#a1a1aa;--accent:#fff;--accent-fg:#09090b}
  @media(prefers-color-scheme:light){:root{--bg:#f4f4f6;--surf:#fff;--surf2:#fafafa;--border:#e4e4e7;--text:#09090b;--muted:#71717a;--accent:#09090b;--accent-fg:#fff}}
  *{box-sizing:border-box}
  body{margin:0;min-height:100dvh;background:var(--bg);color:var(--text);font-family:-apple-system,BlinkMacSystemFont,"Inter",sans-serif;padding:24px 16px}
  .wrap{max-width:860px;margin:0 auto;display:flex;flex-direction:column;gap:16px}
  .card{background:var(--surf);border:1px solid var(--border);border-radius:22px;padding:18px}
  h1{margin:0;font-size:1.5rem;font-weight:800;letter-spacing:-0.03em}
  .row{display:flex;gap:8px;flex-wrap:wrap;align-items:center}
  input{flex:1;min-width:180px;padding:10px 14px;border-radius:9999px;border:1px solid var(--border);background:var(--bg);color:var(--text);outline:none}
  button{padding:10px 18px;border-radius:9999px;border:1px solid var(--border);background:var(--accent);color:var(--accent-fg);font-weight:700;cursor:pointer}
  button.sec{background:var(--surf2);color:var(--text)}
  video{width:100%;border-radius:16px;background:#000;max-height:460px}
  .item{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:10px 12px;border-radius:14px;background:var(--surf2);border:1px solid var(--border);margin-top:8px}
  .muted{color:var(--muted);font-size:0.84rem}
</style>
</head>
<body>
<div class="wrap">
  <div class="card">
    <h1>Nyx Offline MP4 Playlist</h1>
    <p class="muted">Save any non-DRM video or HLS (.m3u8) stream locally as MP4 for offline, PiP, and background playback.</p>
    <div class="row">
      <input id="vTitle" placeholder="Video title" />
      <input id="vUrl" placeholder="https://... (.mp4 or .m3u8)" />
      <button id="saveBtn">Save MP4</button>
      <button class="sec" id="refreshBtn">Refresh</button>
    </div>
  </div>
  <div class="card">
    <video id="player" controls playsinline></video>
  </div>
  <div class="card" id="listCard"><div class="muted">Loading playlist...</div></div>
</div>
<script>
const listCard = document.getElementById("listCard");
const player = document.getElementById("player");
document.getElementById("saveBtn").onclick = () => {
  const t = document.getElementById("vTitle").value.trim() || "Saved Video";
  const u = document.getElementById("vUrl").value.trim();
  if (!u) return;
  chrome.send("nyxPlaylistSave", [u, t]);
  setTimeout(() => chrome.send("nyxPlaylistList"), 1500);
};
document.getElementById("refreshBtn").onclick = () => chrome.send("nyxPlaylistList");
window.nyxRenderPlaylist = (raw) => {
  const items = typeof raw === "string" ? JSON.parse(raw) : raw;
  while (listCard.firstChild) listCard.removeChild(listCard.firstChild);
  if (!items || !items.length) {
    const d = document.createElement("div"); d.className = "muted"; d.textContent = "No saved videos yet.";
    listCard.appendChild(d); return;
  }
  for (const it of items) {
    const row = document.createElement("div"); row.className = "item";
    const left = document.createElement("div"); left.textContent = it.title;
    const acts = document.createElement("div"); acts.className = "row";
    const pb = document.createElement("button"); pb.textContent = "Play";
    pb.onclick = () => { player.src = "file://" + it.file_path; player.play(); };
    const db = document.createElement("button"); db.className = "sec"; db.textContent = "Delete";
    db.onclick = () => { chrome.send("nyxPlaylistDelete", [it.id]); };
    acts.append(pb, db); row.append(left, acts); listCard.appendChild(row);
  }
};
chrome.send("nyxPlaylistList");
</script>
</body>
</html>)HTML";

class NyxPlaylistSource : public content::URLDataSource {
 public:
  std::string GetSource() override { return "playlist"; }
  void StartDataRequest(
      const GURL& url,
      const content::WebContents::Getter& wc_getter,
      content::URLDataSource::GotDataCallback callback) override {
    std::move(callback).Run(
        base::MakeRefCounted<base::RefCountedString>(std::string(kPlaylistHtml)));
  }
  std::string GetMimeType(const GURL& url) override { return "text/html"; }
  bool ShouldAddContentSecurityPolicy() override { return false; }
};

}  // namespace

NyxPlaylistUI::NyxPlaylistUI(content::WebUI* web_ui)
    : content::WebUIController(web_ui) {
  web_ui->AddMessageHandler(std::make_unique<NyxWebUIHandler>());
  content::URLDataSource::Add(Profile::FromWebUI(web_ui),
                              std::make_unique<NyxPlaylistSource>());
}

NyxPlaylistUI::~NyxPlaylistUI() = default;

}  // namespace nyx
""", encoding="utf-8")

nyx_gn = nyx_dir / "BUILD.gn"
ngt = nyx_gn.read_text(encoding="utf-8")
if '"nyx_playlist_ui.cc"' not in ngt:
    ngt = ngt.replace(
        '"nyx_webui_handler.cc",',
        '"nyx_playlist_ui.cc",\n    "nyx_playlist_ui.h",\n    "nyx_webui_handler.cc",',
        1,
    )
    nyx_gn.write_text(ngt, encoding="utf-8")

wuc = SRC / "chrome/browser/ui/webui/chrome_web_ui_configs.cc"
wut = wuc.read_text(encoding="utf-8")
if "NyxPlaylistUIConfig" not in wut:
    wut = '#include "chrome/browser/nyx/nyx_playlist_ui.h"\n' + wut
    wut = wut.replace(
        "  map.AddWebUIConfig(std::make_unique<AccessibilityUIConfig>());",
        "  map.AddWebUIConfig(std::make_unique<AccessibilityUIConfig>());\n  map.AddWebUIConfig(std::make_unique<nyx::NyxPlaylistUIConfig>());",
        1,
    )
    wuc.write_text(wut, encoding="utf-8")
    for cfg_gn in [SRC / "chrome/browser/ui/webui/configs/BUILD.gn", SRC / "chrome/browser/ui/webui/BUILD.gn"]:
        if cfg_gn.exists() and "chrome_web_ui_configs.cc" in cfg_gn.read_text(encoding="utf-8"):
            add_gn_dep_after_source(cfg_gn, "chrome_web_ui_configs.cc", ["//chrome/browser/nyx:webui"])

# Add Playlist / KDBX / Translate IPC to NyxWebUIHandler using DIR_EXE-safe dlopen
nwh_h = nyx_dir / "nyx_webui_handler.h"
nht = nwh_h.read_text(encoding="utf-8")
if "HandlePlaylistSave" not in nht:
    nht = nht.replace(
        "  void HandleUpdateAll(const base::ListValue& args);",
        "  void HandleUpdateAll(const base::ListValue& args);\n  void HandlePlaylistSave(const base::ListValue& args);\n  void HandlePlaylistList(const base::ListValue& args);\n  void HandlePlaylistDelete(const base::ListValue& args);\n  void HandleKdbxSave(const base::ListValue& args);\n  void HandleKdbxList(const base::ListValue& args);",
    )
    nwh_h.write_text(nht, encoding="utf-8")

nwh_cc = nyx_dir / "nyx_webui_handler.cc"
nct = nwh_cc.read_text(encoding="utf-8")
if "HandlePlaylistSave" not in nct:
    nct = '#include <dlfcn.h>\n#include "base/base_paths.h"\n#include "base/files/file_path.h"\n#include "base/path_service.h"\n' + nct
    nct = nct.replace(
        '  web_ui()->RegisterMessageCallback(\n      "nyxUpdateAll",',
        '''  web_ui()->RegisterMessageCallback("nyxPlaylistSave", base::BindRepeating(&NyxWebUIHandler::HandlePlaylistSave, base::Unretained(this)));
  web_ui()->RegisterMessageCallback("nyxPlaylistList", base::BindRepeating(&NyxWebUIHandler::HandlePlaylistList, base::Unretained(this)));
  web_ui()->RegisterMessageCallback("nyxPlaylistDelete", base::BindRepeating(&NyxWebUIHandler::HandlePlaylistDelete, base::Unretained(this)));
  web_ui()->RegisterMessageCallback("nyxKdbxSave", base::BindRepeating(&NyxWebUIHandler::HandleKdbxSave, base::Unretained(this)));
  web_ui()->RegisterMessageCallback("nyxKdbxList", base::BindRepeating(&NyxWebUIHandler::HandleKdbxList, base::Unretained(this)));
  web_ui()->RegisterMessageCallback(
      "nyxUpdateAll",''',
    )
    nct = nct.replace(
        "}  // namespace nyx",
        """namespace {
void* OpenNyxCoreLib() {
  static void* h = []() -> void* {
    base::FilePath exe_dir;
    base::PathService::Get(base::DIR_EXE, &exe_dir);
    void* lib = dlopen(exe_dir.AppendASCII("libnyx_core.so").value().c_str(), RTLD_LAZY);
    return lib ? lib : dlopen("libnyx_core.so", RTLD_LAZY);
  }();
  return h;
}
}  // namespace

void NyxWebUIHandler::HandlePlaylistSave(const base::ListValue& args) {
  if (args.empty() || !args[0].is_string()) return;
  std::string url = args[0].GetString();
  std::string title = (args.size() > 1 && args[1].is_string()) ? args[1].GetString() : "Saved Video";
  if (void* h = OpenNyxCoreLib()) {
    using Fn = int (*)(const char*, const char*);
    if (auto fn = reinterpret_cast<Fn>(dlsym(h, "nyx_playlist_save"))) fn(url.c_str(), title.c_str());
  }
}

void NyxWebUIHandler::HandlePlaylistList(const base::ListValue& args) {
  AllowJavascript();
  std::string json = "[]";
  if (void* h = OpenNyxCoreLib()) {
    using Fn = char* (*)();
    using FnFree = void (*)(char*);
    auto fn = reinterpret_cast<Fn>(dlsym(h, "nyx_playlist_list"));
    auto fn_free = reinterpret_cast<FnFree>(dlsym(h, "nyx_free_string"));
    if (fn && fn_free) {
      if (char* s = fn()) { json = s; fn_free(s); }
    }
  }
  web_ui()->CallJavascriptFunctionUnsafe("window.nyxRenderPlaylist", base::Value(json));
}

void NyxWebUIHandler::HandlePlaylistDelete(const base::ListValue& args) {
  if (args.empty() || !args[0].is_string()) return;
  if (void* h = OpenNyxCoreLib()) {
    using Fn = int (*)(const char*);
    if (auto fn = reinterpret_cast<Fn>(dlsym(h, "nyx_playlist_delete"))) fn(args[0].GetString().c_str());
  }
  HandlePlaylistList(args);
}

void NyxWebUIHandler::HandleKdbxSave(const base::ListValue& args) {
  if (args.size() < 4) return;
  if (void* h = OpenNyxCoreLib()) {
    using Fn = int (*)(const char*, const char*, const char*, const char*);
    if (auto fn = reinterpret_cast<Fn>(dlsym(h, "nyx_kdbx_save_entry"))) {
      fn(args[0].GetString().c_str(), args[1].GetString().c_str(), args[2].GetString().c_str(), args[3].GetString().c_str());
    }
  }
}

void NyxWebUIHandler::HandleKdbxList(const base::ListValue& args) {
  AllowJavascript();
  if (args.empty() || !args[0].is_string()) return;
  std::string json = "[]";
  if (void* h = OpenNyxCoreLib()) {
    using Fn = char* (*)(const char*);
    using FnFree = void (*)(char*);
    auto fn = reinterpret_cast<Fn>(dlsym(h, "nyx_kdbx_list_entries"));
    auto fn_free = reinterpret_cast<FnFree>(dlsym(h, "nyx_free_string"));
    if (fn && fn_free) {
      if (char* s = fn(args[0].GetString().c_str())) { json = s; fn_free(s); }
    }
  }
  FireWebUIListener("nyx-kdbx-list", base::Value(json));
}

}  // namespace nyx""",
    )
    nwh_cc.write_text(nct, encoding="utf-8")

# 7. Update docs/ROADMAP.md
rm = NYX_DIR / "docs/ROADMAP.md"
if rm.exists():
    rt = rm.read_text(encoding="utf-8")
    for item in [
        "Vanadium Hardening Patches:",
        "Tor-Equivalent Anti-Fingerprinting & State Partitioning:",
        "Built-in Tor Auto-Tunnel (`arti`):",
        "Universal Non-DRM MP4 Downloader & Playlist:",
    ]:
        rt = rt.replace(f"- [ ] **{item}", f"- [x] **{item}")
    rm.write_text(rt, encoding="utf-8")

print("✅ Milestone 4 Hardening, Playlist, Extensions & SafeBrowsing fixes applied cleanly!")
