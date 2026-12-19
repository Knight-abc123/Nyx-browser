use chacha20poly1305::aead::{Aead, KeyInit};
use chacha20poly1305::{ChaCha20Poly1305, Key, Nonce};
use iroh::endpoint::presets;
use iroh::{Endpoint, EndpointId, SecretKey};
use serde::{Deserialize, Serialize};
use std::collections::HashSet;
use std::fs;
use std::path::PathBuf;
use std::sync::{Mutex, OnceLock, RwLock};
use tokio::runtime::Runtime;

const SYNC_ALPN: &[u8] = b"nyx-sync/1";
const B64U: &[u8; 64] = b"ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789-_";

fn b64u_encode(data: &[u8]) -> String {
    let mut out = String::with_capacity((data.len() * 4 + 2) / 3);
    let mut i = 0;
    while i < data.len() {
        let b0 = data[i] as u32;
        let b1 = if i + 1 < data.len() { data[i + 1] as u32 } else { 0 };
        let b2 = if i + 2 < data.len() { data[i + 2] as u32 } else { 0 };
        let triple = (b0 << 16) | (b1 << 8) | b2;
        out.push(B64U[((triple >> 18) & 0x3f) as usize] as char);
        out.push(B64U[((triple >> 12) & 0x3f) as usize] as char);
        if i + 1 < data.len() {
            out.push(B64U[((triple >> 6) & 0x3f) as usize] as char);
        }
        if i + 2 < data.len() {
            out.push(B64U[(triple & 0x3f) as usize] as char);
        }
        i += 3;
    }
    out
}

fn b64u_decode(s: &str) -> Option<Vec<u8>> {
    let mut vals = Vec::with_capacity(s.len());
    for b in s.bytes() {
        let v = match b {
            b'A'..=b'Z' => b - b'A',
            b'a'..=b'z' => b - b'a' + 26,
            b'0'..=b'9' => b - b'0' + 52,
            b'-' => 62,
            b'_' => 63,
            b'=' => continue,
            _ => return None,
        };
        vals.push(v);
    }
    let mut out = Vec::with_capacity((vals.len() * 3) / 4);
    let mut i = 0;
    while i + 1 < vals.len() {
        let a = vals[i] as u32;
        let b = vals[i + 1] as u32;
        out.push(((a << 2) | (b >> 4)) as u8);
        if i + 2 < vals.len() {
            let c = vals[i + 2] as u32;
            out.push((((b & 0xf) << 4) | (c >> 2)) as u8);
            if i + 3 < vals.len() {
                let d = vals[i + 3] as u32;
                out.push((((c & 0x3) << 6) | d) as u8);
            }
        }
        i += 4;
    }
    Some(out)
}

fn format_compact_code(id: &EndpointId, psk_hex: &str) -> String {
    if let Ok(psk_bytes) = hex::decode(psk_hex) {
        if psk_bytes.len() == 32 {
            let mut raw = [0u8; 64];
            raw[..32].copy_from_slice(id.as_bytes());
            raw[32..].copy_from_slice(&psk_bytes);
            return format!("NYX1_{}", b64u_encode(&raw));
        }
    }
    format!("{}@{}", id, psk_hex)
}

fn parse_sync_code(code: &str) -> Result<(EndpointId, String), String> {
    let trimmed = code.trim();
    if trimmed.is_empty() {
        return Err("Sync ID cannot be empty".to_string());
    }
    if let Some(rest) = trimmed.strip_prefix("NYX1_") {
        let bytes = b64u_decode(rest).ok_or_else(|| "Invalid NYX1 code".to_string())?;
        if bytes.len() != 64 {
            return Err("Invalid NYX1 code length".to_string());
        }
        let mut id_arr = [0u8; 32];
        id_arr.copy_from_slice(&bytes[..32]);
        let peer_id = EndpointId::from_bytes(&id_arr).map_err(|_| "Invalid EndpointId bytes".to_string())?;
        let psk_hex = hex::encode(&bytes[32..]);
        return Ok((peer_id, psk_hex));
    }
    let Some((peer_str, psk_str)) = trimmed.split_once('@') else {
        return Err("Invalid sync code".to_string());
    };
    let peer_id: EndpointId = peer_str.parse().map_err(|_| "Invalid EndpointId".to_string())?;
    let psk_clean = psk_str.trim().to_ascii_lowercase();
    if hex::decode(&psk_clean).map(|b| b.len() != 32).unwrap_or(true) {
        return Err("Invalid 256-bit PSK".to_string());
    }
    Ok((peer_id, psk_clean))
}

#[derive(Serialize, Deserialize, Clone)]
pub struct SyncCategories {
    pub sync_everything: bool,
    pub history: bool,
    pub bookmarks: bool,
    pub reading_list: bool,
    pub open_tabs: bool,
    pub tab_groups: bool,
    pub addresses: bool,
    pub passwords: bool,
    pub settings: bool,
    pub apps: bool,
    pub extensions: bool,
    pub themes: bool,
}

impl Default for SyncCategories {
    fn default() -> Self {
        Self {
            sync_everything: true,
            history: true,
            bookmarks: true,
            reading_list: true,
            open_tabs: true,
            tab_groups: true,
            addresses: true,
            passwords: true,
            settings: true,
            apps: true,
            extensions: true,
            themes: true,
        }
    }
}

#[derive(Serialize, Deserialize, Clone, Default)]
pub struct SyncPayload {
    pub updated_at: u64,
    pub prefs: serde_json::Value,
    pub bookmarks: serde_json::Value,
    pub pins: serde_json::Value,
    #[serde(default)]
    pub history: serde_json::Value,
}

#[derive(Serialize, Deserialize, Clone)]
pub struct SyncStateFile {
    pub enabled: bool,
    #[serde(default)]
    pub left_chain: bool,
    pub chain_psk_hex: String,
    pub peers: Vec<String>,
    pub last_sync_ts: u64,
    pub last_status: String,
    #[serde(default)]
    pub categories: SyncCategories,
    #[serde(default)]
    pub payload: SyncPayload,
}

impl Default for SyncStateFile {
    fn default() -> Self {
        Self {
            enabled: false,
            left_chain: false,
            chain_psk_hex: String::new(),
            peers: Vec::new(),
            last_sync_ts: 0,
            last_status: "Initializing P2P Sync...".to_string(),
            categories: SyncCategories::default(),
            payload: SyncPayload::default(),
        }
    }
}

struct SyncRuntime {
    rt: Runtime,
    endpoint: Endpoint,
    my_id: EndpointId,
    my_id_str: String,
}

static SYNC_RT: OnceLock<SyncRuntime> = OnceLock::new();
static SYNC_STATE: OnceLock<RwLock<SyncStateFile>> = OnceLock::new();
static SYNC_IO_LOCK: Mutex<()> = Mutex::new(());

fn cfg_dir() -> PathBuf {
    let base = std::env::var_os("XDG_CONFIG_HOME")
        .map(PathBuf::from)
        .or_else(|| std::env::var_os("APPDATA").map(PathBuf::from))
        .or_else(|| std::env::var_os("LOCALAPPDATA").map(PathBuf::from))
        .or_else(|| std::env::var_os("HOME").map(|h| PathBuf::from(h).join(".config")))
        .unwrap_or_else(std::env::temp_dir);
    let dir = base.join("nyx-browser");
    let _ = fs::create_dir_all(&dir);
    dir
}

fn state_lock() -> &'static RwLock<SyncStateFile> {
    SYNC_STATE.get_or_init(|| {
        let p = cfg_dir().join("sync_chain.json");
        let loaded = fs::read_to_string(&p)
            .ok()
            .and_then(|s| serde_json::from_str::<SyncStateFile>(&s).ok())
            .unwrap_or_default();
        RwLock::new(loaded)
    })
}

fn save_state(st: &SyncStateFile) {
    let _g = SYNC_IO_LOCK.lock();
    let p = cfg_dir().join("sync_chain.json");
    if let Ok(txt) = serde_json::to_string_pretty(st) {
        let tmp = p.with_extension("tmp");
        if fs::write(&tmp, txt).is_ok() {
            let _ = fs::rename(&tmp, &p);
        }
    }
}

fn load_or_create_secret_key() -> SecretKey {
    let p = cfg_dir().join("sync_secret.key");
    if let Ok(bytes) = fs::read(&p) {
        if bytes.len() == 32 {
            let mut arr = [0u8; 32];
            arr.copy_from_slice(&bytes);
            return SecretKey::from_bytes(&arr);
        }
    }
    let mut raw = [0u8; 32];
    let _ = getrandom::fill(&mut raw);
    let sk = SecretKey::from_bytes(&raw);
    let _ = fs::write(&p, sk.to_bytes());
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let _ = fs::set_permissions(&p, fs::Permissions::from_mode(0o600));
    }
    sk
}

fn random_psk_hex() -> String {
    let mut raw = [0u8; 32];
    let _ = getrandom::fill(&mut raw);
    hex::encode(raw)
}

fn encrypt_payload(psk_hex: &str, data: &[u8]) -> Option<Vec<u8>> {
    let key_bytes = hex::decode(psk_hex).ok()?;
    if key_bytes.len() != 32 { return None; }
    let cipher = ChaCha20Poly1305::new(Key::from_slice(&key_bytes));
    let mut nonce_bytes = [0u8; 12];
    let _ = getrandom::fill(&mut nonce_bytes);
    let ct = cipher.encrypt(Nonce::from_slice(&nonce_bytes), data).ok()?;
    let mut out = Vec::with_capacity(12 + ct.len());
    out.extend_from_slice(&nonce_bytes);
    out.extend_from_slice(&ct);
    Some(out)
}

fn decrypt_payload(psk_hex: &str, frame: &[u8]) -> Option<Vec<u8>> {
    if frame.len() < 13 { return None; }
    let key_bytes = hex::decode(psk_hex).ok()?;
    if key_bytes.len() != 32 { return None; }
    let cipher = ChaCha20Poly1305::new(Key::from_slice(&key_bytes));
    cipher.decrypt(Nonce::from_slice(&frame[..12]), &frame[12..]).ok()
}

fn filter_payload(payload: &SyncPayload, cats: &SyncCategories) -> SyncPayload {
    SyncPayload {
        updated_at: payload.updated_at,
        prefs: if cats.sync_everything || cats.settings { payload.prefs.clone() } else { serde_json::Value::Null },
        bookmarks: if cats.sync_everything || cats.bookmarks { payload.bookmarks.clone() } else { serde_json::Value::Null },
        pins: if cats.sync_everything || cats.bookmarks { payload.pins.clone() } else { serde_json::Value::Null },
        history: if cats.sync_everything || cats.history { payload.history.clone() } else { serde_json::Value::Null },
    }
}

fn merge_url_array(local: &mut serde_json::Value, remote: &serde_json::Value) {
    let Some(r_arr) = remote.as_array() else { return; };
    if !local.is_array() {
        *local = serde_json::Value::Array(Vec::new());
    }
    let l_arr = local.as_array_mut().unwrap();
    let mut seen: HashSet<String> = l_arr
        .iter()
        .filter_map(|v| v.get("url").and_then(|u| u.as_str()).map(|s| s.to_string()))
        .collect();
    for item in r_arr {
        if let Some(u) = item.get("url").and_then(|x| x.as_str()) {
            if seen.insert(u.to_string()) {
                l_arr.push(item.clone());
            }
        }
    }
}

fn merge_payload(local: &mut SyncPayload, remote: SyncPayload, cats: &SyncCategories) {
    if cats.sync_everything || cats.bookmarks {
        merge_url_array(&mut local.bookmarks, &remote.bookmarks);
        if !remote.pins.is_null() && remote.updated_at >= local.updated_at {
            local.pins = remote.pins;
        }
    }
    if cats.sync_everything || cats.history {
        merge_url_array(&mut local.history, &remote.history);
    }
    if (cats.sync_everything || cats.settings) && !remote.prefs.is_null() && remote.updated_at >= local.updated_at {
        local.prefs = remote.prefs;
    }
    if remote.updated_at > local.updated_at {
        local.updated_at = remote.updated_at;
    }
}

fn now_secs() -> u64 {
    std::time::SystemTime::now()
        .duration_since(std::time::UNIX_EPOCH)
        .map(|d| d.as_secs())
        .unwrap_or(0)
}

fn ensure_runtime() -> Option<&'static SyncRuntime> {
    if let Some(rt) = SYNC_RT.get() {
        return Some(rt);
    }
    let rt = tokio::runtime::Builder::new_multi_thread()
        .worker_threads(2)
        .enable_all()
        .build()
        .ok()?;

    let sk = load_or_create_secret_key();
    let endpoint = rt.block_on(async {
        Endpoint::builder(presets::N0)
            .secret_key(sk)
            .alpns(vec![SYNC_ALPN.to_vec()])
            .bind()
            .await
            .ok()
    })?;

    let my_id = endpoint.id();
    let my_id_str = my_id.to_string();
    let accept_ep = endpoint.clone();
    rt.spawn(async move {
        while let Some(incoming) = accept_ep.accept().await {
            tokio::spawn(async move {
                let Ok(conn) = incoming.await else { return; };
                let Ok((mut send, mut recv)) = conn.accept_bi().await else { return; };
                let Ok(req_bytes) = recv.read_to_end(4 * 1024 * 1024).await else { return; };

                let (enabled, psk) = {
                    let g = state_lock().read().unwrap();
                    (g.enabled, g.chain_psk_hex.clone())
                };
                if !enabled || psk.len() != 64 {
                    return;
                }
                if let Some(plain) = decrypt_payload(&psk, &req_bytes) {
                    if let Ok(remote) = serde_json::from_slice::<SyncPayload>(&plain) {
                        let resp_plain = {
                            let remote_pid = conn.remote_id().to_string();
                            let mut g = state_lock().write().unwrap();
                            if !remote_pid.is_empty() && !g.peers.contains(&remote_pid) {
                                g.peers.push(remote_pid);
                            }
                            let cats = g.categories.clone();
                            merge_payload(&mut g.payload, remote, &cats);
                            g.last_sync_ts = now_secs();
                            g.last_status = "Synced encrypted P2P state (incoming)".to_string();
                            save_state(&g);
                            let out = filter_payload(&g.payload, &g.categories);
                            serde_json::to_vec(&out).unwrap_or_default()
                        };
                        if let Some(enc) = encrypt_payload(&psk, &resp_plain) {
                            let _ = send.write_all(&enc).await;
                            let _ = send.finish();
                            let _ = tokio::time::timeout(
                                std::time::Duration::from_secs(5),
                                send.stopped(),
                            ).await;
                        }
                    }
                }
            });
        }
    });

    let _ = SYNC_RT.set(SyncRuntime { rt, endpoint, my_id, my_id_str });
    SYNC_RT.get()
}

pub fn auto_init_on_launch() {
    let should_auto = {
        let g = state_lock().read().unwrap();
        !g.left_chain
    };
    if should_auto {
        let _ = generate_sync_code();
    }
}

pub fn generate_sync_code() -> String {
    let Some(sr) = ensure_runtime() else {
        return "ERROR:iroh_bind_failed".to_string();
    };
    let ep = sr.endpoint.clone();
    sr.rt.block_on(async {
        let _ = tokio::time::timeout(std::time::Duration::from_secs(3), ep.online()).await;
    });
    let mut g = state_lock().write().unwrap();
    g.enabled = true;
    g.left_chain = false;
    if g.chain_psk_hex.len() != 64 {
        g.chain_psk_hex = random_psk_hex();
    }
    g.last_status = "Listening for P2P peers".to_string();
    save_state(&g);
    format_compact_code(&sr.my_id, &g.chain_psk_hex)
}

pub fn pair_and_sync(code: &str) -> Result<String, String> {
    let (peer_id, psk_clean) = match parse_sync_code(code) {
        Ok(v) => v,
        Err(msg) => {
            let mut g = state_lock().write().unwrap();
            g.last_status = format!("Invalid Sync ID: {}", msg);
            save_state(&g);
            return Err(msg);
        }
    };
    let Some(sr) = ensure_runtime() else {
        return Err("iroh runtime init failed".to_string());
    };

    let peer_id_str = peer_id.to_string();
    if peer_id_str == sr.my_id_str {
        let mut g = state_lock().write().unwrap();
        g.last_status = "Error: Cannot sync this device with itself".to_string();
        save_state(&g);
        return Err("Cannot sync this device with itself".to_string());
    }

    let local_bytes = {
        let mut g = state_lock().write().unwrap();
        g.enabled = true;
        g.left_chain = false;
        g.chain_psk_hex = psk_clean.clone();
        if !g.peers.contains(&peer_id_str) {
            g.peers.push(peer_id_str.clone());
        }
        g.last_status = format!("Connecting to device {}...", &peer_id_str[..peer_id_str.len().min(10)]);
        save_state(&g);
        let filtered = filter_payload(&g.payload, &g.categories);
        serde_json::to_vec(&filtered).unwrap_or_default()
    };

    let enc_req = encrypt_payload(&psk_clean, &local_bytes)
        .ok_or_else(|| "Encryption error".to_string())?;
    let ep = sr.endpoint.clone();
    let res: Result<Vec<u8>, String> = sr.rt.block_on(async move {
        let fut = async {
            let conn = ep.connect(peer_id, SYNC_ALPN).await.map_err(|e| e.to_string())?;
            let (mut send, mut recv) = conn.open_bi().await.map_err(|e| e.to_string())?;
            send.write_all(&enc_req).await.map_err(|e| e.to_string())?;
            send.finish().map_err(|e| e.to_string())?;
            let resp = recv.read_to_end(4 * 1024 * 1024).await.map_err(|e| e.to_string())?;
            conn.close(0u32.into(), b"done");
            Ok::<Vec<u8>, String>(resp)
        };
        tokio::time::timeout(std::time::Duration::from_secs(12), fut)
            .await
            .map_err(|_| "Peer connect timeout".to_string())?
    });

    match res {
        Ok(resp_enc) => {
            if let Some(plain) = decrypt_payload(&psk_clean, &resp_enc) {
                if let Ok(remote) = serde_json::from_slice::<SyncPayload>(&plain) {
                    let mut g = state_lock().write().unwrap();
                    let cats = g.categories.clone();
                    merge_payload(&mut g.payload, remote, &cats);
                    g.last_sync_ts = now_secs();
                    g.last_status = "Synced encrypted P2P state".to_string();
                    save_state(&g);
                    return Ok("Synced".to_string());
                }
            }
            Err("AEAD verification failed".to_string())
        }
        Err(e) => {
            let mut g = state_lock().write().unwrap();
            g.last_status = format!("Peer saved (offline: {})", e);
            save_state(&g);
            Err(e)
        }
    }
}

pub fn push_local_payload(json_str: &str) -> bool {
    let Ok(val) = serde_json::from_str::<serde_json::Value>(json_str) else {
        return false;
    };
    let peers: Vec<String>;
    let psk: String;
    {
        let mut g = state_lock().write().unwrap();
        let cats = g.categories.clone();
        g.payload.updated_at = now_secs();
        if let Some(p) = val.get("prefs") {
            if cats.sync_everything || cats.settings { g.payload.prefs = p.clone(); }
        }
        if let Some(b) = val.get("bookmarks") {
            if cats.sync_everything || cats.bookmarks { merge_url_array(&mut g.payload.bookmarks, b); }
        }
        if let Some(pi) = val.get("pins") {
            if cats.sync_everything || cats.bookmarks { g.payload.pins = pi.clone(); }
        }
        if let Some(h) = val.get("history") {
            if cats.sync_everything || cats.history { merge_url_array(&mut g.payload.history, h); }
        }
        save_state(&g);
        if !g.enabled || g.peers.is_empty() {
            return true;
        }
        peers = g.peers.clone();
        psk = g.chain_psk_hex.clone();
    }
    for p in peers {
        let code = format!("{}@{}", p, psk);
        let _ = pair_and_sync(&code);
    }
    true
}

pub fn set_categories(json_str: &str) -> bool {
    let Ok(cats) = serde_json::from_str::<SyncCategories>(json_str) else {
        return false;
    };
    let mut g = state_lock().write().unwrap();
    g.categories = cats;
    save_state(&g);
    true
}

pub fn remove_peer(peer_id: &str) -> bool {
    let mut g = state_lock().write().unwrap();
    let before = g.peers.len();
    g.peers.retain(|p| p != peer_id);
    if g.peers.len() != before {
        g.last_status = format!("Removed device {} ({} paired)", &peer_id[..peer_id.len().min(10)], g.peers.len());
        save_state(&g);
        true
    } else {
        false
    }
}

pub fn leave_chain() -> bool {
    let mut g = state_lock().write().unwrap();
    g.enabled = false;
    g.left_chain = true;
    g.peers.clear();
    g.last_status = "Left Sync Chain".to_string();
    save_state(&g);
    true
}

pub fn delete_chain() -> bool {
    let _ = fs::remove_file(cfg_dir().join("sync_chain.json"));
    let _ = fs::remove_file(cfg_dir().join("sync_secret.key"));
    {
        let mut g = state_lock().write().unwrap();
        *g = SyncStateFile::default();
    }
    let _ = generate_sync_code();
    true
}

pub fn status_json() -> String {
    let should_auto = {
        let g = state_lock().read().unwrap();
        !g.left_chain && (!g.enabled || g.chain_psk_hex.len() != 64)
    };
    if should_auto {
        let _ = generate_sync_code();
    }
    let sr_opt = if state_lock().read().unwrap().enabled {
        ensure_runtime()
    } else {
        None
    };
    let g = state_lock().read().unwrap();
    let full_code = if g.enabled && sr_opt.is_some() && g.chain_psk_hex.len() == 64 {
        format_compact_code(&sr_opt.unwrap().my_id, &g.chain_psk_hex)
    } else {
        String::new()
    };
    serde_json::json!({
        "enabled": g.enabled,
        "endpoint_id": sr_opt.map(|s| s.my_id_str.as_str()).unwrap_or(""),
        "sync_code": full_code,
        "peers": g.peers,
        "last_sync_ts": g.last_sync_ts,
        "last_status": g.last_status,
        "categories": g.categories,
        "payload": g.payload
    })
    .to_string()
}
