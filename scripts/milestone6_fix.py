#!/usr/bin/env python3
"""Fixes Tor LocationBar bubble, NyxPrefSync backend wiring, TrustedTypes-safe Onboarding, incognito_tab.js & unified WebUI CSS."""
from pathlib import Path
import re
import sys

NYX = Path(__file__).resolve().parent.parent
SRC = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else (NYX / "upstream/portablelinux/build/src")

def write(rel: str, content: str):
    p = SRC / rel
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(content, encoding="utf-8")

# ------------------------------------------------------------------------------
# A. Ensure nyx_bridge.{h,cc} exposes EnsureTorProxyStarted & TorControl cleanly
# ------------------------------------------------------------------------------
print("[M6 1/7] Updating nyx_bridge.{h,cc} & nyx_pref_sync.{h,cc}...")
write("chrome/browser/nyx/nyx_bridge.h", """// Copyright 2026 Nyx Browser Contributors. GPL-2.0-only.
#ifndef CHROME_BROWSER_NYX_NYX_BRIDGE_H_
#define CHROME_BROWSER_NYX_NYX_BRIDGE_H_

#include <string>

#include "base/functional/callback.h"

class PrefService;

namespace nyx {

struct NyxCoreFns {
  using FnInit = void (*)();
  using FnSetFlag = void (*)(const char*, int);
  using FnGetFlag = int (*)(const char*);
  using FnStartTor = int (*)(const char*);
  using FnStopTor = void (*)();
  using FnReloadAdblock = void (*)();
  using FnAdblockCheck = int (*)(const char*, const char*, int, const char*);
  using FnStripParams = char* (*)(const char*);
  using FnFreeStr = void (*)(char*);
  using FnTorControl = char* (*)(const char*, const char*);
  using FnStripFile = char* (*)(const char*);

  FnInit init = nullptr;
  FnSetFlag set_flag = nullptr;
  FnGetFlag get_flag = nullptr;
  FnStartTor start_tor = nullptr;
  FnStopTor stop_tor = nullptr;
  FnReloadAdblock reload_adblock = nullptr;
  FnAdblockCheck adblock_check = nullptr;
  FnStripParams strip_params = nullptr;
  FnFreeStr free_str = nullptr;
  FnTorControl tor_control = nullptr;
  FnStripFile strip_file = nullptr;
  bool loaded = false;
};

NyxCoreFns& GetNyxCore();

bool GetFlag(const std::string& name);
void SetFlag(const std::string& name, bool value);

void SyncRuntimeFlagsFromPrefs(PrefService* prefs);
void RegisterTorProxyCallback(base::RepeatingCallback<void(bool)> cb);
void NotifyTorProxyState(bool enabled);
void EnsureTorProxyStarted();
std::string TorControl(const std::string& action, const std::string& arg);

}  // namespace nyx

#endif  // CHROME_BROWSER_NYX_NYX_BRIDGE_H_
""")

write("chrome/browser/nyx/nyx_bridge.cc", """// Copyright 2026 Nyx Browser Contributors. GPL-2.0-only.
#include "chrome/browser/nyx/nyx_bridge.h"

#include <dlfcn.h>

#include <atomic>
#include <mutex>
#include <vector>

#include "base/base_paths.h"
#include "base/files/file_path.h"
#include "base/no_destructor.h"
#include "base/path_service.h"
#include "components/prefs/pref_service.h"

namespace nyx {
namespace {

std::atomic<bool> g_adblock{true};
std::atomic<bool> g_search_ai{true};
std::atomic<bool> g_tor_incog{false};
std::atomic<bool> g_onion{false};
std::atomic<bool> g_jit_blocked{true};
std::atomic<bool> g_low_end{false};
std::atomic<bool> g_fp{true};
std::atomic<bool> g_strip_meta{true};
std::atomic<bool> g_yt_shorts{true};
std::atomic<bool> g_yt_autoplay{true};

std::atomic<bool>* FlagSlot(const std::string& name) {
  std::string s = name.starts_with("nyx.") ? name.substr(4) : name;
  if (s == "adblock_enabled") return &g_adblock;
  if (s == "search_ai_blocker") return &g_search_ai;
  if (s == "tor_incognito_enabled") return &g_tor_incog;
  if (s == "onion_enabled") return &g_onion;
  if (s == "jit_blocked") return &g_jit_blocked;
  if (s == "low_end_mode") return &g_low_end;
  if (s == "fingerprint_protection") return &g_fp;
  if (s == "strip_upload_metadata") return &g_strip_meta;
  if (s == "yt_hide_shorts") return &g_yt_shorts;
  if (s == "yt_disable_autoplay") return &g_yt_autoplay;
  return nullptr;
}

std::mutex& TorCbMutex() {
  static base::NoDestructor<std::mutex> m;
  return *m;
}

std::vector<base::RepeatingCallback<void(bool)>>& TorCbs() {
  static base::NoDestructor<std::vector<base::RepeatingCallback<void(bool)>>> v;
  return *v;
}

}  // namespace

NyxCoreFns& GetNyxCore() {
  static NyxCoreFns fns;
  static bool tried = false;
  if (tried) {
    return fns;
  }
  tried = true;

  base::FilePath exe_dir;
  base::PathService::Get(base::DIR_EXE, &exe_dir);
  void* h = dlopen(exe_dir.AppendASCII("libnyx_core.so").value().c_str(), RTLD_LAZY);
  if (!h) h = dlopen("libnyx_core.so", RTLD_LAZY);
  if (!h) return fns;

  fns.init = reinterpret_cast<NyxCoreFns::FnInit>(dlsym(h, "nyx_core_init"));
  fns.set_flag = reinterpret_cast<NyxCoreFns::FnSetFlag>(dlsym(h, "nyx_set_flag"));
  fns.get_flag = reinterpret_cast<NyxCoreFns::FnGetFlag>(dlsym(h, "nyx_get_flag"));
  fns.start_tor = reinterpret_cast<NyxCoreFns::FnStartTor>(dlsym(h, "nyx_start_tor"));
  fns.stop_tor = reinterpret_cast<NyxCoreFns::FnStopTor>(dlsym(h, "nyx_stop_tor"));
  fns.reload_adblock = reinterpret_cast<NyxCoreFns::FnReloadAdblock>(dlsym(h, "nyx_core_reload_adblock"));
  fns.adblock_check = reinterpret_cast<NyxCoreFns::FnAdblockCheck>(dlsym(h, "nyx_adblock_check_url"));
  fns.strip_params = reinterpret_cast<NyxCoreFns::FnStripParams>(dlsym(h, "nyx_strip_tracking_params"));
  fns.free_str = reinterpret_cast<NyxCoreFns::FnFreeStr>(dlsym(h, "nyx_free_string"));
  fns.tor_control = reinterpret_cast<NyxCoreFns::FnTorControl>(dlsym(h, "nyx_tor_control"));
  fns.strip_file = reinterpret_cast<NyxCoreFns::FnStripFile>(dlsym(h, "nyx_strip_file_metadata"));
  fns.loaded = fns.init && fns.set_flag && fns.get_flag && fns.adblock_check && fns.strip_params && fns.free_str;
  if (fns.loaded) fns.init();
  return fns;
}

bool GetFlag(const std::string& name) {
  if (auto* slot = FlagSlot(name)) {
    return slot->load(std::memory_order_relaxed);
  }
  return false;
}

void SetFlag(const std::string& name, bool value) {
  if (auto* slot = FlagSlot(name)) {
    slot->store(value, std::memory_order_relaxed);
  }
  NyxCoreFns& core = GetNyxCore();
  if (core.loaded && core.set_flag) {
    std::string short_name = name.starts_with("nyx.") ? name.substr(4) : name;
    core.set_flag(short_name.c_str(), value ? 1 : 0);
  }
}

void EnsureTorProxyStarted() {
  NyxCoreFns& core = GetNyxCore();
  if (core.loaded && core.start_tor) {
    base::FilePath exe_dir;
    base::PathService::Get(base::DIR_EXE, &exe_dir);
    core.start_tor(exe_dir.value().c_str());
  }
}

std::string TorControl(const std::string& action, const std::string& arg) {
  NyxCoreFns& core = GetNyxCore();
  if (!core.loaded || !core.tor_control || !core.free_str) {
    return "{}";
  }
  std::string out = "{}";
  if (char* raw = core.tor_control(action.c_str(), arg.c_str())) {
    out = raw;
    core.free_str(raw);
  }
  return out;
}

void SyncRuntimeFlagsFromPrefs(PrefService* prefs) {
  if (!prefs) return;
  for (const char* k : {
           "nyx.adblock_enabled", "nyx.search_ai_blocker", "nyx.onion_enabled",
           "nyx.jit_blocked", "nyx.low_end_mode", "nyx.fingerprint_protection",
           "nyx.strip_upload_metadata", "nyx.yt_hide_shorts", "nyx.yt_disable_autoplay",
       }) {
    if (prefs->FindPreference(k)) {
      SetFlag(k, prefs->GetBoolean(k));
    }
  }
  bool tor_on = prefs->FindPreference("nyx.tor_incognito_enabled") &&
                prefs->GetBoolean("nyx.tor_incognito_enabled");
  SetFlag("tor_incognito_enabled", tor_on);
  if (tor_on) {
    EnsureTorProxyStarted();
  } else {
    NyxCoreFns& core = GetNyxCore();
    if (core.loaded && core.stop_tor) core.stop_tor();
  }
  NotifyTorProxyState(tor_on);
}

void RegisterTorProxyCallback(base::RepeatingCallback<void(bool)> cb) {
  std::lock_guard<std::mutex> lock(TorCbMutex());
  TorCbs().push_back(std::move(cb));
}

void NotifyTorProxyState(bool enabled) {
  std::vector<base::RepeatingCallback<void(bool)>> copy;
  {
    std::lock_guard<std::mutex> lock(TorCbMutex());
    copy = TorCbs();
  }
  for (const auto& cb : copy) {
    if (cb) cb.Run(enabled);
  }
}

}  // namespace nyx
""")

# ------------------------------------------------------------------------------
# B. NyxPrefSync: Real Backend Observer Attached at Profile Init
# ------------------------------------------------------------------------------
anim_h = (SRC / "ui/gfx/animation/animation.h").read_text(errors="ignore")
anim_on = "gfx::Animation::SetPrefersReducedMotionForTesting(true);" if "SetPrefersReducedMotionForTesting" in anim_h else ""
anim_off = "gfx::Animation::UpdatePrefersReducedMotion();" if "UpdatePrefersReducedMotion" in anim_h else ""

write("chrome/browser/nyx/nyx_pref_sync.h", """// Copyright 2026 Nyx Browser Contributors. GPL-2.0-only.
#ifndef CHROME_BROWSER_NYX_NYX_PREF_SYNC_H_
#define CHROME_BROWSER_NYX_NYX_PREF_SYNC_H_

class Profile;

namespace nyx {
void AttachPrefSync(Profile* profile);
void SyncExtensionState(Profile* profile, const char* folder_name, bool enabled);
}  // namespace nyx

#endif  // CHROME_BROWSER_NYX_NYX_PREF_SYNC_H_
""")

write("chrome/browser/nyx/nyx_pref_sync.cc", f"""// Copyright 2026 Nyx Browser Contributors. GPL-2.0-only.
#include "chrome/browser/nyx/nyx_pref_sync.h"

#include <map>
#include <memory>
#include <string>

#include "base/environment.h"
#include "base/files/file_path.h"
#include "base/files/file_util.h"
#include "base/functional/bind.h"
#include "base/no_destructor.h"
#include "base/task/thread_pool.h"
#include "chrome/browser/content_settings/host_content_settings_map_factory.h"
#include "chrome/browser/nyx/nyx_bridge.h"
#include "chrome/browser/profiles/profile.h"
#include "components/content_settings/core/browser/host_content_settings_map.h"
#include "components/content_settings/core/common/content_settings.h"
#include "components/content_settings/core/common/content_settings_types.h"
#include "components/password_manager/core/common/password_manager_pref_names.h"
#include "components/prefs/pref_change_registrar.h"
#include "components/prefs/pref_service.h"
#include "extensions/browser/disable_reason.h"
#include "extensions/browser/extension_registrar.h"
#include "extensions/browser/extension_registry.h"
#include "extensions/browser/unpacked_installer.h"
#include "extensions/common/extension.h"
#include "ui/gfx/animation/animation.h"

namespace nyx {{
namespace {{

base::FilePath GetExtensionsDir() {{
  auto env = base::Environment::Create();
  std::string home = env->GetVar("HOME").value_or("/tmp");
  return base::FilePath(home).Append(".config").Append("nyx-browser").Append("extensions");
}}

void ApplyPrefValue(Profile* profile, const std::string& pref_name) {{
  if (!profile) return;
  PrefService* prefs = profile->GetPrefs();
  if (!prefs || !prefs->FindPreference(pref_name)) return;

  if (pref_name == "nyx.jit_blocked") {{
    bool val = prefs->GetBoolean(pref_name);
    if (auto* hcsm = HostContentSettingsMapFactory::GetForProfile(profile)) {{
      hcsm->SetDefaultContentSetting(
          ContentSettingsType::JAVASCRIPT_JIT,
          val ? CONTENT_SETTING_BLOCK : CONTENT_SETTING_ALLOW);
    }}
  }} else if (pref_name == "nyx.clear_on_exit") {{
    bool val = prefs->GetBoolean(pref_name);
    if (auto* hcsm = HostContentSettingsMapFactory::GetForProfile(profile)) {{
      hcsm->SetDefaultContentSetting(
          ContentSettingsType::COOKIES,
          val ? CONTENT_SETTING_SESSION_ONLY : CONTENT_SETTING_ALLOW);
    }}
  }} else if (pref_name == "nyx.low_end_mode") {{
    bool val = prefs->GetBoolean(pref_name);
    if (val) {{
      {anim_on}
    }} else {{
      {anim_off}
    }}
  }} else if (pref_name == "nyx.external_password_manager") {{
    bool val = prefs->GetBoolean(pref_name);
    prefs->SetBoolean(password_manager::prefs::kCredentialsEnableService, !val);
    prefs->SetBoolean(password_manager::prefs::kCredentialsEnableAutosignin, !val);
  }} else if (pref_name == "nyx.ublock_enabled") {{
    SyncExtensionState(profile, "ublock_origin", prefs->GetBoolean(pref_name));
  }} else if (pref_name == "nyx.sponsorblock_enabled") {{
    SyncExtensionState(profile, "sponsorblock", prefs->GetBoolean(pref_name));
  }}
  SyncRuntimeFlagsFromPrefs(prefs);
}}

std::map<Profile*, std::unique_ptr<PrefChangeRegistrar>>& Registrars() {{
  static base::NoDestructor<std::map<Profile*, std::unique_ptr<PrefChangeRegistrar>>> map;
  return *map;
}}

}}  // namespace

void SyncExtensionState(Profile* profile, const char* folder_name, bool enabled) {{
  if (!profile) return;
  base::FilePath ext_dir = GetExtensionsDir().Append(folder_name);
  auto* registry = extensions::ExtensionRegistry::Get(profile);
  auto* registrar = extensions::ExtensionRegistrar::Get(profile);
  if (!registry || !registrar) return;

  std::string matched_id;
  for (const auto& ext : registry->enabled_extensions()) {{
    if (ext->path() == ext_dir) {{ matched_id = ext->id(); break; }}
  }}
  if (matched_id.empty()) {{
    for (const auto& ext : registry->disabled_extensions()) {{
      if (ext->path() == ext_dir) {{ matched_id = ext->id(); break; }}
    }}
  }}

  if (!matched_id.empty()) {{
    if (enabled) {{
      registrar->EnableExtension(matched_id);
    }} else {{
      registrar->DisableExtension(matched_id, {{extensions::disable_reason::DISABLE_USER_ACTION}});
    }}
    return;
  }}

  if (enabled) {{
    base::ThreadPool::PostTaskAndReplyWithResult(
        FROM_HERE, {{base::MayBlock(), base::TaskPriority::BEST_EFFORT}},
        base::BindOnce([](const base::FilePath& dir) {{ return base::DirectoryExists(dir); }}, ext_dir),
        base::BindOnce([](base::WeakPtr<Profile> weak_p, const base::FilePath& dir, bool exists) {{
          if (!exists || !weak_p) return;
          extensions::UnpackedInstaller::Create(weak_p.get())->Load(dir);
        }}, profile->GetWeakPtr(), ext_dir));
  }}
}}

void AttachPrefSync(Profile* profile) {{
  if (!profile || profile->IsOffTheRecord()) return;
  if (Registrars().count(profile)) return;

  auto reg = std::make_unique<PrefChangeRegistrar>();
  reg->Init(profile->GetPrefs());
  const char* const kPrefs[] = {{
      "nyx.adblock_enabled", "nyx.search_ai_blocker", "nyx.tor_incognito_enabled",
      "nyx.onion_enabled", "nyx.jit_blocked", "nyx.strip_upload_metadata",
      "nyx.low_end_mode", "nyx.fingerprint_protection", "nyx.external_password_manager",
      "nyx.ublock_enabled", "nyx.sponsorblock_enabled", "nyx.yt_hide_shorts",
      "nyx.yt_disable_autoplay", "nyx.clear_on_exit",
  }};
  for (const char* key : kPrefs) {{
    if (profile->GetPrefs()->FindPreference(key)) {{
      reg->Add(key, base::BindRepeating(&ApplyPrefValue, base::Unretained(profile)));
      ApplyPrefValue(profile, key);
    }}
  }}
  Registrars()[profile] = std::move(reg);
}}

}}  // namespace nyx
""")

# Add nyx_pref_sync to chrome/browser/nyx/BUILD.gn under :webui and hook into chrome_browser_main.cc
nyx_gn = SRC / "chrome/browser/nyx/BUILD.gn"
ngt = nyx_gn.read_text(encoding="utf-8")
if '"nyx_pref_sync.cc"' not in ngt:
    ngt = ngt.replace(
        '"nyx_webui_handler.cc",',
        '"nyx_pref_sync.cc",\n    "nyx_pref_sync.h",\n    "nyx_webui_handler.cc",',
    )
    ngt = ngt.replace(
        '"//components/prefs",',
        '"//components/password_manager/core/common",\n    "//components/prefs",\n    "//extensions/browser",\n    "//extensions/common",',
    )
    nyx_gn.write_text(ngt, encoding="utf-8")

cb_gn = SRC / "chrome/browser/BUILD.gn"
cbgt = cb_gn.read_text(encoding="utf-8")
if '"//chrome/browser/nyx:webui"' not in cbgt:
    cbgt = cbgt.replace('"//chrome/browser/nyx:throttle",', '"//chrome/browser/nyx:throttle",\n    "//chrome/browser/nyx:webui",')
    cb_gn.write_text(cbgt, encoding="utf-8")

cb_main = SRC / "chrome/browser/chrome_browser_main.cc"
cbm_t = cb_main.read_text(encoding="utf-8")
if "nyx/nyx_pref_sync.h" not in cbm_t:
    cbm_t = cbm_t.replace('#include "chrome/browser/profiles/profile.h"', '#include "chrome/browser/profiles/profile.h"\n#include "chrome/browser/nyx/nyx_pref_sync.h"', 1)
    cbm_t = re.sub(
        r'(void ChromeBrowserMainParts::PostProfileInit\([^)]*\)\s*\{)',
        r'\1\n  nyx::AttachPrefSync(profile);',
        cbm_t, count=1,
    )
    cb_main.write_text(cbm_t, encoding="utf-8")

# Register nyx.setup_done in chrome_content_browser_client.cc & prefs_util.cc
ccbc = SRC / "chrome/browser/chrome_content_browser_client.cc"
ct = ccbc.read_text(encoding="utf-8")
if '"nyx.setup_done"' not in ct:
    ct = ct.replace('  registry->RegisterBooleanPref("nyx.clear_on_exit", false);', '  registry->RegisterBooleanPref("nyx.clear_on_exit", false);\n  registry->RegisterBooleanPref("nyx.setup_done", false);', 1)
    ccbc.write_text(ct, encoding="utf-8")

pu = SRC / "chrome/browser/extensions/api/settings_private/prefs_util.cc"
pt = pu.read_text(encoding="utf-8")
if '"nyx.setup_done"' not in pt:
    pt = pt.replace('  (*s_allowlist)["nyx.clear_on_exit"]', '  (*s_allowlist)["nyx.setup_done"] = settings_api::PrefType::kBoolean;\n  (*s_allowlist)["nyx.clear_on_exit"]', 1)
    pu.write_text(pt, encoding="utf-8")

# ------------------------------------------------------------------------------
# C. Address-Bar Tor Circuit Chip & Bubble inside LocationBarView
# ------------------------------------------------------------------------------
print("[M6 2/7] Adding Tor Circuit Button & Bubble inside LocationBarView...")

lb_h = SRC / "chrome/browser/ui/views/location_bar/location_bar_view.h"
lbh_t = lb_h.read_text(encoding="utf-8")
browser_arg_type = "BrowserWindowInterface*" if "BrowserWindowInterface* browser" in lbh_t else "Browser*"
browser_hdr = '#include "chrome/browser/ui/browser_window/public/browser_window_interface.h"' if browser_arg_type == "BrowserWindowInterface*" else '#include "chrome/browser/ui/browser.h"'
tab_access = "browser_->GetTabStripModel()" if browser_arg_type == "BrowserWindowInterface*" else "browser_->tab_strip_model()"

write("chrome/browser/ui/views/location_bar/nyx_tor_circuit_bubble.h", f"""// Copyright 2026 Nyx Browser Contributors. GPL-2.0-only.
#ifndef CHROME_BROWSER_UI_VIEWS_LOCATION_BAR_NYX_TOR_CIRCUIT_BUBBLE_H_
#define CHROME_BROWSER_UI_VIEWS_LOCATION_BAR_NYX_TOR_CIRCUIT_BUBBLE_H_

#include <string>

#include "base/memory/raw_ptr.h"
#include "base/memory/weak_ptr.h"
#include "chrome/browser/ui/views/location_bar/location_bar_bubble_delegate_view.h"
#include "ui/base/metadata/metadata_header_macros.h"
#include "ui/views/controls/button/label_button.h"

class Browser;
class BrowserWindowInterface;
class Profile;

namespace views {{
class Checkbox;
class Combobox;
class Label;
class MdTextButton;
}}  // namespace views

class NyxTorChipButton : public views::LabelButton {{
  METADATA_HEADER(NyxTorChipButton, views::LabelButton)
 public:
  NyxTorChipButton(Profile* profile, {browser_arg_type} browser);
  NyxTorChipButton(const NyxTorChipButton&) = delete;
  NyxTorChipButton& operator=(const NyxTorChipButton&) = delete;
  ~NyxTorChipButton() override;

  void RefreshLabel();
  void OnButtonPressed();

 private:
  raw_ptr<Profile> profile_;
  raw_ptr<{browser_arg_type.rstrip('*')}> browser_;
}};

class NyxTorCircuitBubbleView : public LocationBarBubbleDelegateView {{
  METADATA_HEADER(NyxTorCircuitBubbleView, LocationBarBubbleDelegateView)
 public:
  NyxTorCircuitBubbleView(NyxTorChipButton* anchor,
                          content::WebContents* web_contents,
                          Profile* profile);
  NyxTorCircuitBubbleView(const NyxTorCircuitBubbleView&) = delete;
  NyxTorCircuitBubbleView& operator=(const NyxTorCircuitBubbleView&) = delete;
  ~NyxTorCircuitBubbleView() override;

 private:
  void RunTorAction(const std::string& cmd, const std::string& arg);
  void OnTorResult(const std::string& json_str);
  void OnTorToggleChanged();
  void OnOnionToggleChanged();
  void OnCountryChanged();

  raw_ptr<NyxTorChipButton> anchor_;
  raw_ptr<Profile> profile_;
  raw_ptr<views::Label> status_label_ = nullptr;
  raw_ptr<views::Label> hops_label_ = nullptr;
  raw_ptr<views::Checkbox> tor_checkbox_ = nullptr;
  raw_ptr<views::Checkbox> onion_checkbox_ = nullptr;
  raw_ptr<views::Combobox> country_box_ = nullptr;
  raw_ptr<views::MdTextButton> refresh_btn_ = nullptr;
  raw_ptr<views::MdTextButton> probe_btn_ = nullptr;
  bool updating_ui_ = false;
  base::WeakPtrFactory<NyxTorCircuitBubbleView> weak_factory_{{this}};
}};

#endif  // CHROME_BROWSER_UI_VIEWS_LOCATION_BAR_NYX_TOR_CIRCUIT_BUBBLE_H_
""")

write("chrome/browser/ui/views/location_bar/nyx_tor_circuit_bubble.cc", f"""// Copyright 2026 Nyx Browser Contributors. GPL-2.0-only.
#include "chrome/browser/ui/views/location_bar/nyx_tor_circuit_bubble.h"

#include <memory>
#include <string>
#include <vector>

#include "base/functional/bind.h"
#include "base/json/json_reader.h"
#include "base/strings/utf_string_conversions.h"
#include "base/task/thread_pool.h"
#include "chrome/browser/nyx/nyx_bridge.h"
#include "chrome/browser/profiles/profile.h"
{browser_hdr}
#include "chrome/browser/ui/tabs/tab_strip_model.h"
#include "components/prefs/pref_service.h"
#include "third_party/skia/include/core/SkColor.h"
#include "ui/base/metadata/metadata_impl_macros.h"
#include "ui/base/models/simple_combobox_model.h"
#include "ui/gfx/geometry/insets.h"
#include "ui/views/background.h"
#include "ui/views/border.h"
#include "ui/views/controls/button/checkbox.h"
#include "ui/views/controls/button/md_text_button.h"
#include "ui/views/controls/combobox/combobox.h"
#include "ui/views/controls/label.h"
#include "ui/views/layout/box_layout.h"

namespace {{
constexpr const char* kCountryCodes[] = {{
    "auto", "CH", "DE", "NL", "SE", "IS", "RO", "FI", "FR", "GB", "US", "CA", "JP"}};
constexpr const char16_t* kCountryNames[] = {{
    u"Auto (Random Exit)", u"Switzerland (CH)", u"Germany (DE)",
    u"Netherlands (NL)",   u"Sweden (SE)",      u"Iceland (IS)",
    u"Romania (RO)",       u"Finland (FI)",     u"France (FR)",
    u"United Kingdom (GB)",u"United States (US)",u"Canada (CA)",
    u"Japan (JP)"}};
constexpr SkColor kPurpleBg = SkColorSetRGB(0x15, 0x0d, 0x24);
constexpr SkColor kPurpleChipBg = SkColorSetARGB(0x40, 0x93, 0x33, 0xea);
constexpr SkColor kPurpleText = SkColorSetRGB(0xf3, 0xe8, 0xff);
constexpr SkColor kPurpleMuted = SkColorSetRGB(0xc4, 0xb5, 0xfd);
}}  // namespace

NyxTorChipButton::NyxTorChipButton(Profile* profile, {browser_arg_type} browser)
    : views::LabelButton(
          base::BindRepeating(&NyxTorChipButton::OnButtonPressed,
                              base::Unretained(this)),
          u"Tor"),
      profile_(profile),
      browser_(browser) {{
  SetBorder(views::CreateEmptyBorder(gfx::Insets::VH(3, 10)));
  SetBackground(views::CreateRoundedRectBackground(kPurpleChipBg, 12));
  SetEnabledTextColors(kPurpleText);
  SetTooltipText(u"Nyx Tor Circuit & Exit Node");
  RefreshLabel();
}}

NyxTorChipButton::~NyxTorChipButton() = default;

void NyxTorChipButton::RefreshLabel() {{
  if (!profile_ || !profile_->GetOriginalProfile()) return;
  PrefService* prefs = profile_->GetOriginalProfile()->GetPrefs();
  bool tor_on = prefs && prefs->GetBoolean("nyx.tor_incognito_enabled");
  SetText(tor_on ? u"Tor" : u"Tor Off");
  SetEnabledTextColors(tor_on ? kPurpleText : SkColorSetRGB(0xa1, 0xa1, 0xaa));
}}

void NyxTorChipButton::OnButtonPressed() {{
  content::WebContents* wc =
      browser_ && {tab_access}
          ? {tab_access}->GetActiveWebContents()
          : nullptr;
  auto* bubble = new NyxTorCircuitBubbleView(this, wc, profile_);
  views::BubbleDialogDelegateView::CreateBubble(bubble)->Show();
}}

BEGIN_METADATA(NyxTorChipButton)
END_METADATA

NyxTorCircuitBubbleView::NyxTorCircuitBubbleView(
    NyxTorChipButton* anchor,
    content::WebContents* web_contents,
    Profile* profile)
    : LocationBarBubbleDelegateView(static_cast<views::View*>(anchor),
                                    web_contents),
      anchor_(anchor),
      profile_(profile) {{
  SetButtons(static_cast<int>(ui::mojom::DialogButton::kNone));
  SetShowTitle(false);
  set_color(kPurpleBg);
  set_margins(gfx::Insets(16));
  set_corner_radius(18);

  auto* layout = SetLayoutManager(std::make_unique<views::BoxLayout>(
      views::BoxLayout::Orientation::kVertical, gfx::Insets(), 10));
  layout->set_cross_axis_alignment(views::BoxLayout::CrossAxisAlignment::kStretch);

  auto* title = AddChildView(std::make_unique<views::Label>(u"Tor Circuit & Exit Node"));
  title->SetHorizontalAlignment(gfx::ALIGN_LEFT);
  title->SetEnabledColor(kPurpleText);
  title->SetFontList(title->font_list().DeriveWithSizeDelta(2).DeriveWithWeight(
      gfx::Font::Weight::BOLD));

  status_label_ = AddChildView(std::make_unique<views::Label>(u"Checking circuit..."));
  status_label_->SetHorizontalAlignment(gfx::ALIGN_LEFT);
  status_label_->SetEnabledColor(kPurpleMuted);

  hops_label_ = AddChildView(std::make_unique<views::Label>(
      u"This Browser → Entry Guard → Middle Relay → Exit Node"));
  hops_label_->SetMultiLine(true);
  hops_label_->SetMaximumWidth(320);
  hops_label_->SetHorizontalAlignment(gfx::ALIGN_LEFT);
  hops_label_->SetEnabledColor(kPurpleText);

  PrefService* prefs =
      profile_ && profile_->GetOriginalProfile()
          ? profile_->GetOriginalProfile()->GetPrefs()
          : nullptr;

  tor_checkbox_ = AddChildView(std::make_unique<views::Checkbox>(
      u"Enable Tor Proxy in Private Mode (arti)",
      base::BindRepeating(&NyxTorCircuitBubbleView::OnTorToggleChanged,
                          base::Unretained(this))));
  tor_checkbox_->SetChecked(prefs && prefs->GetBoolean("nyx.tor_incognito_enabled"));
  tor_checkbox_->SetEnabledTextColors(kPurpleText);

  onion_checkbox_ = AddChildView(std::make_unique<views::Checkbox>(
      u"Allow .onion Links (Official Tor Browser recommended)",
      base::BindRepeating(&NyxTorCircuitBubbleView::OnOnionToggleChanged,
                          base::Unretained(this))));
  onion_checkbox_->SetChecked(prefs && prefs->GetBoolean("nyx.onion_enabled"));
  onion_checkbox_->SetEnabledTextColors(kPurpleText);

  auto* country_lbl = AddChildView(std::make_unique<views::Label>(u"Exit Node Country"));
  country_lbl->SetHorizontalAlignment(gfx::ALIGN_LEFT);
  country_lbl->SetEnabledColor(kPurpleMuted);

  std::vector<std::u16string> items;
  for (const auto* n : kCountryNames) items.emplace_back(n);
  country_box_ = AddChildView(std::make_unique<views::Combobox>(
      std::make_unique<ui::SimpleComboboxModel>(items)));
  country_box_->SetCallback(base::BindRepeating(
      &NyxTorCircuitBubbleView::OnCountryChanged, base::Unretained(this)));

  auto* btn_row = AddChildView(std::make_unique<views::View>());
  auto* row_layout = btn_row->SetLayoutManager(std::make_unique<views::BoxLayout>(
      views::BoxLayout::Orientation::kHorizontal, gfx::Insets(), 8));
  row_layout->set_main_axis_alignment(views::BoxLayout::MainAxisAlignment::kStart);

  refresh_btn_ = btn_row->AddChildView(std::make_unique<views::MdTextButton>(
      base::BindRepeating(&NyxTorCircuitBubbleView::RunTorAction,
                          base::Unretained(this), "refresh", ""),
      u"New Tor Circuit"));
  refresh_btn_->SetStyle(ui::ButtonStyle::kProminent);

  probe_btn_ = btn_row->AddChildView(std::make_unique<views::MdTextButton>(
      base::BindRepeating(&NyxTorCircuitBubbleView::RunTorAction,
                          base::Unretained(this), "probe", ""),
      u"Check Exit IP"));

  RunTorAction("status", "");
}}

NyxTorCircuitBubbleView::~NyxTorCircuitBubbleView() = default;

void NyxTorCircuitBubbleView::OnTorToggleChanged() {{
  if (updating_ui_ || !profile_ || !profile_->GetOriginalProfile()) return;
  PrefService* prefs = profile_->GetOriginalProfile()->GetPrefs();
  if (prefs) {{
    prefs->SetBoolean("nyx.tor_incognito_enabled", tor_checkbox_->GetChecked());
  }}
  if (anchor_) anchor_->RefreshLabel();
  RunTorAction("status", "");
}}

void NyxTorCircuitBubbleView::OnOnionToggleChanged() {{
  if (updating_ui_ || !profile_ || !profile_->GetOriginalProfile()) return;
  PrefService* prefs = profile_->GetOriginalProfile()->GetPrefs();
  if (prefs) {{
    prefs->SetBoolean("nyx.onion_enabled", onion_checkbox_->GetChecked());
  }}
}}

void NyxTorCircuitBubbleView::OnCountryChanged() {{
  if (updating_ui_) return;
  std::optional<size_t> idx = country_box_->GetSelectedIndex();
  if (!idx.has_value() || *idx >= std::size(kCountryCodes)) return;
  RunTorAction("exit", kCountryCodes[*idx]);
}}

void NyxTorCircuitBubbleView::RunTorAction(const std::string& cmd,
                                           const std::string& arg) {{
  if (cmd == "refresh" || cmd == "probe") {{
    status_label_->SetText(cmd == "refresh" ? u"Rotating Tor circuit..."
                                            : u"Probing Tor exit IP...");
  }}
  base::ThreadPool::PostTaskAndReplyWithResult(
      FROM_HERE, {{base::MayBlock(), base::TaskPriority::USER_VISIBLE}},
      base::BindOnce(
          [](std::string c, std::string a) {{
            if (c == "refresh" || c == "probe" || c == "exit") {{
              nyx::EnsureTorProxyStarted();
            }}
            return nyx::TorControl(c, a);
          }},
          cmd, arg),
      base::BindOnce(&NyxTorCircuitBubbleView::OnTorResult,
                     weak_factory_.GetWeakPtr()));
}}

void NyxTorCircuitBubbleView::OnTorResult(const std::string& json_str) {{
  auto parsed = base::JSONReader::Read(json_str, base::JSON_PARSE_RFC);
  if (!parsed || !parsed->is_dict()) {{
    status_label_->SetText(u"Tor proxy unavailable");
    return;
  }}
  const base::DictValue& d = parsed->GetDict();
  bool ready = d.FindBool("ready").value_or(false);
  int progress = d.FindInt("progress").value_or(0);
  const std::string* cc = d.FindString("exit_country");
  const std::string* ip = d.FindString("exit_ip");

  std::string status_line = ready
      ? "Tor Connected"
      : (progress > 0 ? "Bootstrapping " + std::to_string(progress) + "%" : "Tor Standby");
  if (cc && !cc->empty()) status_line += " (" + *cc + ")";
  if (ip && !ip->empty()) status_line += " • Exit IP: " + *ip;
  status_label_->SetText(base::UTF8ToUTF16(status_line));

  std::string cc_disp = (cc && !cc->empty()) ? *cc : "auto";
  std::string ip_disp = (ip && !ip->empty()) ? (" • " + *ip) : "";
  hops_label_->SetText(base::UTF8ToUTF16(
      "This Browser → Entry Guard → Middle Relay → Exit (" + cc_disp + ")" + ip_disp));

  if (cc) {{
    updating_ui_ = true;
    for (size_t i = 0; i < std::size(kCountryCodes); ++i) {{
      if (*cc == kCountryCodes[i]) {{
        country_box_->SetSelectedIndex(i);
        break;
      }}
    }}
    updating_ui_ = false;
  }}
  if (anchor_) {{
    PrefService* prefs =
        profile_ && profile_->GetOriginalProfile()
            ? profile_->GetOriginalProfile()->GetPrefs()
            : nullptr;
    bool tor_on = prefs && prefs->GetBoolean("nyx.tor_incognito_enabled");
    if (tor_on && cc && !cc->empty()) {{
      anchor_->SetText(base::UTF8ToUTF16("Tor • " + *cc));
    }} else {{
      anchor_->RefreshLabel();
    }}
  }}
}}

BEGIN_METADATA(NyxTorCircuitBubbleView)
END_METADATA
""")

if "class NyxTorChipButton;" not in lbh_t:
    lbh_t = lbh_t.replace("class LocationIconView;", "class LocationIconView;\nclass NyxTorChipButton;", 1)
    lbh_t = lbh_t.replace(
        "raw_ptr<LocationIconView> location_icon_view_ = nullptr;",
        "raw_ptr<LocationIconView> location_icon_view_ = nullptr;\n  raw_ptr<NyxTorChipButton> nyx_tor_button_ = nullptr;",
        1,
    )
    lb_h.write_text(lbh_t, encoding="utf-8")

lb_gn = SRC / "chrome/browser/ui/views/location_bar/BUILD.gn"
lbg_t = lb_gn.read_text(encoding="utf-8")
if "nyx_tor_circuit_bubble.cc" not in lbg_t:
    lbg_t = lbg_t.replace(
        '"//chrome/browser/ui/views/frame:browser_view_header",',
        '"//chrome/browser/ui/views/frame:browser_view_header",\n    "//chrome/browser/nyx:bridge",\n    "//components/prefs",',
        1,
    )
    lbg_t = lbg_t.replace(
        '"location_bar_view.cc",',
        '"location_bar_view.cc",\n      "nyx_tor_circuit_bubble.cc",\n      "nyx_tor_circuit_bubble.h",',
        1,
    )
    lb_gn.write_text(lbg_t, encoding="utf-8")

lb_cc = SRC / "chrome/browser/ui/views/location_bar/location_bar_view.cc"
lbc_t = lb_cc.read_text(encoding="utf-8")
if "nyx_tor_circuit_bubble.h" not in lbc_t:
    lbc_t = lbc_t.replace(
        '#include "chrome/browser/ui/views/location_bar/location_icon_view.h"',
        '#include "chrome/browser/ui/views/location_bar/location_icon_view.h"\n#include "chrome/browser/ui/views/location_bar/nyx_tor_circuit_bubble.h"',
        1,
    )
    lbc_t = lbc_t.replace(
        "  location_icon_view_ = AddChildView(std::move(location_icon_view));",
        "  location_icon_view_ = AddChildView(std::move(location_icon_view));\n  if (profile_ && profile_->IsIncognitoProfile()) {\n    nyx_tor_button_ = AddChildView(std::make_unique<NyxTorChipButton>(profile_, browser_));\n  }",
        1,
    )
    lbc_t = lbc_t.replace(
        "  add_trailing_decoration(clear_all_button_, /*intra_item_padding=*/0,",
        "  if (nyx_tor_button_) {\n    nyx_tor_button_->RefreshLabel();\n    add_trailing_decoration(nyx_tor_button_, /*intra_item_padding=*/4, /*edge_padding=*/trailing_decorations_edge_padding);\n  }\n  add_trailing_decoration(clear_all_button_, /*intra_item_padding=*/0,",
        1,
    )
    lb_cc.write_text(lbc_t, encoding="utf-8")

# ------------------------------------------------------------------------------
# D. Fix NyxWebUIHandler dispatch & setup_done (no `cr is not defined`)
# ------------------------------------------------------------------------------
print("[M6 3/7] Wiring NyxWebUIHandler custom event dispatch + setup_done...")
nwh_cc = SRC / "chrome/browser/nyx/nyx_webui_handler.cc"
nwt = nwh_cc.read_text(encoding="utf-8")
nwt = nwt.replace('FireWebUIListener("nyx-state", state);', 'CallJavascriptFunction("window.__nyxDispatch", base::Value("nyx-state"), state);')
nwt = nwt.replace('FireWebUIListener("nyx-tor-circuit", base::Value(json));', 'CallJavascriptFunction("window.__nyxDispatch", base::Value("nyx-tor-circuit"), base::Value(json));')
nwt = nwt.replace('FireWebUIListener("nyx-kdbx-list", base::Value(json));', 'CallJavascriptFunction("window.__nyxDispatch", base::Value("nyx-kdbx-list"), base::Value(json));')
if '"nyx.setup_done"' not in nwt:
    nwt = nwt.replace(
        '  SyncRuntimeFlagsFromPrefs(prefs);\n}',
        '  prefs->SetBoolean("nyx.setup_done", true);\n  SyncRuntimeFlagsFromPrefs(prefs);\n}',
        1,
    )
    nwt = nwt.replace(
        '  state.Set("translate_url", prefs->GetString("nyx.translate_url"));',
        '  state.Set("translate_url", prefs->GetString("nyx.translate_url"));\n  state.Set("setup_done", prefs->GetBoolean("nyx.setup_done"));',
        1,
    )
nwh_cc.write_text(nwt, encoding="utf-8")

# ------------------------------------------------------------------------------
# E. Fix Onboarding CSS & TrustedTypes-safe JS (ZERO innerHTML!)
# ------------------------------------------------------------------------------
print("[M6 4/7] Fixing Onboarding CSS & TrustedTypes-safe nyx_newtab.js...")
ntp_css = SRC / "chrome/browser/resources/new_tab_page/nyx_newtab.css"
if ntp_css.exists():
    nct = ntp_css.read_text(encoding="utf-8")
    # Remove duplicate `#nyxOnboardingRoot { display: flex; ... }` that prevented hiding!
    nct = re.sub(r"\n\s*#nyxOnboardingRoot\s*\{\s*\n\s*display:\s*flex;\s*flex-direction:\s*column;[^}]*\}", "\n", nct)
    ntp_css.write_text(nct, encoding="utf-8")

ntp_js = SRC / "chrome/browser/resources/new_tab_page/nyx_newtab.js"
if ntp_js.exists():
    njt = ntp_js.read_text(encoding="utf-8")
    if "__nyxDispatch" not in njt:
        njt = 'window.__nyxDispatch = (ev, data) => window.dispatchEvent(new CustomEvent(ev, { detail: data }));\n' + njt
    # Ensure onboarding themeBtn syncs with New Tab themeToggle & C++ ThemeService
    njt = njt.replace(
        'themeBtn.textContent = theme === "dark" ? "Dark" : "Light";',
        'themeBtn.textContent = theme === "dark" ? "Dark" : "Light";\n      const tBtn2 = document.getElementById("themeToggle");\n      if (tBtn2) tBtn2.textContent = themeBtn.textContent;\n      window.chrome?.send?.("nyxSetColorScheme", [theme]);',
    )
    njt = njt.replace(
        'document.getElementById("skipBtn").onclick = () => { store.set("setupDone", true); delete root.dataset.onboarding; };',
        'document.getElementById("skipBtn").onclick = () => { store.set("setupDone", true); window.chrome?.send?.("nyxSetPref", ["nyx.setup_done", true]); delete root.dataset.onboarding; };',
    )
    ntp_js.write_text(njt, encoding="utf-8")

# ------------------------------------------------------------------------------
# F. Fix incognito_tab.js (no cr.js import) + verify incognito_tab.html CSP/resource serving
# ------------------------------------------------------------------------------
print("[M6 5/7] Fixing incognito_tab.js & ntp_resource_cache.cc...")
inc_dir = SRC / "chrome/browser/resources/new_tab_page_incognito_guest"
inc_js = inc_dir / "incognito_tab.js"
inc_js.write_text("""// Copyright 2026 Nyx Browser Contributors. GPL-2.0-only.
window.__nyxDispatch = (ev, data) => window.dispatchEvent(new CustomEvent(ev, { detail: data }));
const addWebUiListener = (ev, cb) => window.addEventListener(ev, (e) => cb(e.detail));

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
  if (!data || !statusLine || !circuitList) return;
  const stateLabel = data.ready
    ? `Connected (Epoch #${data.circuit_epoch || 1})`
    : (data.progress > 0 ? `Bootstrapping ${data.progress}%` : 'Tor Offline');
  statusLine.textContent = `${stateLabel} • Exit IP: ${data.exit_ip || 'Not probed'}`;
  if (exitSel && data.exit_country) exitSel.value = data.exit_country;
  while (circuitList.firstChild) circuitList.removeChild(circuitList.firstChild);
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
  if (!st) return;
  if (torBox) torBox.checked = !!st.tor_incognito_enabled;
  if (onionBox) onionBox.checked = !!st.onion_enabled;
  if (st.tor_incognito_enabled) chrome.send('nyxTorControl', ['status']);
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
  if (statusLine) statusLine.textContent = 'Rotating Tor circuit...';
  chrome.send('nyxTorControl', ['refresh']);
});
probeBtn?.addEventListener('click', () => {
  if (statusLine) statusLine.textContent = 'Probing Tor exit IP...';
  chrome.send('nyxTorControl', ['probe']);
});
""", encoding="utf-8")

# Because browser_resources.grd uses flattenhtml="true" on incognito_tab.html,
# verify whether `incognito_tab.js` is inlined or served separately: inline it cleanly if not in grd!
grd_txt = (SRC / "chrome/browser/browser_resources.grd").read_text(encoding="utf-8")
if "incognito_tab.js" not in grd_txt:
    inc_html = inc_dir / "incognito_tab.html"
    iht = inc_html.read_text(encoding="utf-8")
    js_body = inc_js.read_text(encoding="utf-8")
    iht = iht.replace('<script type="module" src="incognito_tab.js"></script>', f"<script>\n{js_body}\n</script>")
    inc_html.write_text(iht, encoding="utf-8")
    print("  -> Inlined incognito_tab.js cleanly into flattenhtml incognito_tab.html")

# ------------------------------------------------------------------------------
# G. Fix Mojo promise error in power_bookmarks_app.ts & Stylelint-clean WebUI CSS
# ------------------------------------------------------------------------------
print("[M6 6/7] Fixing Bookmarks Mojo promise & applying Stylelint-clean challenge.faresfares.org CSS...")
pba = SRC / "chrome/browser/resources/side_panel/bookmarks/power_bookmarks_app.ts"
if pba.exists():
    pbt = pba.read_text(encoding="utf-8")
    pbt = pbt.replace(
        "this.api_.isActiveTabInSplit()",
        "(this.api_.isActiveTabInSplit ? this.api_.isActiveTabInSplit() : Promise.resolve(false))",
    )
    pba.write_text(pbt, encoding="utf-8")

CLEAN_CSS = """/* === Nyx Browser Unified Theme (challenge.faresfares.org) === */

:root,
html,
body {
  --nyx-bg: #f4f4f6;
  --nyx-surface: #fff;
  --nyx-surface-2: #fafafa;
  --nyx-border: #e4e4e7;
  --nyx-text: #09090b;
  --nyx-muted: #71717a;
  --nyx-accent: #09090b;
  --nyx-accent-text: #fff;
  --cr-primary-text-color: #09090b !important;
  --cr-secondary-text-color: #71717a !important;
  --cr-card-background-color: #fff !important;
  --cr-card-border-radius: 20px !important;
  --cr-link-color: #09090b !important;
  --cr-focus-outline-color: #09090b !important;
  --google-blue-500: #09090b !important;
  --google-blue-600: #09090b !important;
  --google-blue-300: #fafafa !important;
  --md-background-color: #f4f4f6 !important;
  font-family: -apple-system, BlinkMacSystemFont, 'Inter', 'Segoe UI', Roboto, sans-serif !important;
}

@media (prefers-color-scheme: dark) {
  :root,
  html,
  body {
    --nyx-bg: #000;
    --nyx-surface: #121215;
    --nyx-surface-2: #18181d;
    --nyx-border: #27272a;
    --nyx-text: #fff;
    --nyx-muted: #a1a1aa;
    --nyx-accent: #fff;
    --nyx-accent-text: #09090b;
    --cr-primary-text-color: #fff !important;
    --cr-secondary-text-color: #a1a1aa !important;
    --cr-card-background-color: #121215 !important;
    --cr-link-color: #fafafa !important;
    --cr-focus-outline-color: #fafafa !important;
    --google-blue-500: #fff !important;
    --google-blue-600: #e4e4e7 !important;
    --google-blue-300: #fff !important;
    --md-background-color: #000 !important;
  }
}

html,
body {
  background: var(--nyx-bg) !important;
  color: var(--nyx-text) !important;
  -webkit-font-smoothing: antialiased;
}

cr-button,
button {
  border-radius: 9999px !important;
}

cr-card,
.card,
.experiment,
.section-card {
  background: var(--nyx-surface) !important;
  border: 1px solid var(--nyx-border) !important;
  border-radius: 20px !important;
  box-shadow: none !important;
}

cr-dialog::part(dialog),
dialog {
  background: var(--nyx-surface) !important;
  border: 1px solid var(--nyx-border) !important;
  border-radius: 20px !important;
  color: var(--nyx-text) !important;
}

cr-toolbar {
  --cr-toolbar-background-color: var(--nyx-bg) !important;
  border-bottom: 1px solid var(--nyx-border) !important;
}

cr-input {
  --cr-input-border-radius: 14px !important;
}
"""

marker = "/* === Nyx Browser Unified Theme (challenge.faresfares.org) === */"
for pattern in [
    "chrome/browser/resources/settings/settings_vars.css",
    "chrome/browser/resources/downloads/downloads.css",
    "chrome/browser/resources/history/history.css",
    "chrome/browser/resources/extensions/extensions.css",
    "chrome/browser/resources/tab_search/tab_search.css",
    "chrome/browser/resources/side_panel/bookmarks/power_bookmarks_list.css",
    "chrome/browser/resources/signin/profile_picker/profile_picker_main_view.css",
    "chrome/browser/resources/webui_toolbar/toolbar.css",
]:
    fp = SRC / pattern
    if fp.exists():
        txt = fp.read_text(encoding="utf-8", errors="ignore").split(marker)[0].rstrip()
        fp.write_text(txt + "\n\n" + CLEAN_CSS, encoding="utf-8")

for flags_css in SRC.glob("**/flags*.css"):
    if "out/" in str(flags_css) or "third_party/" in str(flags_css):
        continue
    txt = flags_css.read_text(encoding="utf-8", errors="ignore").split(marker)[0].rstrip()
    flags_css.write_text(txt + "\n\n" + CLEAN_CSS, encoding="utf-8")

print("[M6 7/7] Done!")
