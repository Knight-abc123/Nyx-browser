#!/usr/bin/env python3
"""Adds Tor Circuit/Exit-Country UI + Media Upload Metadata Stripper + Internal WebUI Monochrome Skinning + Cross-Device Animations."""
from pathlib import Path
import re
import sys

NYX_DIR = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else (NYX_DIR / "upstream/portablelinux/build/src")

# 1. Media Upload Metadata Stripping in FileSelectHelper
print("[M5 1/4] Wiring lossless media upload metadata stripper into FileSelectHelper...")
cbc = SRC / "chrome/browser/chrome_content_browser_client.cc"
cbct = cbc.read_text(encoding="utf-8")
if '"nyx.strip_upload_metadata"' not in cbct:
    cbct = cbct.replace(
        '  registry->RegisterBooleanPref("nyx.clear_on_exit", false);',
        '  registry->RegisterBooleanPref("nyx.clear_on_exit", false);\n  registry->RegisterBooleanPref("nyx.strip_upload_metadata", true);',
        1,
    )
    cbc.write_text(cbct, encoding="utf-8")

pu = SRC / "chrome/browser/extensions/api/settings_private/prefs_util.cc"
put = pu.read_text(encoding="utf-8")
if '"nyx.strip_upload_metadata"' not in put:
    put = put.replace(
        '  (*s_allowlist)["nyx.clear_on_exit"]',
        '  (*s_allowlist)["nyx.strip_upload_metadata"] = settings_api::PrefType::kBoolean;\n  (*s_allowlist)["nyx.clear_on_exit"]',
        1,
    )
    pu.write_text(put, encoding="utf-8")

fsh = SRC / "chrome/browser/file_select_helper.cc"
if fsh.exists():
    ft = fsh.read_text(encoding="utf-8")
    if "nyx_strip_file_metadata" not in ft:
        ft = ft.replace(
            '#include "chrome/browser/file_select_helper.h"',
            '#include "chrome/browser/file_select_helper.h"\n#include <dlfcn.h>\n#include "base/base_paths.h"\n#include "base/path_service.h"\n#include "chrome/browser/nyx/nyx_bridge.h"',
            1,
        )
        old_loop = """  std::vector<FileChooserFileInfoPtr> chooser_files;
  for (const auto& file : files) {
    chooser_files.push_back(
        FileChooserFileInfo::NewNativeFile(blink::mojom::NativeFileInfo::New(
            file.local_path, base::FilePath(file.display_name).AsUTF16Unsafe(),
            std::vector<std::u16string>())));
  }"""
        new_loop = """  std::vector<FileChooserFileInfoPtr> chooser_files;
  for (const auto& file : files) {
    base::FilePath upload_path = file.local_path;
    if (nyx::GetFlag("strip_upload_metadata")) {
      static void* lib_h = []() -> void* {
        base::FilePath exe_dir;
        base::PathService::Get(base::DIR_EXE, &exe_dir);
        void* h = dlopen(exe_dir.AppendASCII("libnyx_core.so").value().c_str(), RTLD_LAZY);
        return h ? h : dlopen("libnyx_core.so", RTLD_LAZY);
      }();
      if (lib_h) {
        using FnStrip = char* (*)(const char*);
        using FnFree = void (*)(char*);
        auto fn_strip = reinterpret_cast<FnStrip>(dlsym(lib_h, "nyx_strip_file_metadata"));
        auto fn_free = reinterpret_cast<FnFree>(dlsym(lib_h, "nyx_free_string"));
        if (fn_strip && fn_free) {
          if (char* sanitized = fn_strip(file.local_path.value().c_str())) {
            upload_path = base::FilePath(sanitized);
            fn_free(sanitized);
          }
        }
      }
    }
    chooser_files.push_back(
        FileChooserFileInfo::NewNativeFile(blink::mojom::NativeFileInfo::New(
            upload_path, base::FilePath(file.display_name).AsUTF16Unsafe(),
            std::vector<std::u16string>())));
  }"""
        assert old_loop in ft, "Could not find FileSelectHelper upload loop"
        ft = ft.replace(old_loop, new_loop, 1)
        fsh.write_text(ft, encoding="utf-8")

priv_html = SRC / "chrome/browser/resources/settings/privacy_page/privacy_page.html.ts"
if priv_html.exists():
    pht = priv_html.read_text(encoding="utf-8")
    if "nyx.strip_upload_metadata" not in pht:
        pht = pht.replace(
            'pref-key="nyx.fingerprint_protection"',
            'pref-key="nyx.strip_upload_metadata"\n      label="Strip Metadata from Uploaded Media (EXIF / GPS / Container Tags)"\n      sub-label="Losslessly removes camera, GPS &amp; device tags from images, audio &amp; video before upload">\n  </settings-toggle-button>\n  <settings-toggle-button class="hr"\n      pref-key="nyx.fingerprint_protection"',
            1,
        )
        priv_html.write_text(pht, encoding="utf-8")

# 2. Tor Circuit Viewer, Refresh & Exit Country Picker
print("[M5 2/4] Wiring Tor Circuit Viewer, Refresh & Exit Country selector...")
nwh_h = SRC / "chrome/browser/nyx/nyx_webui_handler.h"
nht = nwh_h.read_text(encoding="utf-8")
if "HandleTorControl" not in nht:
    nht = nht.replace(
        "  void HandleKdbxList(const base::ListValue& args);",
        "  void HandleKdbxList(const base::ListValue& args);\n  void HandleTorControl(const base::ListValue& args);",
    )
    nwh_h.write_text(nht, encoding="utf-8")

nwh_cc = SRC / "chrome/browser/nyx/nyx_webui_handler.cc"
nct = nwh_cc.read_text(encoding="utf-8")
if "HandleTorControl" not in nct:
    nct = nct.replace(
        '  web_ui()->RegisterMessageCallback("nyxKdbxList", base::BindRepeating(&NyxWebUIHandler::HandleKdbxList, base::Unretained(this)));',
        '  web_ui()->RegisterMessageCallback("nyxKdbxList", base::BindRepeating(&NyxWebUIHandler::HandleKdbxList, base::Unretained(this)));\n  web_ui()->RegisterMessageCallback("nyxTorControl", base::BindRepeating(&NyxWebUIHandler::HandleTorControl, base::Unretained(this)));',
    )
    nct = nct.replace(
        "}  // namespace nyx",
        """void NyxWebUIHandler::HandleTorControl(const base::ListValue& args) {
  AllowJavascript();
  std::string action = (!args.empty() && args[0].is_string()) ? args[0].GetString() : "status";
  std::string arg = (args.size() > 1 && args[1].is_string()) ? args[1].GetString() : "";
  std::string json = "{}";
  if (void* h = OpenNyxCoreLib()) {
    using FnTorCtrl = char* (*)(const char*, const char*);
    using FnFree = void (*)(char*);
    auto fn = reinterpret_cast<FnTorCtrl>(dlsym(h, "nyx_tor_control"));
    auto fn_free = reinterpret_cast<FnFree>(dlsym(h, "nyx_free_string"));
    if (fn && fn_free) {
      if (char* s = fn(action.c_str(), arg.c_str())) {
        json = s;
        fn_free(s);
      }
    }
  }
  FireWebUIListener("nyx-tor-circuit", base::Value(json));
}

}  // namespace nyx""",
    )
    nwh_cc.write_text(nct, encoding="utf-8")

incog_dir = SRC / "chrome/browser/resources/new_tab_page_incognito_guest"
incog_html = incog_dir / "incognito_tab.html"
if incog_html.exists():
    iht = incog_html.read_text(encoding="utf-8")
    if 'id="nyxCircuitList"' not in iht:
        circuit_ui = """
    <div class="box" style="margin-top:0.25rem;">
      <div style="display:flex;align-items:center;justify-content:space-between;gap:0.75rem;flex-wrap:wrap;margin-bottom:0.65rem;">
        <div>
          <h3 style="margin:0;">Active Tor Circuit</h3>
          <div id="nyxTorStatusLine" style="font-size:0.78rem;color:var(--text-muted);">Tor disabled or checking...</div>
        </div>
        <div style="display:flex;align-items:center;gap:0.45rem;flex-wrap:wrap;">
          <select id="nyxExitCountry" aria-label="Exit Node Country" style="background:#150d24;color:#faf5ff;border:1px solid #331f57;border-radius:9999px;padding:0.35rem 0.75rem;font-size:0.78rem;font-weight:700;cursor:pointer;">
            <option value="auto">Exit: Auto (Any)</option>
            <option value="CH">Switzerland (CH)</option>
            <option value="DE">Germany (DE)</option>
            <option value="NL">Netherlands (NL)</option>
            <option value="SE">Sweden (SE)</option>
            <option value="IS">Iceland (IS)</option>
            <option value="RO">Romania (RO)</option>
            <option value="FI">Finland (FI)</option>
            <option value="FR">France (FR)</option>
            <option value="GB">United Kingdom (GB)</option>
            <option value="US">United States (US)</option>
            <option value="CA">Canada (CA)</option>
            <option value="JP">Japan (JP)</option>
          </select>
          <button id="nyxProbeIpBtn" type="button" style="background:var(--purple-soft);color:#e9d5ff;border:1px solid var(--purple);border-radius:9999px;padding:0.35rem 0.85rem;font-size:0.78rem;font-weight:700;cursor:pointer;">Check Exit IP</button>
          <button id="nyxRefreshCircuitBtn" type="button" style="background:#a855f7;color:#0b0614;border:none;border-radius:9999px;padding:0.35rem 0.9rem;font-size:0.78rem;font-weight:800;cursor:pointer;">Refresh Circuit</button>
        </div>
      </div>
      <div id="nyxCircuitList" style="display:flex;flex-wrap:wrap;gap:0.45rem;align-items:center;font-size:0.78rem;color:var(--text-muted);"></div>
    </div>
"""
        iht = iht.replace('<div class="vpn-box">', circuit_ui + '\n    <div class="vpn-box">', 1)
        incog_html.write_text(iht, encoding="utf-8")

(incog_dir / "incognito_tab.js").write_text("""// Copyright 2026 Nyx Browser Contributors. GPL-2.0-only.
import {addWebUiListener} from 'chrome://resources/js/cr.js';

const torBox = document.getElementById('nyxTorToggle');
const onionBox = document.getElementById('nyxOnionToggle');
const exitSel = document.getElementById('nyxExitCountry');
const refreshBtn = document.getElementById('nyxRefreshCircuitBtn');
const probeBtn = document.getElementById('nyxProbeIpBtn');
const statusLine = document.getElementById('nyxTorStatusLine');
const circuitList = document.getElementById('nyxCircuitList');

function renderCircuit(raw) {
  let data;
  try {
    data = typeof raw === 'string' ? JSON.parse(raw) : raw;
  } catch {
    return;
  }
  if (!data || !statusLine || !circuitList) {
    return;
  }
  const stateLabel = data.ready
    ? `Connected (Epoch #${data.circuit_epoch || 1})`
    : (data.progress > 0 ? `Bootstrapping ${data.progress}%` : 'Tor Offline');
  statusLine.textContent = `${stateLabel} • Exit IP: ${data.exit_ip || 'Not probed'}`;
  if (exitSel && data.exit_country) {
    exitSel.value = data.exit_country;
  }
  while (circuitList.firstChild) {
    circuitList.removeChild(circuitList.firstChild);
  }
  const hops = Array.isArray(data.hops) ? data.hops : [];
  hops.forEach((h, i) => {
    const pill = document.createElement('span');
    pill.textContent = h;
    pill.style.cssText = 'padding:0.25rem 0.65rem;border-radius:9999px;background:rgba(168,85,247,0.14);border:1px solid #331f57;color:#faf5ff;';
    circuitList.appendChild(pill);
    if (i < hops.length - 1) {
      const arr = document.createElement('span');
      arr.textContent = '→';
      circuitList.appendChild(arr);
    }
  });
}

addWebUiListener('nyx-state', (st) => {
  if (!st) {
    return;
  }
  if (torBox) {
    torBox.checked = !!st.tor_incognito_enabled;
  }
  if (onionBox) {
    onionBox.checked = !!st.onion_enabled;
  }
  if (st.tor_incognito_enabled) {
    chrome.send('nyxTorControl', ['status']);
  }
});

addWebUiListener('nyx-tor-circuit', renderCircuit);
chrome.send('nyxRequestState');
chrome.send('nyxTorControl', ['status']);

torBox?.addEventListener('change', () => {
  chrome.send('nyxSetPref', ['nyx.tor_incognito_enabled', torBox.checked]);
  setTimeout(() => chrome.send('nyxTorControl', ['status']), 800);
});
onionBox?.addEventListener('change', () => {
  chrome.send('nyxSetPref', ['nyx.onion_enabled', onionBox.checked]);
});
exitSel?.addEventListener('change', () => {
  chrome.send('nyxTorControl', ['exit', exitSel.value]);
});
refreshBtn?.addEventListener('click', () => {
  if (statusLine) {
    statusLine.textContent = 'Rotating Tor circuit...';
  }
  chrome.send('nyxTorControl', ['refresh']);
});
probeBtn?.addEventListener('click', () => {
  if (statusLine) {
    statusLine.textContent = 'Probing Tor exit IP...';
  }
  chrome.send('nyxTorControl', ['probe']);
});
""", encoding="utf-8")

# 3. Refine Internal WebUI Menus (downloads, history, extensions, tab_search, flags)
print("[M5 3/4] Refining downloads, history, extensions, tab_search & flags...")
for rel_sv in [
    "chrome/browser/resources/history/shared_vars.css",
    "chrome/browser/resources/extensions/shared_vars.css",
]:
    fp = SRC / rel_sv
    if fp.exists():
        st = fp.read_text(encoding="utf-8")
        st = re.sub(r"var\(--google-blue-[0-9]+\)", "#09090b", st)
        fp.write_text(st, encoding="utf-8")

hist_app = SRC / "chrome/browser/resources/history/app.html.ts"
if hist_app.exists():
    ht = hist_app.read_text(encoding="utf-8")
    ht = ht.replace("<history-sync-promo", "<history-sync-promo hidden")
    ht = ht.replace("<history-cross-device-signin-promo", "<history-cross-device-signin-promo hidden")
    hist_app.write_text(ht, encoding="utf-8")

ext_mgr = SRC / "chrome/browser/resources/extensions/manager.html.ts"
if ext_mgr.exists():
    et = ext_mgr.read_text(encoding="utf-8")
    et = et.replace("<extensions-mv2-deprecation-panel", "<extensions-mv2-deprecation-panel hidden")
    ext_mgr.write_text(et, encoding="utf-8")

for f_css in SRC.glob("components/**/flags*/*.css"):
    ft = f_css.read_text(encoding="utf-8")
    if "/* NYX_FLAGS_SKIN */" not in ft:
        ft = re.sub(r"rgb\(26,\s*115,\s*232\)|#1a73e8", "#09090b", ft, flags=re.I)
        ft = re.sub(r"rgb\(138,\s*180,\s*248\)|#8ab4f8", "#fafafa", ft, flags=re.I)
        ft = re.sub(r"#202124", "#000", ft, flags=re.I)
        ft = re.sub(r"#292a2d", "#121215", ft, flags=re.I)
        ft += "\n/* NYX_FLAGS_SKIN */\n"
        f_css.write_text(ft, encoding="utf-8")

for rel_css, rad_from, rad_to in [
    ("chrome/browser/resources/downloads/item.css", "border-radius: 8px;", "border-radius: 18px;"),
    ("chrome/browser/resources/history/history_item.css", "border-radius: 8px;", "border-radius: 16px;"),
    ("chrome/browser/resources/extensions/item.css", "border-radius: 8px;", "border-radius: 18px;"),
    ("chrome/browser/resources/tab_search/tab_search_item.css", "border-radius: 8px;", "border-radius: 12px;"),
]:
    fp = SRC / rel_css
    if fp.exists():
        fp.write_text(fp.read_text(encoding="utf-8").replace(rad_from, rad_to), encoding="utf-8")

print("[M5 4/4] Done!")
