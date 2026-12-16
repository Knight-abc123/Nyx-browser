# Nyx-browser Master Engineering Checklist

## Milestone 1: Clean Base Engine & Git Baseline
- [ ] `ungoogled-chromium` 159.0.8154.58-2 Linux x86_64 (`VA-API`, `lld`, SearXNG default)
- [ ] Git `baseline` snapshot inside `upstream/portablelinux/build/src`

## Milestone 2: Monochrome Design System, Icons & Framing
- [ ] Search lock: **SearXNG, DuckDuckGo, Brave, Startpage** only (no Bing/Google)
- [ ] Zero Chrome/Chromium/Google logos, strings, `9oo91e.qjz9zk`, or cartoon avatars (12+ unique monochrome geometric badges + Profile Customizer)
- [ ] Pure monochrome `ui/color` + `cr_shared_vars` (zero Google Blue) + transparent alpha-mask **Home** & **Gear** favicons + taskbar title **"Nyx"**
- [ ] Brave-style **Left Vertical Tabs** + rounded corners everywhere (no Aura corner glitches) + responsive 260px->4K + `nyx://` alias

## Milestone 3: Nyx WebUI & Proper Settings Placement
- [ ] First-run priority Onboarding (`nyx://newtab` overlay, non-clipping, warning guards) + Home Screen (prominent search, `+` pins, solid opaque modals, Bookmarks sidebar synced with `BookmarkModel`)
- [ ] Always-Dark Purple Private Mode + native `settings-toggle-button` controls cleanly placed in **Privacy**, **Search**, **Autofill**, **Languages**, and **Appearance** (and Settings Search crash fixed)

## Milestone 4: Hardening, Rust Core & Feature Parity
- [ ] `libnyx_core.so`: pre-warmed `adblock-rust` + Search AI-Blocker + tracking param stripper + `.kdbx` KeePass4 vault + auto-updating filter lists
- [ ] Embedded `arti` Tor proxy in Private Mode + `.onion` gate (OFF by default)
- [ ] Local-only extensions by default (`nyx://flags#nyx-enable-webstore`), MV2 restored, GitHub-verified **uBlock Origin** & **SponsorBlock**, YouTube settings, PWAs
- [ ] Brave-style Translate (`https://translate.faresfares.org`), MP4 downloader + Playlist, Vanadium+Tor Blink hardening & **`privacytests.org`** audit

## Milestone 5: Android APK (`nyx-builder`, Material You, UnifiedPush, Keep-Alive, `nyx-dev.apk`), Windows & P2P `iroh` Sync
