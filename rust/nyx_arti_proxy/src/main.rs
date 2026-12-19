use tor_rtcompat::PreferredRuntime;
use arti_client::config::TorClientConfigBuilder;
use arti_client::{CountryCode, DataStream, StreamPrefs, TorClient};
use serde::Serialize;
use std::path::PathBuf;
use std::pin::Pin;
use std::sync::atomic::{AtomicU64, Ordering};
use std::sync::{Arc, RwLock};
use std::task::{Context, Poll};
use tokio::io::{AsyncRead, AsyncReadExt, AsyncWrite, AsyncWriteExt, ReadBuf};
use tokio::net::{TcpListener, TcpStream};

struct FutCompat<S>(S);

impl<S: futures::io::AsyncRead + Unpin> AsyncRead for FutCompat<S> {
    fn poll_read(
        mut self: Pin<&mut Self>,
        cx: &mut Context<'_>,
        buf: &mut ReadBuf<'_>,
    ) -> Poll<std::io::Result<()>> {
        let slice = buf.initialize_unfilled();
        match Pin::new(&mut self.0).poll_read(cx, slice) {
            Poll::Ready(Ok(n)) => {
                buf.advance(n);
                Poll::Ready(Ok(()))
            }
            Poll::Ready(Err(e)) => Poll::Ready(Err(e)),
            Poll::Pending => Poll::Pending,
        }
    }
}

impl<S: futures::io::AsyncWrite + Unpin> AsyncWrite for FutCompat<S> {
    fn poll_write(
        mut self: Pin<&mut Self>,
        cx: &mut Context<'_>,
        buf: &[u8],
    ) -> Poll<std::io::Result<usize>> {
        Pin::new(&mut self.0).poll_write(cx, buf)
    }

    fn poll_flush(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<std::io::Result<()>> {
        Pin::new(&mut self.0).poll_flush(cx)
    }

    fn poll_shutdown(mut self: Pin<&mut Self>, cx: &mut Context<'_>) -> Poll<std::io::Result<()>> {
        Pin::new(&mut self.0).poll_close(cx)
    }
}

struct SharedTorState {
    domain_clients: RwLock<std::collections::HashMap<String, Arc<TorClient<PreferredRuntime>>>>,
    epoch_tx: tokio::sync::watch::Sender<u64>,
    base_client: Arc<TorClient<PreferredRuntime>>,
    active_client: RwLock<Arc<TorClient<PreferredRuntime>>>,
    exit_country: RwLock<Option<String>>,
    circuit_epoch: AtomicU64,
    last_exit_ip: RwLock<String>,
}

#[derive(Serialize)]
struct StatusResponse {
    ready: bool,
    progress: u32,
    exit_country: String,
    circuit_epoch: u64,
    exit_ip: String,
    hops: Vec<String>,
}

fn state_dirs() -> (PathBuf, PathBuf) {
    let base = std::env::var_os("XDG_CONFIG_HOME")
        .map(PathBuf::from)
        .or_else(|| std::env::var_os("APPDATA").map(PathBuf::from))
        .or_else(|| std::env::var_os("LOCALAPPDATA").map(PathBuf::from))
        .or_else(|| std::env::var_os("HOME").map(|h| PathBuf::from(h).join(".config")))
        .unwrap_or_else(std::env::temp_dir)
        .join("nyx-browser");
    let state = base.join("arti-state-nyx");
    let cache = base.join("arti-cache-nyx");
    let _ = std::fs::create_dir_all(&state);
    let _ = std::fs::create_dir_all(&cache);
    #[cfg(unix)]
    {
        use std::os::unix::fs::PermissionsExt;
        let _ = std::fs::set_permissions(&base, std::fs::Permissions::from_mode(0o700));
        let _ = std::fs::set_permissions(&state, std::fs::Permissions::from_mode(0o700));
        let _ = std::fs::set_permissions(&cache, std::fs::Permissions::from_mode(0o700));
    }
    (state, cache)
}

fn current_prefs(state: &SharedTorState) -> StreamPrefs {
    let mut prefs = StreamPrefs::new();
    if let Ok(guard) = state.exit_country.read() {
        if let Some(ref cc_str) = *guard {
            if let Ok(cc) = cc_str.parse::<CountryCode>() {
                prefs.exit_country(cc);
            }
        }
    }
    prefs
}

async fn handle_socks(mut sock: TcpStream, state: Arc<SharedTorState>) {
    let mut hdr = [0u8; 2];
    if sock.read_exact(&mut hdr).await.is_err() || hdr[0] != 0x05 {
        return;
    }
    let mut methods = vec![0u8; hdr[1] as usize];
    if sock.read_exact(&mut methods).await.is_err() {
        return;
    }
    let mut isolation_user = String::new();
    if methods.contains(&0x02) {
        if sock.write_all(&[0x05, 0x02]).await.is_err() { return; }
        let mut ver_ulen = [0u8; 2];
        if sock.read_exact(&mut ver_ulen).await.is_err() || ver_ulen[0] != 0x01 { return; }
        let mut ubuf = vec![0u8; ver_ulen[1] as usize];
        if sock.read_exact(&mut ubuf).await.is_err() { return; }
        let mut plen = [0u8; 1];
        if sock.read_exact(&mut plen).await.is_err() { return; }
        let mut pbuf = vec![0u8; plen[0] as usize];
        if sock.read_exact(&mut pbuf).await.is_err() { return; }
        isolation_user = String::from_utf8_lossy(&ubuf).into_owned();
        if sock.write_all(&[0x01, 0x00]).await.is_err() { return; }
    } else if sock.write_all(&[0x05, 0x00]).await.is_err() {
        return;
    }

    let mut req = [0u8; 4];
    if sock.read_exact(&mut req).await.is_err() || req[0] != 0x05 {
        return;
    }
    if req[1] != 0x01 {
        let _ = sock.write_all(&[0x05, 0x07, 0x00, 0x01, 0, 0, 0, 0, 0, 0]).await;
        return;
    }

    let host = match req[3] {
        0x01 => {
            let mut ip = [0u8; 4];
            if sock.read_exact(&mut ip).await.is_err() { return; }
            std::net::Ipv4Addr::from(ip).to_string()
        }
        0x03 => {
            let mut len = [0u8; 1];
            if sock.read_exact(&mut len).await.is_err() { return; }
            let mut dom = vec![0u8; len[0] as usize];
            if sock.read_exact(&mut dom).await.is_err() { return; }
            String::from_utf8_lossy(&dom).into_owned()
        }
        0x04 => {
            let mut ip = [0u8; 16];
            if sock.read_exact(&mut ip).await.is_err() { return; }
            std::net::Ipv6Addr::from(ip).to_string()
        }
        _ => {
            let _ = sock.write_all(&[0x05, 0x08, 0x00, 0x01, 0, 0, 0, 0, 0, 0]).await;
            return;
        }
    };

    let mut port_bytes = [0u8; 2];
    if sock.read_exact(&mut port_bytes).await.is_err() {
        return;
    }
    let port = u16::from_be_bytes(port_bytes);

    // Wait up to 15s for initial arti bootstrap before failing early requests
    for _ in 0..75 {
        if state.base_client.bootstrap_status().ready_for_traffic() {
            break;
        }
        tokio::time::sleep(std::time::Duration::from_millis(200)).await;
    }

    // Tor Browser Stream Isolation: isolate circuit per first-party site (or destination host fallback)
    let iso_key = if !isolation_user.is_empty() {
        isolation_user
    } else {
        host.split(':').next().unwrap_or(&host).to_lowercase()
    };
    let client = {
        let mut dm = state.domain_clients.write().unwrap_or_else(|e| e.into_inner());
        dm.entry(iso_key).or_insert_with(|| state.base_client.isolated_client()).clone()
    };
    let prefs = current_prefs(&state);
    let had_country = state.exit_country.read().ok().and_then(|g| g.clone()).is_some();

    let mut stream_res = client.connect_with_prefs((host.as_str(), port), &prefs).await;
    // If a strict exit country (e.g. JP) has no reachable exit for this target,
    // fail over strictly within Tor (Auto exit) instead of deadlocking search.
    if stream_res.is_err() && had_country {
        let fallback_prefs = StreamPrefs::new();
        if let Ok(s) = state.base_client.connect_with_prefs((host.as_str(), port), &fallback_prefs).await {
            if let Ok(mut g) = state.exit_country.write() {
                *g = None;
            }
            stream_res = Ok(s);
        }
    }

    match stream_res {
        Ok(stream) => {
            if sock.write_all(&[0x05, 0x00, 0x00, 0x01, 0, 0, 0, 0, 0, 0]).await.is_err() {
                return;
            }
            let mut tor_compat = FutCompat(stream);
            let mut epoch_rx = state.epoch_tx.subscribe();
            let _ = epoch_rx.borrow_and_update();
            tokio::select! {
                _ = tokio::io::copy_bidirectional(&mut sock, &mut tor_compat) => {}
                _ = epoch_rx.changed() => {}
            }
        }
        Err(_) => {
            let _ = sock.write_all(&[0x05, 0x04, 0x00, 0x01, 0, 0, 0, 0, 0, 0]).await;
        }
    }
}

async fn probe_exit_ip_over_tor(state: &SharedTorState) -> String {
    let client = match state.active_client.read() {
        Ok(g) => Arc::clone(&g),
        Err(_) => return "Unavailable".to_string(),
    };
    let prefs = current_prefs(&state);
    let Ok(stream): Result<DataStream, _> = client.connect_with_prefs(("api.ipify.org", 80), &prefs).await else {
        return "Circuit Ready (bootstrapping/blocked)".to_string();
    };
    let mut compat = FutCompat(stream);
    let req = b"GET / HTTP/1.1\r\nHost: api.ipify.org\r\nConnection: close\r\nUser-Agent: Nyx/1.0\r\n\r\n";
    if compat.write_all(req).await.is_err() {
        return "Unavailable".to_string();
    }
    let _ = compat.flush().await;
    let mut resp = String::new();
    if compat.read_to_string(&mut resp).await.is_ok() {
        if let Some((_, body)) = resp.split_once("\r\n\r\n") {
            let ip = body.trim().to_string();
            if !ip.is_empty() && ip.len() < 64 {
                if let Ok(mut g) = state.last_exit_ip.write() {
                    *g = ip.clone();
                }
                return ip;
            }
        }
    }
    "Unknown".to_string()
}

fn build_status_json(state: &SharedTorState) -> String {
    let bs = state.base_client.bootstrap_status();
    let ready = bs.ready_for_traffic();
    let progress = (bs.as_frac() * 100.0).round() as u32;
    let cc = state.exit_country.read().ok().and_then(|g| g.clone()).unwrap_or_else(|| "auto".to_string());
    let epoch = state.circuit_epoch.load(Ordering::Relaxed);
    let exit_ip = state.last_exit_ip.read().map(|g| g.clone()).unwrap_or_else(|_| "Not probed".to_string());
    let exit_label = if cc == "auto" {
        format!("Exit Node (Auto) • {}", exit_ip)
    } else {
        format!("Exit Node ({}) • {}", cc, exit_ip)
    };
    serde_json::to_string(&StatusResponse {
        ready,
        progress,
        exit_country: cc,
        circuit_epoch: epoch,
        exit_ip,
        hops: vec![
            "This Browser (Nyx)".to_string(),
            "Entry Guard (Encrypted)".to_string(),
            "Middle Relay (Encrypted)".to_string(),
            exit_label,
        ],
    })
    .unwrap_or_else(|_| "{}".to_string())
}

async fn handle_control(mut sock: TcpStream, state: Arc<SharedTorState>) {
    let mut buf = [0u8; 2048];
    let Ok(n) = sock.read(&mut buf).await else { return; };
    let req = String::from_utf8_lossy(&buf[..n]);
    let path = req.lines().next().unwrap_or("").split_whitespace().nth(1).unwrap_or("/status");

    if path.starts_with("/refresh") {
        let fresh = state.base_client.isolated_client();
        if let Ok(mut g) = state.active_client.write() { *g = fresh; }
        let next_ep = state.circuit_epoch.fetch_add(1, Ordering::Relaxed) + 1;
        let _ = state.epoch_tx.send(next_ep);
        if let Ok(mut g) = state.last_exit_ip.write() { *g = "Refreshing...".to_string(); }
        if path.contains("probe=1") { let _ = tokio::time::timeout(std::time::Duration::from_secs(8), probe_exit_ip_over_tor(&state)).await; }
    } else if let Some(rest) = path.strip_prefix("/exit?country=") {
        let raw_code = rest.split('&').next().unwrap_or("").trim().to_ascii_uppercase();
        let valid_cc = raw_code.len() == 2
            && raw_code.chars().all(|c| c.is_ascii_alphabetic())
            && raw_code.parse::<CountryCode>().is_ok();
        if let Ok(mut g) = state.exit_country.write() {
            *g = if raw_code == "AUTO" || raw_code.is_empty() || !valid_cc { None } else { Some(raw_code) };
        }
        let fresh = state.base_client.isolated_client();
        if let Ok(mut g) = state.active_client.write() { *g = fresh; }
        let next_ep = state.circuit_epoch.fetch_add(1, Ordering::Relaxed) + 1;
        let _ = state.epoch_tx.send(next_ep);
        if let Ok(mut g) = state.last_exit_ip.write() { *g = "Probing new exit...".to_string(); }
        if path.contains("probe=1") { let _ = tokio::time::timeout(std::time::Duration::from_secs(8), probe_exit_ip_over_tor(&state)).await; }
    } else if path.contains("probe=1") { let _ = tokio::time::timeout(std::time::Duration::from_secs(8), probe_exit_ip_over_tor(&state)).await; }

    let json = build_status_json(&state);
    let http = format!(
        "HTTP/1.1 200 OK\r\nContent-Type: application/json\r\nContent-Length: {}\r\nConnection: close\r\n\r\n{}",
        json.len(),
        json
    );
    let _ = sock.write_all(http.as_bytes()).await;
}

#[tokio::main]
async fn main() {
    let (state_dir, cache_dir) = state_dirs();
    let cfg = TorClientConfigBuilder::from_directories(state_dir, cache_dir)
        .build()
        .expect("tor config");
    let raw_client = TorClient::builder()
        .config(cfg)
        .create_unbootstrapped()
        .expect("tor client");
    let client: Arc<TorClient<PreferredRuntime>> = raw_client;

    let boot_client = Arc::clone(&client);
    tokio::spawn(async move {
        let _ = boot_client.bootstrap().await;
    });

    let (epoch_tx, _epoch_rx) = tokio::sync::watch::channel(1u64);
    let state = Arc::new(SharedTorState {
        epoch_tx,
        domain_clients: RwLock::new(std::collections::HashMap::new()),
        base_client: Arc::clone(&client),
        active_client: RwLock::new(client),
        exit_country: RwLock::new(None),
        circuit_epoch: AtomicU64::new(1),
        last_exit_ip: RwLock::new("Not probed".to_string()),
    });

    let mut socks_port: u16 = 19150;
    let args: Vec<String> = std::env::args().collect();
    for w in args.windows(2) {
        if w[0] == "-p" {
            if let Ok(p) = w[1].parse::<u16>() { socks_port = p; }
        }
    }
    let socks_addr = format!("127.0.0.1:{}", socks_port);
    let socks_listener = TcpListener::bind(&socks_addr).await.expect("bind socks port");
    let ctrl_listener = TcpListener::bind("127.0.0.1:19151").await.expect("bind 127.0.0.1:19151");

    let ctrl_state = Arc::clone(&state);
    tokio::spawn(async move {
        loop {
            if let Ok((sock, _)) = ctrl_listener.accept().await {
                tokio::spawn(handle_control(sock, Arc::clone(&ctrl_state)));
            }
        }
    });

    loop {
        if let Ok((sock, _)) = socks_listener.accept().await {
            tokio::spawn(handle_socks(sock, Arc::clone(&state)));
        }
    }
}
