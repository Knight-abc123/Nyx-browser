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
    base_client: Arc<TorClient<arti_client::PreferredRuntime>>,
    active_client: RwLock<Arc<TorClient<arti_client::PreferredRuntime>>>,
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
        .or_else(|| std::env::var_os("HOME").map(|h| PathBuf::from(h).join(".config")))
        .unwrap_or_else(|| PathBuf::from("/tmp"))
        .join("nyx-browser");
    let state = base.join("arti-state");
    let cache = base.join("arti-cache");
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
    if sock.read_exact(&mut methods).await.is_err() || sock.write_all(&[0x05, 0x00]).await.is_err() {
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

    let client = match state.active_client.read() {
        Ok(g) => Arc::clone(&g),
        Err(_) => return,
    };
    let prefs = current_prefs(&state);

    match client.connect_with_prefs((host.as_str(), port), &prefs).await {
        Ok(stream) => {
            if sock.write_all(&[0x05, 0x00, 0x00, 0x01, 0, 0, 0, 0, 0, 0]).await.is_err() {
                return;
            }
            let mut tor_compat = FutCompat(stream);
            let _ = tokio::io::copy_bidirectional(&mut sock, &mut tor_compat).await;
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
        let fresh = Arc::new(state.base_client.isolated_client());
        if let Ok(mut g) = state.active_client.write() { *g = fresh; }
        state.circuit_epoch.fetch_add(1, Ordering::Relaxed);
        if let Ok(mut g) = state.last_exit_ip.write() { *g = "Refreshing...".to_string(); }
        if path.contains("probe=1") { let _ = probe_exit_ip_over_tor(&state).await; }
    } else if let Some(rest) = path.strip_prefix("/exit?country=") {
        let code = rest.trim().to_ascii_uppercase();
        if let Ok(mut g) = state.exit_country.write() {
            *g = if code == "AUTO" || code.is_empty() { None } else { Some(code) };
        }
        let fresh = Arc::new(state.base_client.isolated_client());
        if let Ok(mut g) = state.active_client.write() { *g = fresh; }
        state.circuit_epoch.fetch_add(1, Ordering::Relaxed);
        if let Ok(mut g) = state.last_exit_ip.write() { *g = "Pending new exit...".to_string(); }
    } else if path.contains("probe=1") {
        let _ = probe_exit_ip_over_tor(&state).await;
    }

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
    let client: Arc<TorClient<arti_client::PreferredRuntime>> = Arc::new(raw_client);

    let boot_client = Arc::clone(&client);
    tokio::spawn(async move {
        let _ = boot_client.bootstrap().await;
    });

    let state = Arc::new(SharedTorState {
        base_client: Arc::clone(&client),
        active_client: RwLock::new(client),
        exit_country: RwLock::new(None),
        circuit_epoch: AtomicU64::new(1),
        last_exit_ip: RwLock::new("Not probed".to_string()),
    });

    let socks_listener = TcpListener::bind("127.0.0.1:9150").await.expect("bind 127.0.0.1:9150");
    let ctrl_listener = TcpListener::bind("127.0.0.1:9151").await.expect("bind 127.0.0.1:9151");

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
