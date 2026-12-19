# Nyx Browser

> [!WARNING]
> Nyx browser is not audited. Please rely on the official Tor browser for sensitive work until it is. Thank you.

**Nyx** is an activist-grade, Big-Tech-free privacy and security fork of `ungoogled-chromium` (`159` on Linux/Windows, `158` on Android), designed to combine **Vanadium**-grade exploit hardening, **Tor Browser**-grade isolation and anti-fingerprinting, and **Brave**-grade daily usability — with zero Google services, zero telemetry, and encrypted peer-to-peer sync.

Licensed under **`GPL-2.0-only`** (see [`LICENSE`](LICENSE) and [`THIRD_PARTY_NOTICES.md`](THIRD_PARTY_NOTICES.md)).

---

## Core Architecture & Security Boundaries

- **Zero Telemetry & Zero Google Services:** Built on `ungoogled-chromium` with Google endpoints, crash uploads, Safe Browsing pings, variations, and Web Store access blocked by default (`nyx://flags#nyx-enable-webstore`).
- **Incognito-Only Fail-Closed Tor (`arti-client`):** Embedded Rust `arti` (`rustls` + static SQLite) SOCKS5/control proxy (`127.0.0.1:19150` / `19151`) active strictly in Incognito windows, with an address-bar circuit viewer, exit-country selector, and one-click circuit refresh.
- **Brave Shields Full Engine (`v0.8.6` MV2):** Embedded `adblock-rust` WASM engine filtering trackers, ads, and popunders live (with MV2 restored).
- **Vanadium Hardening:** Per-site JIT blocking (`JAVASCRIPT_JIT`), strict Site Isolation, disabled WebRTC non-proxied UDP, default-denied hardware sensors/WebUSB/WebSerial/WebHID, and HTTPS-Only Mode.
- **Anti-Fingerprinting & Isolation:** Cross-origin cache/HSTS/`window.name` partitioning, `Sec-GPC: 1`, `TZ=UTC` launch wrapper, and tracking query-parameter stripping (with cryptographic CDN signature preservation for signed media streams).
- **Lossless Upload Metadata Stripping:** Strips EXIF, GPS, and container metadata from uploaded images/media in `FileSelectHelper` before files leave your device.
- **Encrypted P2P Sync (`iroh` 1.7):** Serverless end-to-end encrypted bookmark/settings/pin sync using `NYX1_...` pairing codes — no account, no cloud server.
- **Local `.kdbx` Vault (`keepass-rs`):** Local KeePass v4 encrypted password vault plus optional external password manager support.
- **Self-Hosted Defaults:** SearXNG (`https://search.faresfares.org`) alongside DuckDuckGo, Brave Search, and Startpage; LibreTranslate (`https://translate.faresfares.org`).
- **Usability:** Vertical tabs, Global Media Controls, optional SponsorBlock toggle, and a responsive monochrome Zinc/Obsidian Light & Dark UI (+ Always-Dark Purple Incognito).

---

## Platform Status

| Platform | Target | Status |
| :--- | :--- | :--- |
| **Linux (`x86_64`)** | `.rpm` & `.AppImage` | Released under GitHub Releases (`v159.0.8154.58`) |
| **Windows (`x64`)** | NSIS `.exe` Installer | Automated via `.github/workflows/build-windows.yml` |
| **Android (`arm64-v8a`)** | `.apk` (`org.nyx.browser` & `org.nyx.browser.dev`) | Active bring-up (see [`android/NYX_ANDROID_SPEC.md`](android/NYX_ANDROID_SPEC.md)) |

### Quick Install (Fedora / RPM)
```bash
sudo dnf install -y ./nyx-browser-*.rpm
nyx-browser
```

### Quick Run (AppImage)
```bash
chmod +x ./Nyx-*-x86_64.AppImage
./Nyx-*-x86_64.AppImage
```

---

## Credits & Upstream Projects

Nyx stands on the shoulders of the open-source privacy, security, and Chromium communities:

### Base & Browser Inspirations
- **[ungoogled-chromium](https://github.com/ungoogled-software/ungoogled-chromium)** (`ungoogled-chromium-portablelinux`, `ungoogled-chromium-windows`, `ungoogled-chromium-android`) — BSD-3-Clause. Provides the de-Googled Chromium base, domain substitution, and telemetry removal.
- **[Vanadium](https://github.com/GrapheneOS/Vanadium)** (GrapheneOS) — BSD-3-Clause / MIT. Inspiration for exploit hardening, per-site JIT controls, and strict renderer/permission isolation.
- **[Tor Browser](https://www.torproject.org/) & [Arti](https://gitlab.torproject.org/tpo/core/arti)** (The Tor Project) — BSD-3-Clause / MIT / Apache-2.0. Inspiration for Incognito-only Tor circuit UX, exit-node country switching, and cross-site isolation baselines, powered by Arti (`arti-client`).
- **[Brave Browser](https://github.com/brave/brave-browser)** (`brave-core`) — MPL-2.0. Inspiration for daily UX smoothness, vertical tabs, farbling concepts, media playback ergonomics.
- **[LibreWolf](https://librewolf.net/)** — MPL-2.0. Inspiration for out-of-the-box privacy defaults (3rd-party cookie blocking, WebRTC IP-leak protection, disabled prefetching/hyperlinks auditing).

### Bundled / Optional Extensions (Loaded Out-of-Process)
- **[Brave Shields Full Engine](https://github.com/ksa402/brave-shields-full-engine)** by `ksa402` (`v0.8.6`) — MPL-2.0. Live `adblock-rust` WASM filtering engine.
- **[SponsorBlock](https://github.com/ajayyy/SponsorBlock)** by `ajayyy` (`v6.1.7`) — LGPL-3.0-only. Optional community-driven YouTube sponsor segment skipping.
- **[NoScript](https://github.com/hackademix/noscript)** by Giorgio Maone / `hackademix` — GPL-2.0-or-later. Strict Incognito-only active script/XSS enforcement.

### Core Rust Libraries & Self-Hosted Services
- **[iroh](https://github.com/n0-computer/iroh)** (`1.7.0`) — MIT / Apache-2.0. Serverless QUIC peer-to-peer encrypted state sync.
- **[keepass-rs](https://github.com/sseemayer/keepass-rs)** (`0.18.9`) — MIT. KeePass `.kdbx` v4 database support.
- **[adblock-rust](https://github.com/brave/adblock-rust)** (`0.13.7`) — MPL-2.0.
- **[SearXNG](https://github.com/searxng/searxng)** & **[LibreTranslate](https://github.com/LibreTranslate/LibreTranslate)** — AGPL-3.0. Self-hosted private search and translation backends.
