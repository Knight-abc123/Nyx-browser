# Third-Party Licenses & Separation Notices

Nyx Browser's own C++ patches, Rust FFI bridge (`rust/nyx_core`, `rust/nyx_arti_proxy`), build scripts, and UI assets are licensed under **GNU General Public License v2.0 only (`GPL-2.0-only`)**.

The following third-party projects and standalone extensions are used or credited under their respective open-source licenses:

| Component | Upstream | License | Integration Boundary |
| :--- | :--- | :--- | :--- |
| Chromium / ungoogled-chromium | `ungoogled-software` | BSD-3-Clause | Base browser source tree |
| Vanadium patches/concepts | GrapheneOS | BSD-3-Clause / MIT | Adapted hardening & prefs |
| Arti (`arti-client`) | The Tor Project | MIT OR Apache-2.0 | Standalone `nyx-arti-proxy` binary |
| Iroh (`iroh`) | n0-computer | MIT OR Apache-2.0 | Standalone `libnyx_core` `cdylib` |
| keepass-rs (`keepass`) | sseemayer | MIT | Standalone `libnyx_core` `cdylib` |
| ureq | algesten | MIT OR Apache-2.0 | Standalone `libnyx_core` `cdylib` |
| Brave Shields Full Engine | `ksa402/brave-shields-full-engine` | MPL-2.0 | Separate unpacked MV2 extension |
| SponsorBlock | `ajayyy/SponsorBlock` | LGPL-3.0-only | Separate unpacked optional extension |
| NoScript | `hackademix/noscript` | GPL-2.0-or-later | Separate unpacked Incognito extension |
| SearXNG / LibreTranslate | SearXNG / LibreTranslate | AGPL-3.0 | Remote HTTP API endpoints |
