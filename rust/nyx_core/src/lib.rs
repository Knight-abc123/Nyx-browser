use adblock::engine::Engine;
use adblock::lists::{FilterSet, ParseOptions};
use adblock::request::Request;
use keepass::db::GroupRef;
use keepass::{Database, DatabaseKey};
use serde::{Deserialize, Serialize};
use std::cell::RefCell;
use std::collections::HashMap;
use std::ffi::{CStr, CString};
use std::fs::{self, File};
use std::io::Read;
use std::os::raw::{c_char, c_int};
use std::os::unix::fs::PermissionsExt;
use std::panic::{catch_unwind, AssertUnwindSafe};
use std::path::{Path, PathBuf};
use std::process::{Child, Command, Stdio};
use std::sync::{Mutex, Once, RwLock};
use std::time::{Duration, SystemTime, UNIX_EPOCH};
use url::Url;

static INIT_ONCE: Once = Once::new();
static ENGINE_BYTES: RwLock<(u64, Vec<u8>)> = RwLock::new((0, Vec::new()));
static FLAGS: RwLock<Option<HashMap<String, bool>>> = RwLock::new(None);
static TOR_CHILD: Mutex<Option<Child>> = Mutex::new(None);

thread_local! {
    static TLS_ENGINE: RefCell<(u64, Option<Engine>)> = const { RefCell::new((0, None)) };
}

const BUILTIN_RULES: &str = r#"
||doubleclick.net^
||googlesyndication.com^
||googleadservices.com^
||google-analytics.com^
||googletagmanager.com^
||connect.facebook.net^
||facebook.com/tr^
||analytics.twitter.com^
||ads-twitter.com^
||bat.bing.com^
||criteo.com^
||criteo.net^
||taboola.com^
||outbrain.com^
||pubmatic.com^
||rubiconproject.com^
||openx.net^
||adnxs.com^
||scorecardresearch.com^
||quantserve.com^
||hotjar.com^
||mixpanel.com^
||segment.io^
||segment.com^
||amplitude.com^
||sentry.io^
||clarity.ms^
||tiktok.com/i18n/pixel^
||ads.yahoo.com^
||amazon-adsystem.com^
||omtrdc.net^
||demdex.net^
||branch.io^
||appsflyer.com^
||adjust.com^
||kochava.com^
! Search AI-slop & chat widget suppression
||duckduckgo.com/duckchat^$domain=duckduckgo.com
||search.brave.com/api/summarizer^$domain=search.brave.com
||search.brave.com/api/chat^$domain=search.brave.com
"#;

const SEARCH_DOMAINS: &[&str] = &[
    "search.faresfares.org",
    "duckduckgo.com",
    "search.brave.com",
    "startpage.com",
];

const AI_SLOP_SEARCH_HOSTS: &[&str] = &[
    "duckchat",
    "ai-overview",
    "aisummarizer",
    "slop-ai",
    "perplexity-widget",
    "folae",
];

const TRACKING_PARAMS: &[&str] = &[
    "fbclid", "gclid", "gbraid", "wbraid", "dclid", "mc_eid", "mc_cid",
    "igshid", "igsh", "yclid", "_hsenc", "_hsmi", "msclkid", "twclid",
    "ttclid", "sc_cid", "wickedid", "vero_id", "mkt_tok", "oly_enc_id",
    "oly_anon_id", "ref_src", "ref_url", "spm", "s_kwcid", "gs_lcrp",
    "ei", "ved", "oq",
];

fn config_dir() -> PathBuf {
    let base = std::env::var_os("XDG_CONFIG_HOME")
        .map(PathBuf::from)
        .or_else(|| std::env::var_os("HOME").map(|h| PathBuf::from(h).join(".config")))
        .unwrap_or_else(|| PathBuf::from("/tmp"));
    base.join("nyx-browser")
}

fn ensure_private_dir(p: &Path) {
    let _ = fs::create_dir_all(p);
    let _ = fs::set_permissions(p, fs::Permissions::from_mode(0o700));
}

fn adblock_dir() -> PathBuf {
    config_dir().join("adblock")
}

fn playlist_dir() -> PathBuf {
    config_dir().join("playlist")
}

fn default_flag(name: &str) -> bool {
    match name {
        "adblock_enabled" => true,
        "search_ai_blocker" => true,
        "onion_enabled" => false,
        "tor_incognito_enabled" => false,
        "fingerprint_protection" => true,
        "jit_blocked" => true,
        "strip_upload_metadata" => true,
        _ => true,
    }
}

fn get_flag_internal(name: &str) -> bool {
    if let Ok(guard) = FLAGS.try_read() {
        if let Some(ref map) = *guard {
            if let Some(&v) = map.get(name) {
                return v;
            }
        }
    }
    default_flag(name)
}

fn ureq_agent() -> ureq::Agent {
    ureq::Agent::config_builder()
        .timeout_global(Some(Duration::from_secs(20)))
        .build()
        .new_agent()
}

fn ureq_download_text(url: &str, dst: &Path) -> bool {
    let Ok(resp) = ureq_agent().get(url).header("User-Agent", "Nyx-Browser/1.0").call() else {
        return false;
    };
    let mut body = String::new();
    if resp.into_body().into_reader().take(25 * 1024 * 1024).read_to_string(&mut body).is_err() {
        return false;
    }
    if body.trim().is_empty() {
        return false;
    }
    let tmp = dst.with_extension("tmp");
    if fs::write(&tmp, body.as_bytes()).is_err() {
        let _ = fs::remove_file(&tmp);
        return false;
    }
    fs::rename(&tmp, dst).is_ok()
}

fn load_and_compile_engine() {
    let dir = adblock_dir();
    ensure_private_dir(&dir);
    let bin_path = dir.join("engine.bin");

    if let Ok(bytes) = fs::read(&bin_path) {
        if !bytes.is_empty() {
            let mut probe = Engine::default();
            if probe.deserialize(&bytes).is_ok() {
                if let Ok(mut guard) = ENGINE_BYTES.write() {
                    guard.0 = guard.0.wrapping_add(1);
                    guard.1 = bytes;
                }
                return;
            }
        }
    }

    let mut filter_set = FilterSet::new(false);
    filter_set.add_filter_list(BUILTIN_RULES.to_string(), ParseOptions::default());

    if let Ok(entries) = fs::read_dir(&dir) {
        for entry in entries.flatten() {
            let path = entry.path();
            if path.extension().and_then(|e| e.to_str()) == Some("txt") {
                if let Ok(content) = fs::read_to_string(&path) {
                    filter_set.add_filter_list(content, ParseOptions::default());
                }
            }
        }
    }

    let engine = Engine::new_with_filter_set(filter_set);
    let serialized = engine.serialize();
    let _ = fs::write(&bin_path, &serialized);

    if let Ok(mut guard) = ENGINE_BYTES.write() {
        guard.0 = guard.0.wrapping_add(1);
        guard.1 = serialized;
    }
}

fn refresh_lists_if_stale(force: bool) {
    let dir = adblock_dir();
    ensure_private_dir(&dir);
    let stamp = dir.join(".last_update");
    if !force {
        let stale = fs::metadata(&stamp)
            .and_then(|m| m.modified())
            .map(|t| SystemTime::now().duration_since(t).unwrap_or_default() > Duration::from_secs(86400))
            .unwrap_or(true);
        if !stale {
            return;
        }
    }

    let lists = [
        ("easylist.txt", "https://easylist.to/easylist/easylist.txt"),
        ("easyprivacy.txt", "https://easylist.to/easylist/easyprivacy.txt"),
        ("ubo_filters.txt", "https://ublockorigin.github.io/uAssets/filters/filters.txt"),
        ("ubo_privacy.txt", "https://ublockorigin.github.io/uAssets/filters/privacy.txt"),
    ];
    let mut updated = false;
    for (name, url) in lists {
        if ureq_download_text(url, &dir.join(name)) {
            updated = true;
        }
    }
    if updated {
        let _ = fs::write(&stamp, b"ok");
        let _ = fs::remove_file(dir.join("engine.bin"));
        load_and_compile_engine();
    }
}

#[no_mangle]
pub extern "C" fn nyx_core_init() {
    let _ = catch_unwind(|| {
        INIT_ONCE.call_once(|| {
            std::thread::spawn(|| {
                load_and_compile_engine();
                refresh_lists_if_stale(false);
            });
        });
    });
}

#[no_mangle]
pub extern "C" fn nyx_core_reload_adblock() {
    let _ = catch_unwind(|| {
        std::thread::spawn(|| {
            refresh_lists_if_stale(true);
        });
    });
}

#[no_mangle]
pub extern "C" fn nyx_set_flag(name_ptr: *const c_char, val: c_int) {
    let _ = catch_unwind(|| {
        if name_ptr.is_null() {
            return;
        }
        let name = unsafe { CStr::from_ptr(name_ptr) }.to_string_lossy().into_owned();
        if let Ok(mut guard) = FLAGS.write() {
            let map = guard.get_or_insert_with(HashMap::new);
            map.insert(name, val != 0);
        }
    });
}

#[no_mangle]
pub extern "C" fn nyx_get_flag(name_ptr: *const c_char) -> c_int {
    catch_unwind(|| {
        if name_ptr.is_null() {
            return 0;
        }
        let name = unsafe { CStr::from_ptr(name_ptr) }.to_string_lossy();
        if get_flag_internal(&name) { 1 } else { 0 }
    })
    .unwrap_or(0)
}

#[no_mangle]
pub extern "C" fn nyx_start_tor(exe_dir_ptr: *const c_char) -> c_int {
    catch_unwind(|| {
        let Ok(mut guard) = TOR_CHILD.lock() else {
            return 0;
        };
        if let Some(ref mut ch) = *guard {
            if matches!(ch.try_wait(), Ok(None)) {
                return 1;
            }
        }

        let mut candidates: Vec<PathBuf> = Vec::new();
        if !exe_dir_ptr.is_null() {
            let dir = unsafe { CStr::from_ptr(exe_dir_ptr) }.to_string_lossy();
            candidates.push(PathBuf::from(dir.as_ref()).join("nyx-arti-proxy"));
            candidates.push(PathBuf::from(dir.as_ref()).join("nyx-arti"));
        }
        if let Some(home) = std::env::var_os("HOME") {
            candidates.push(PathBuf::from(&home).join("Nyx-browser/rust/nyx_arti_proxy/target/release/nyx_arti_proxy"));
            candidates.push(PathBuf::from(&home).join("Nyx-browser/rust/arti_out/bin/arti"));
            candidates.push(PathBuf::from(&home).join(".cargo/bin/arti"));
        }
        candidates.push(PathBuf::from("arti"));

        let cfg = config_dir();
        let state_dir = cfg.join("arti-state");
        let cache_dir = cfg.join("arti-cache");
        ensure_private_dir(&cfg);
        ensure_private_dir(&state_dir);
        ensure_private_dir(&cache_dir);

        for bin in candidates {
            if bin.as_os_str() != "arti" && !bin.exists() {
                continue;
            }
            if let Ok(child) = Command::new(&bin)
                .args([
                    "proxy",
                    "-p", "9150",
                    "-d", "9153",
                    "-o", &format!("storage.state_dir={:?}", state_dir),
                    "-o", &format!("storage.cache_dir={:?}", cache_dir),
                ])
                .stdin(Stdio::null())
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .spawn()
            {
                *guard = Some(child);
                return 1;
            }
        }
        0
    })
    .unwrap_or(0)
}

#[no_mangle]
pub extern "C" fn nyx_stop_tor() {
    let _ = catch_unwind(|| {
        if let Ok(mut guard) = TOR_CHILD.lock() {
            if let Some(mut ch) = guard.take() {
                let _ = ch.kill();
                let _ = ch.wait();
            }
        }
    });
}

fn resource_type_str(rt: c_int) -> &'static str {
    match rt {
        0 => "document",
        1 => "subdocument",
        2 => "stylesheet",
        3 => "script",
        4 => "image",
        5 => "font",
        6 => "object",
        7 => "media",
        13 => "xhr",
        14 => "ping",
        16 => "websocket",
        _ => "other",
    }
}

#[no_mangle]
pub extern "C" fn nyx_adblock_check_url(
    url_ptr: *const c_char,
    source_ptr: *const c_char,
    resource_type: c_int,
    method_ptr: *const c_char,
) -> c_int {
    catch_unwind(AssertUnwindSafe(|| {
        if url_ptr.is_null() {
            return 0;
        }
        nyx_core_init();

        let url = unsafe { CStr::from_ptr(url_ptr) }.to_string_lossy();
        let source = if source_ptr.is_null() {
            String::new()
        } else {
            unsafe { CStr::from_ptr(source_ptr) }.to_string_lossy().into_owned()
        };

        if get_flag_internal("search_ai_blocker")
            && !source.is_empty()
            && SEARCH_DOMAINS.iter().any(|d| source.contains(d))
        {
            let lower = url.to_ascii_lowercase();
            if AI_SLOP_SEARCH_HOSTS.iter().any(|h| lower.contains(h)) {
                return 1;
            }
        }

        if !get_flag_internal("adblock_enabled") {
            return 0;
        }

        let method = if method_ptr.is_null() {
            "GET".to_string()
        } else {
            unsafe { CStr::from_ptr(method_ptr) }.to_string_lossy().into_owned()
        };
        let eff_source = if source.is_empty() { url.as_ref() } else { source.as_str() };
        let rtype = resource_type_str(resource_type);

        TLS_ENGINE.with(|cell| {
            let mut slot = cell.borrow_mut();
            if let Ok(guard) = ENGINE_BYTES.try_read() {
                if guard.0 != 0 && slot.0 != guard.0 && !guard.1.is_empty() {
                    let mut eng = Engine::default();
                    if eng.deserialize(&guard.1).is_ok() {
                        slot.1 = Some(eng);
                        slot.0 = guard.0;
                    }
                }
            }
            if let Some(ref engine) = slot.1 {
                if let Ok(req) = Request::new(url.as_ref(), eff_source, rtype, &method) {
                    let res = engine.check_network_request(&req);
                    if res.filter.is_some() && res.exception.is_none() {
                        return 1;
                    }
                }
            }
            0
        })
    }))
    .unwrap_or(0)
}

#[no_mangle]
pub extern "C" fn nyx_strip_tracking_params(url_ptr: *const c_char) -> *mut c_char {
    catch_unwind(AssertUnwindSafe(|| {
        if url_ptr.is_null() {
            return std::ptr::null_mut();
        }
        let raw = unsafe { CStr::from_ptr(url_ptr) }.to_string_lossy();
        let Ok(mut parsed) = Url::parse(&raw) else {
            return std::ptr::null_mut();
        };
        if parsed.query().is_none() {
            return std::ptr::null_mut();
        }

        let orig: Vec<(String, String)> = parsed
            .query_pairs()
            .map(|(k, v)| (k.into_owned(), v.into_owned()))
            .collect();
        let kept: Vec<(String, String)> = orig
            .iter()
            .filter(|(k, _)| {
                let kl = k.to_ascii_lowercase();
                !kl.starts_with("utm_") && !TRACKING_PARAMS.contains(&kl.as_str())
            })
            .cloned()
            .collect();

        if kept.len() == orig.len() {
            return std::ptr::null_mut();
        }

        if kept.is_empty() {
            parsed.set_query(None);
        } else {
            let mut pairs = parsed.query_pairs_mut();
            pairs.clear();
            for (k, v) in kept {
                pairs.append_pair(&k, &v);
            }
        }

        CString::new(parsed.as_str())
            .map(|c| c.into_raw())
            .unwrap_or(std::ptr::null_mut())
    }))
    .unwrap_or(std::ptr::null_mut())
}

#[no_mangle]
pub extern "C" fn nyx_free_string(ptr: *mut c_char) {
    let _ = catch_unwind(|| {
        if !ptr.is_null() {
            unsafe {
                let _ = CString::from_raw(ptr);
            }
        }
    });
}

fn kdbx_path() -> PathBuf {
    let cfg = config_dir();
    ensure_private_dir(&cfg);
    cfg.join("vault.kdbx")
}

#[no_mangle]
pub extern "C" fn nyx_kdbx_save_entry(
    url_ptr: *const c_char,
    user_ptr: *const c_char,
    pass_ptr: *const c_char,
    key_ptr: *const c_char,
) -> c_int {
    catch_unwind(AssertUnwindSafe(|| {
        if url_ptr.is_null() || pass_ptr.is_null() || key_ptr.is_null() {
            return 0;
        }
        let url = unsafe { CStr::from_ptr(url_ptr) }.to_string_lossy();
        let user = if user_ptr.is_null() { "" } else { unsafe { CStr::from_ptr(user_ptr) }.to_str().unwrap_or("") };
        let pass = unsafe { CStr::from_ptr(pass_ptr) }.to_string_lossy();
        let master_pass = unsafe { CStr::from_ptr(key_ptr) }.to_string_lossy();

        let path = kdbx_path();
        let mut db = if path.exists() {
            let Ok(mut file) = File::open(&path) else { return 0; };
            let key = DatabaseKey::new().with_password(&master_pass);
            let Ok(db) = Database::open(&mut file, key) else { return 0; };
            db
        } else {
            let mut db = Database::new();
            db.meta.database_name = Some("Nyx Vault".to_string());
            db
        };

        {
            let mut root = db.root_mut();
            let mut entry = root.add_entry();
            entry.set_unprotected("Title", url.as_ref());
            entry.set_unprotected("UserName", user);
            entry.set_protected("Password", pass.as_ref());
            entry.set_unprotected("URL", url.as_ref());
        }

        let Ok(mut out_file) = File::create(&path) else { return 0; };
        let _ = fs::set_permissions(&path, fs::Permissions::from_mode(0o600));
        let save_key = DatabaseKey::new().with_password(&master_pass);
        if db.save(&mut out_file, save_key).is_ok() { 1 } else { 0 }
    }))
    .unwrap_or(0)
}

#[no_mangle]
pub extern "C" fn nyx_kdbx_list_entries(key_ptr: *const c_char) -> *mut c_char {
    catch_unwind(AssertUnwindSafe(|| {
        if key_ptr.is_null() {
            return std::ptr::null_mut();
        }
        let master_pass = unsafe { CStr::from_ptr(key_ptr) }.to_string_lossy();
        let path = kdbx_path();
        if !path.exists() {
            return CString::new("[]").unwrap().into_raw();
        }

        let key = DatabaseKey::new().with_password(&master_pass);
        let Ok(mut file) = File::open(&path) else { return std::ptr::null_mut(); };
        let Ok(db) = Database::open(&mut file, key) else { return std::ptr::null_mut(); };

        let mut list: Vec<HashMap<String, String>> = Vec::new();
        fn collect_entries(group: GroupRef<'_>, list: &mut Vec<HashMap<String, String>>) {
            for e in group.entries() {
                let mut item = HashMap::new();
                item.insert("title".to_string(), e.get_title().unwrap_or("").to_string());
                item.insert("username".to_string(), e.get_username().unwrap_or("").to_string());
                item.insert("password".to_string(), e.get_password().unwrap_or("").to_string());
                item.insert("url".to_string(), e.get_url().unwrap_or("").to_string());
                list.push(item);
            }
            for sub in group.groups() {
                collect_entries(sub, list);
            }
        }
        collect_entries(db.root(), &mut list);

        let json = serde_json::to_string(&list).unwrap_or_else(|_| "[]".to_string());
        CString::new(json).map(|c| c.into_raw()).unwrap_or(std::ptr::null_mut())
    }))
    .unwrap_or(std::ptr::null_mut())
}

#[derive(Serialize)]
struct TranslateReq<'a> {
    q: &'a str,
    source: &'a str,
    target: &'a str,
}

#[no_mangle]
pub extern "C" fn nyx_translate_text(
    server_ptr: *const c_char,
    text_ptr: *const c_char,
    source_ptr: *const c_char,
    target_ptr: *const c_char,
) -> *mut c_char {
    catch_unwind(AssertUnwindSafe(|| {
        if text_ptr.is_null() || target_ptr.is_null() {
            return std::ptr::null_mut();
        }
        let server = if server_ptr.is_null() {
            "https://translate.faresfares.org".to_string()
        } else {
            unsafe { CStr::from_ptr(server_ptr) }.to_string_lossy().trim_end_matches('/').to_string()
        };
        let text = unsafe { CStr::from_ptr(text_ptr) }.to_string_lossy();
        let src = if source_ptr.is_null() { "auto".to_string() } else { unsafe { CStr::from_ptr(source_ptr) }.to_string_lossy().into_owned() };
        let tgt = unsafe { CStr::from_ptr(target_ptr) }.to_string_lossy();

        let payload = serde_json::to_string(&TranslateReq {
            q: text.as_ref(),
            source: &src,
            target: tgt.as_ref(),
        }).unwrap_or_default();

        let endpoint = format!("{server}/translate");
        let Ok(resp) = ureq_agent()
            .post(&endpoint)
            .header("Content-Type", "application/json")
            .send(payload.as_bytes())
        else {
            return std::ptr::null_mut();
        };
        let mut body = String::new();
        if resp.into_body().into_reader().take(2 * 1024 * 1024).read_to_string(&mut body).is_err() {
            return std::ptr::null_mut();
        }
        CString::new(body).map(|c| c.into_raw()).unwrap_or(std::ptr::null_mut())
    }))
    .unwrap_or(std::ptr::null_mut())
}

#[derive(Serialize, Deserialize, Clone)]
struct PlaylistItem {
    id: String,
    title: String,
    source_url: String,
    file_path: String,
    created_at: u64,
}

fn playlist_index_path() -> PathBuf {
    let dir = playlist_dir();
    ensure_private_dir(&dir);
    dir.join("playlist.json")
}

fn read_playlist() -> Vec<PlaylistItem> {
    let p = playlist_index_path();
    fs::read_to_string(&p)
        .ok()
        .and_then(|s| serde_json::from_str(&s).ok())
        .unwrap_or_default()
}

fn write_playlist(items: &[PlaylistItem]) {
    let p = playlist_index_path();
    if let Ok(json) = serde_json::to_string_pretty(items) {
        let _ = fs::write(&p, json);
    }
}

#[no_mangle]
pub extern "C" fn nyx_playlist_save(url_ptr: *const c_char, title_ptr: *const c_char) -> c_int {
    catch_unwind(AssertUnwindSafe(|| {
        if url_ptr.is_null() {
            return 0;
        }
        let url = unsafe { CStr::from_ptr(url_ptr) }.to_string_lossy().into_owned();
        if !url.starts_with("http://") && !url.starts_with("https://") {
            return 0;
        }
        let title = if title_ptr.is_null() {
            "Saved Video".to_string()
        } else {
            unsafe { CStr::from_ptr(title_ptr) }.to_string_lossy().into_owned()
        };

        let ts = SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_secs();
        let id = format!("nyx_{ts}");
        let dir = playlist_dir();
        ensure_private_dir(&dir);
        let out_mp4 = dir.join(format!("{id}.mp4"));

        std::thread::spawn(move || {
            let status = Command::new("ffmpeg")
                .args(["-y", "-loglevel", "error", "-i", &url, "-c", "copy", "-movflags", "+faststart"])
                .arg(&out_mp4)
                .stdin(Stdio::null())
                .stdout(Stdio::null())
                .stderr(Stdio::null())
                .status();

            if status.map(|s| s.success()).unwrap_or(false) && out_mp4.exists() {
                let mut items = read_playlist();
                items.insert(0, PlaylistItem {
                    id,
                    title,
                    source_url: url,
                    file_path: out_mp4.to_string_lossy().into_owned(),
                    created_at: ts,
                });
                write_playlist(&items);
            }
        });
        1
    }))
    .unwrap_or(0)
}

#[no_mangle]
pub extern "C" fn nyx_playlist_list() -> *mut c_char {
    catch_unwind(AssertUnwindSafe(|| {
        let items = read_playlist();
        let json = serde_json::to_string(&items).unwrap_or_else(|_| "[]".to_string());
        CString::new(json).map(|c| c.into_raw()).unwrap_or(std::ptr::null_mut())
    }))
    .unwrap_or(std::ptr::null_mut())
}

#[no_mangle]
pub extern "C" fn nyx_playlist_delete(id_ptr: *const c_char) -> c_int {
    catch_unwind(AssertUnwindSafe(|| {
        if id_ptr.is_null() {
            return 0;
        }
        let id = unsafe { CStr::from_ptr(id_ptr) }.to_string_lossy();
        let mut items = read_playlist();
        let mut removed = false;
        items.retain(|it| {
            if it.id == id.as_ref() {
                let _ = fs::remove_file(&it.file_path);
                removed = true;
                false
            } else {
                true
            }
        });
        if removed {
            write_playlist(&items);
            1
        } else {
            0
        }
    }))
    .unwrap_or(0)
}


// ==============================================================================
// Tor Circuit Status, Refresh & Exit Country Control (127.0.0.1:9151)
// ==============================================================================
fn tor_ctrl_request(path: &str) -> String {
    let url = format!("http://127.0.0.1:9151{path}");
    let Ok(resp) = ureq_agent().get(&url).call() else {
        return r#"{"ready":false,"progress":0,"exit_country":"auto","circuit_epoch":0,"exit_ip":"Tor Off","hops":["Enable Tor in Private Mode to build a circuit"]}"#.to_string();
    };
    let mut body = String::new();
    let _ = resp.into_body().into_reader().take(65536).read_to_string(&mut body);
    if body.is_empty() { "{}".to_string() } else { body }
}

#[no_mangle]
pub extern "C" fn nyx_tor_control(action_ptr: *const c_char, arg_ptr: *const c_char) -> *mut c_char {
    catch_unwind(AssertUnwindSafe(|| {
        let action = if action_ptr.is_null() { "" } else { unsafe { CStr::from_ptr(action_ptr) }.to_str().unwrap_or("") };
        let arg = if arg_ptr.is_null() { "" } else { unsafe { CStr::from_ptr(arg_ptr) }.to_str().unwrap_or("") };
        let path = match action {
            "refresh" => "/refresh?probe=1".to_string(),
            "probe" => "/status?probe=1".to_string(),
            "exit" => format!("/exit?country={}", if arg.is_empty() { "auto" } else { arg }),
            _ => "/status".to_string(),
        };
        let json = tor_ctrl_request(&path);
        CString::new(json).map(|c| c.into_raw()).unwrap_or(std::ptr::null_mut())
    }))
    .unwrap_or(std::ptr::null_mut())
}

// ==============================================================================
// Lossless Media Upload Metadata Stripper (JPEG, PNG, WebP, MP4/MOV/MKV/Audio)
// ==============================================================================
fn sanitized_dir() -> PathBuf {
    let d = config_dir().join("sanitized");
    ensure_private_dir(&d);
    if let Ok(entries) = fs::read_dir(&d) {
        let now = SystemTime::now();
        for e in entries.flatten() {
            if let Ok(meta) = e.metadata() {
                if let Ok(m) = meta.modified() {
                    if now.duration_since(m).unwrap_or_default() > Duration::from_secs(3600) {
                        let _ = fs::remove_file(e.path());
                    }
                }
            }
        }
    }
    d
}

fn strip_jpeg_bytes(data: &[u8]) -> Option<Vec<u8>> {
    if data.len() < 4 || data[0] != 0xFF || data[1] != 0xD8 {
        return None;
    }
    let mut out = Vec::with_capacity(data.len());
    out.extend_from_slice(&[0xFF, 0xD8]);
    let mut i = 2;
    while i + 1 < data.len() {
        if data[i] != 0xFF {
            return None;
        }
        while i < data.len() && data[i] == 0xFF {
            i += 1;
        }
        if i >= data.len() {
            break;
        }
        let marker = data[i];
        i += 1;
        if marker == 0xD9 {
            out.extend_from_slice(&[0xFF, 0xD9]);
            break;
        }
        if marker == 0x00 || (0xD0..=0xD7).contains(&marker) || marker == 0x01 {
            out.extend_from_slice(&[0xFF, marker]);
            continue;
        }
        if marker == 0xDA {
            out.extend_from_slice(&[0xFF, 0xDA]);
            out.extend_from_slice(&data[i..]);
            break;
        }
        if i + 2 > data.len() {
            break;
        }
        let seg_len = u16::from_be_bytes([data[i], data[i + 1]]) as usize;
        if seg_len < 2 || i + seg_len > data.len() {
            break;
        }
        let is_metadata = (0xE1..=0xEF).contains(&marker) || marker == 0xFE;
        if !is_metadata {
            out.extend_from_slice(&[0xFF, marker]);
            out.extend_from_slice(&data[i..i + seg_len]);
        }
        i += seg_len;
    }
    Some(out)
}

fn strip_png_bytes(data: &[u8]) -> Option<Vec<u8>> {
    const SIG: &[u8] = &[137, 80, 78, 71, 13, 10, 26, 10];
    if !data.starts_with(SIG) {
        return None;
    }
    let mut out = Vec::with_capacity(data.len());
    out.extend_from_slice(SIG);
    let mut i = 8;
    while i + 12 <= data.len() {
        let len = u32::from_be_bytes([data[i], data[i + 1], data[i + 2], data[i + 3]]) as usize;
        let ctype = &data[i + 4..i + 8];
        let total = 12 + len;
        if i + total > data.len() {
            break;
        }
        let keep = matches!(ctype, b"IHDR" | b"PLTE" | b"IDAT" | b"IEND" | b"tRNS" | b"gAMA" | b"cHRM" | b"sRGB" | b"acTL" | b"fcTL" | b"fdAT");
        if keep {
            out.extend_from_slice(&data[i..i + total]);
        }
        i += total;
        if ctype == b"IEND" {
            break;
        }
    }
    Some(out)
}

fn strip_webp_bytes(data: &[u8]) -> Option<Vec<u8>> {
    if data.len() < 12 || &data[0..4] != b"RIFF" || &data[8..12] != b"WEBP" {
        return None;
    }
    let mut chunks = Vec::with_capacity(data.len());
    let mut i = 12;
    while i + 8 <= data.len() {
        let tag = &data[i..i + 4];
        let size = u32::from_le_bytes([data[i + 4], data[i + 5], data[i + 6], data[i + 7]]) as usize;
        let padded = size + (size & 1);
        let total = 8 + padded;
        if i + total > data.len() {
            break;
        }
        if tag != b"EXIF" && tag != b"XMP " {
            chunks.extend_from_slice(&data[i..i + total]);
        }
        i += total;
    }
    let riff_size = (4 + chunks.len()) as u32;
    let mut out = Vec::with_capacity(12 + chunks.len());
    out.extend_from_slice(b"RIFF");
    out.extend_from_slice(&riff_size.to_le_bytes());
    out.extend_from_slice(b"WEBP");
    out.extend_from_slice(&chunks);
    Some(out)
}

#[no_mangle]
pub extern "C" fn nyx_strip_file_metadata(path_ptr: *const c_char) -> *mut c_char {
    catch_unwind(AssertUnwindSafe(|| {
        if path_ptr.is_null() || !get_flag_internal("strip_upload_metadata") {
            return std::ptr::null_mut();
        }
        let in_path = PathBuf::from(unsafe { CStr::from_ptr(path_ptr) }.to_string_lossy().into_owned());
        if !in_path.is_file() {
            return std::ptr::null_mut();
        }
        let ext = in_path.extension().and_then(|e| e.to_str()).map(|s| s.to_ascii_lowercase()).unwrap_or_default();

        let is_img = matches!(ext.as_str(), "jpg" | "jpeg" | "png" | "webp");
        let is_av = matches!(ext.as_str(), "mp4" | "m4v" | "mov" | "mkv" | "webm" | "avi" | "mp3" | "m4a" | "ogg" | "opus" | "flac" | "wav");
        if !is_img && !is_av {
            return std::ptr::null_mut();
        }

        let ts = SystemTime::now().duration_since(UNIX_EPOCH).unwrap_or_default().as_nanos();
        let fname = in_path.file_name().and_then(|f| f.to_str()).unwrap_or("upload");
        let out_path = sanitized_dir().join(format!("{ts}_{fname}"));

        if is_img {
            let Ok(bytes) = fs::read(&in_path) else { return std::ptr::null_mut(); };
            let cleaned = match ext.as_str() {
                "jpg" | "jpeg" => strip_jpeg_bytes(&bytes),
                "png" => strip_png_bytes(&bytes),
                "webp" => strip_webp_bytes(&bytes),
                _ => None,
            };
            if let Some(clean_bytes) = cleaned {
                if fs::write(&out_path, clean_bytes).is_ok() {
                    let _ = fs::set_permissions(&out_path, fs::Permissions::from_mode(0o600));
                    return CString::new(out_path.to_string_lossy().as_ref()).map(|c| c.into_raw()).unwrap_or(std::ptr::null_mut());
                }
            }
            return std::ptr::null_mut();
        }

        let ok = Command::new("ffmpeg")
            .args(["-y", "-loglevel", "error", "-i"])
            .arg(&in_path)
            .args(["-map_metadata", "-1", "-fflags", "+bitexact", "-c", "copy"])
            .arg(&out_path)
            .stdin(Stdio::null())
            .stdout(Stdio::null())
            .stderr(Stdio::null())
            .status()
            .map(|s| s.success())
            .unwrap_or(false);

        if ok && out_path.exists() {
            let _ = fs::set_permissions(&out_path, fs::Permissions::from_mode(0o600));
            return CString::new(out_path.to_string_lossy().as_ref()).map(|c| c.into_raw()).unwrap_or(std::ptr::null_mut());
        }
        std::ptr::null_mut()
    }))
    .unwrap_or(std::ptr::null_mut())
}
