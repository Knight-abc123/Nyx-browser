# Nyx Browser Android Spec (`org.nyx.browser` & `org.nyx.browser.dev`)

## Build Flavors
- **Stable:** `applicationId = "org.nyx.browser"`, app name `Nyx`
- **Dev:** `applicationId = "org.nyx.browser.dev"`, app name `Nyx Dev`, side-by-side installable.
  - Fetches `docs/updates.json` (self-hosted or GitHub raw — zero Play/Google endpoints) once per launch when `nyx.dev_update_alerts` is ON and shows an in-browser infobar/badge listing outdated packages (`chromium`, `brave-shields-full-engine`, `sponsorblock`, `arti-client`, `iroh`, `keepass`, `ureq`).

## Requirements from Brave (cleanly separated/adapted; MPL-2.0 note)
1. **Picture-in-Picture for all media:** Enable `android:supportsPictureInPicture="true"`, patch `VideoPictureInPictureController` / `MediaSessionImpl` so PiP triggers on any active `<video>` regardless of site opt-in.
2. **Background playback:** Add `nyx.background_play_enabled` toggle bypassing `WebContentsImpl::WasHidden` pause for audio/video while keeping foreground media notification + AudioFocus active.
3. **UnifiedPush notifications:** Optional `nyx.unifiedpush_enabled` toggle using `org.unifiedpush.android.connector` (`BroadcastReceiver` for `NEW_ENDPOINT` / `MESSAGE` / `UNREGISTERED`) as a drop-in FCM replacement.
4. **P2P Sync (`iroh 1.7`):** Reuse `rust/nyx_core/src/p2p_sync.rs` compiled via `cargo-ndk` (`aarch64-linux-android`) into `jniLibs/arm64-v8a/libnyx_core.so` (compatible with Linux `NYX1_...` pairing codes).
5. **Tor mode (Incognito-only, fail-closed):** Run `arti-client` **in-process** inside `libnyx_core.so` on a Tokio thread (Android 10+ W^X forbids executing external binaries from writable app data dirs), binding `127.0.0.1:19150` (SOCKS5) and `127.0.0.1:19151` (control), with exit-country/new-circuit chip in the Incognito omnibox.
6. **Material You (UI + App Icon):** Gate `DynamicColors.applyToActivitiesIfAvailable()` on `nyx.material_you_enabled` (Appearance) and provide `<adaptive-icon>` with `<monochrome android:drawable="@drawable/ic_launcher_monochrome"/>` for Android 13+ themed icons.

## Requirements from Vanadium (`BSD-3-Clause`)
- `hardened_malloc` / Scudo + arm64 MTE readiness where supported
- Strict Site Isolation (`--site-per-process`)
- Per-site JIT toggle (default blocked for untrusted sites; whitelisted for YouTube/extensions)
- Default-deny WebUSB, WebSerial, WebHID, WebNFC, Sensors, Geolocation, Camera, Mic
- HTTPS-Only mode, `Sec-GPC: 1`, WebRTC non-proxied UDP disabled
- `nyx_strip_tracking_params` (with signed CDN / `googlevideo.com` bypass)
- Cross-origin `MemoryCache` / HTTP cache / HSTS / `window.name` / Referrer partitioning
