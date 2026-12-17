# Nyx-browser Cybersecurity Audit & Verification Standard

## 1. Zero Backdoors & Zero Silent Network Calls
- Zero telemetry, metrics, crash reporting, UMA, SafeBrowsing pings, or Google endpoints.
- All third-party/self-hosted endpoints (`search.faresfares.org`, `translate.faresfares.org`) are transparent, configurable, and inactive until invoked by user action.
- Chrome Web Store disabled by default; extensions restricted to local files unless explicitly unlocked via `nyx://flags#nyx-enable-webstore`.

## 2. Memory, Process & FFI Safety
- `libnyx_core.so`: pure Rust with `catch_unwind` across all `extern "C"` boundaries, zero shell-outs (`ureq` + `rustls` over TLS instead of `curl`), and `cargo audit` CVE checks.
- Strict `'self'` Content Security Policy on all privileged WebUI pages (zero `'unsafe-inline'`).

## 3. Vanadium Exploit Mitigations
- Full Site Isolation (`SitePerProcess`), strict ORB/CORB, `JAVASCRIPT_JIT = BLOCK` default in Security mode.
- Hardware/sensor attack surfaces (`WebUSB`, `WebBluetooth`, `WebSerial`, `WebHID`, `Sensors`, `WebGPU`) blocked by default.

## 4. Tor (`arti`) & Leak Prevention
- Strict `0700` permissions on `arti` state/cache (never `--disable-fs-permission-checks`).
- Incognito-only Tor proxy + `.onion` gate (OFF by default); non-proxied WebRTC UDP, DNS prefetch, and QUIC disabled; fail-closed if Tor is unreachable.

## 5. Final Adversarial Test Battery
- `privacytests.org` automated suite (Standard + Incognito)
- `tcpdump` / `ss` zero-leak network audit (startup, clearnet, Tor fail-closed, DNS/UDP/WebRTC)
- BrowserLeaks & CreepJS fingerprint/entropy audit
- `cargo audit` dependency vulnerability scan
