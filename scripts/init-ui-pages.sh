#!/usr/bin/env bash
set -euo pipefail

NYX_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$NYX_DIR"

# 1. Always-Dark Purple Incognito Page (Responsive + Tactile)
cat << 'INCOG_HTML' > ui/newtab/incognito.html
<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <title>Nyx Incognito</title>
  <style>
    :root {
      --bg: #0b0614;
      --surface: #150d24;
      --border: #331f57;
      --text: #faf5ff;
      --text-muted: #c4b5fd;
      --purple: #a855f7;
      --purple-soft: rgba(168, 85, 247, 0.14);
      --ease: cubic-bezier(0.22, 1, 0.36, 1);
    }
    * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
    body {
      margin: 0; min-height: 100dvh; display: flex; align-items: center; justify-content: center;
      padding: max(1rem, env(safe-area-inset-top)) max(1rem, env(safe-area-inset-right)) max(1.25rem, env(safe-area-inset-bottom)) max(1rem, env(safe-area-inset-left));
      background: var(--bg); color: var(--text);
      font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
      -webkit-font-smoothing: antialiased;
    }
    @media (max-height: 540px) {
      body { align-items: flex-start; }
    }
    .card {
      max-width: 44rem; width: 100%; background: var(--surface);
      border: 1px solid var(--border); border-radius: clamp(18px, 3vw, 24px);
      padding: clamp(1rem, 3vw, 2rem);
      display: flex; flex-direction: column; gap: clamp(0.85rem, 2.5vw, 1.25rem);
      animation: fadeLift 0.28s var(--ease);
    }
    .pill {
      align-self: flex-start; padding: 0.3rem 0.85rem; border-radius: 9999px;
      background: var(--purple-soft); border: 1px solid var(--purple);
      color: #e9d5ff; font-size: 0.78rem; font-weight: 700;
    }
    h1 { margin: 0; font-size: clamp(1.25rem, 3.5vw, 1.75rem); letter-spacing: -0.03em; }
    .cols { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 14rem), 1fr)); gap: 0.85rem; }
    .box {
      background: rgba(0, 0, 0, 0.28); border: 1px solid var(--border);
      border-radius: 16px; padding: clamp(0.85rem, 2.5vw, 1rem); font-size: clamp(0.82rem, 2vw, 0.88rem); line-height: 1.5;
    }
    .box h3 { margin: 0 0 0.5rem; font-size: 0.92rem; color: #e9d5ff; }
    ul { margin: 0; padding-left: 1.15rem; color: var(--text-muted); }
    .vpn-box {
      background: var(--purple-soft); border: 1px solid var(--purple);
      border-radius: 16px; padding: clamp(0.85rem, 2.5vw, 1rem) 1.1rem;
      font-size: clamp(0.82rem, 2vw, 0.88rem); line-height: 1.5;
    }
    .vpn-box strong { color: #ffffff; }
    @keyframes fadeLift { from { opacity: 0; transform: translate3d(0, 8px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
    @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration: 0.001ms !important; transition-duration: 0.001ms !important; } }
  </style>
</head>
<body>
  <section class="card">
    <span class="pill">Nyx Incognito</span>
    <h1>You’ve entered Incognito Mode</h1>
    <div class="cols">
      <div class="box">
        <h3>What Nyx clears automatically</h3>
        <ul>
          <li>Browsing history, search inputs, and open tabs on exit</li>
          <li>Cookies, site storage, cache, and form data</li>
          <li>Temporary permissions granted during this session</li>
        </ul>
      </div>
      <div class="box">
        <h3>How to use Incognito Mode properly</h3>
        <ul>
          <li>Do <strong>not</strong> log into personal accounts if you want anonymity from websites</li>
          <li>Your ISP can still see your internet traffic and IP address.</li>
          <li>Downloaded files and bookmarks you save manually remain on your device</li>
        </ul>
      </div>
    </div>
    <div class="vpn-box">
      <strong>Network-level privacy recommendation:</strong> Incognito only protects data stored on your device. For hiding your IP address and network traffic, consider using a trusted privacy network or VPN — for example: <strong>Nym</strong>, <strong>IVPN</strong>, or <strong>Tor</strong>.
    </div>
  </section>
</body>
</html>
INCOG_HTML

# 2. New Tab Page (GPU animations, tactile button reactions, all-screen fluid optimization)
cat << 'NEWTAB_HTML' > ui/newtab/index.html
<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <title>Nyx</title>
  <style>
    :root {
      --bg: #ffffff;
      --surface: #f4f4f6;
      --surface-2: #fafafa;
      --surface-hover: #e8e8ec;
      --border: #e4e4e7;
      --border-strong: #c4c4cc;
      --text: #09090b;
      --text-muted: #71717a;
      --accent: #09090b;
      --accent-text: #ffffff;
      --focus-ring: rgba(9, 9, 11, 0.12);
      --ease: cubic-bezier(0.22, 1, 0.36, 1);
      --radius-lg: 20px;
      --radius-pill: 9999px;
      --shadow-sm: 0 2px 10px rgba(0, 0, 0, 0.06);
      --shadow-md: 0 12px 28px rgba(0, 0, 0, 0.14);
    }
    html[data-theme="dark"] {
      --bg: #000000;
      --surface: #121215;
      --surface-2: #18181d;
      --surface-hover: #222229;
      --border: #27272a;
      --border-strong: #3f3f46;
      --text: #ffffff;
      --text-muted: #a1a1aa;
      --accent: #ffffff;
      --accent-text: #09090b;
      --focus-ring: rgba(255, 255, 255, 0.16);
      --shadow-sm: 0 2px 10px rgba(0, 0, 0, 0.4);
      --shadow-md: 0 14px 34px rgba(0, 0, 0, 0.7);
    }
    * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
    button, a, input, label { touch-action: manipulation; }
    html, body {
      margin: 0; min-height: 100dvh;
      font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
      background-color: var(--bg); background-size: cover; background-position: center;
      color: var(--text); -webkit-font-smoothing: antialiased;
    }
    body {
      display: flex; flex-direction: column; align-items: center; justify-content: center;
      text-align: center;
      padding: max(3.6rem, env(safe-area-inset-top) + 2.8rem) clamp(0.75rem, 3vw, 1.5rem) max(4.5rem, env(safe-area-inset-bottom) + 3.75rem);
      position: relative;
      transition: background-color 0.24s var(--ease);
    }
    @media (max-height: 540px) {
      body { justify-content: flex-start; padding-top: max(3.2rem, env(safe-area-inset-top) + 2.5rem); }
    }
    body.has-wallpaper::before {
      content: ""; position: fixed; inset: 0; background: rgba(0, 0, 0, 0.42); z-index: 0; pointer-events: none;
    }
    html[data-theme="light"] body.has-wallpaper::before { background: rgba(255, 255, 255, 0.35); }

    .stage {
      position: relative; z-index: 1; contain: layout style;
      display: flex; flex-direction: column; align-items: center; justify-content: center;
      gap: clamp(1.1rem, 3vw, 1.75rem); max-width: 40rem; width: 100%; margin: auto;
      animation: fadeLiftIn 0.28s var(--ease);
    }
    body.blank-mode .stage,
    body.blank-mode #editModeBtn { display: none !important; }

    .nyx-title {
      margin: 0; font-size: clamp(1.9rem, 5vw, 3.1rem); font-weight: 800;
      letter-spacing: -0.045em; color: var(--text); user-select: none; text-align: center;
    }

    /* Prominent Fluid Search Bar */
    .nyx-home-search-wrap { width: min(36rem, 100%); margin: -0.25rem auto 0.15rem; }
    .nyx-home-search-box {
      width: 100%; display: flex; align-items: center; gap: 0.45rem;
      background: var(--surface); border: 1.5px solid var(--border-strong);
      border-radius: var(--radius-pill); padding: 0.3rem 0.38rem 0.3rem clamp(0.85rem, 2.5vw, 1.2rem);
      box-shadow: var(--shadow-md);
      transition: border-color 0.18s ease, box-shadow 0.18s var(--ease), transform 0.18s var(--ease);
    }
    .nyx-home-search-box:focus-within {
      border-color: var(--accent);
      box-shadow: 0 0 0 4px var(--focus-ring), var(--shadow-md);
      transform: translateY(-1px);
    }
    .nyx-home-search-input {
      flex: 1; min-width: 0; border: none; background: transparent;
      color: var(--text); font-size: clamp(0.88rem, 2vw, 0.98rem); font-weight: 500; outline: none;
    }
    .nyx-home-search-input::placeholder { color: var(--text-muted); }
    .nyx-home-search-btn {
      flex-shrink: 0; border-radius: var(--radius-pill); border: none; background: var(--accent);
      color: var(--accent-text); padding: 0.55rem clamp(0.85rem, 2.5vw, 1.2rem);
      font-size: 0.82rem; font-weight: 700; cursor: pointer;
      transition: transform 0.16s var(--ease), opacity 0.14s ease, box-shadow 0.16s ease;
    }
    .nyx-home-search-btn:active { transform: scale(0.93); }

    /* Pinned Grid */
    .pins-grid {
      display: flex; flex-wrap: wrap; align-items: center; justify-content: center;
      gap: clamp(1.35rem, 3vw, 2rem) clamp(0.75rem, 2vw, 1.1rem); width: 100%;
    }
    .pin-tile {
      width: 4.5rem; height: 4.5rem; border-radius: var(--radius-lg);
      background: var(--surface); border: 1px solid var(--border);
      color: var(--text); text-decoration: none;
      display: flex; align-items: center; justify-content: center;
      position: relative; cursor: pointer; overflow: visible;
      user-select: none; -webkit-user-select: none; -webkit-touch-callout: none;
      box-shadow: var(--shadow-sm);
      transition: background-color 0.16s ease, border-color 0.16s ease, box-shadow 0.18s var(--ease), transform 0.18s var(--ease);
    }
    .pin-tile:active { transform: scale(0.93); }
    .pin-tile.is-floating-drag {
      position: fixed !important; z-index: 90 !important; margin: 0 !important;
      transform: scale(1.08) !important; border-color: var(--text) !important;
      background: var(--surface-hover) !important; box-shadow: var(--shadow-md) !important;
      transition: none !important; pointer-events: none !important; touch-action: none !important;
    }
    .pin-tile.is-floating-drag .pin-corner-btn,
    .pin-tile.is-floating-drag .pin-label { display: none !important; }
    .pin-placeholder {
      width: 4.5rem; height: 4.5rem; border-radius: var(--radius-lg);
      border: 1.5px dashed var(--border-strong); background: rgba(128, 128, 128, 0.08);
      pointer-events: none;
    }
    body.edit-pins .pin-tile:not(.add-pin-btn) { touch-action: none; }

    .pin-icon-wrap {
      width: 100%; height: 100%; border-radius: inherit; overflow: hidden;
      display: flex; align-items: center; justify-content: center; pointer-events: none;
    }
    .pin-icon-wrap img.is-hd { width: 100%; height: 100%; object-fit: cover; display: block; }
    .pin-icon-wrap img.is-sd { width: 32px; height: 32px; object-fit: contain; display: block; border-radius: 6px; }
    .pin-fallback { font-size: 1.6rem; font-weight: 800; letter-spacing: -0.02em; text-transform: uppercase; color: var(--text); }

    .pin-label {
      position: absolute; top: calc(100% + 0.45rem); left: 50%;
      transform: translate3d(-50%, -4px, 0); opacity: 0; pointer-events: none;
      font-size: 0.74rem; font-weight: 600; color: var(--text-muted);
      max-width: 8rem; overflow: hidden; text-overflow: ellipsis; white-space: nowrap;
      transition: opacity 0.18s var(--ease), transform 0.18s var(--ease);
    }
    .pin-tile:focus-visible .pin-label { opacity: 1; transform: translate3d(-50%, 0, 0); }

    .pin-corner-btn {
      position: absolute; right: -0.38rem; z-index: 4;
      width: 1.35rem; height: 1.35rem; border-radius: 50%;
      border: 1px solid var(--border-strong); background: var(--bg); color: var(--text);
      display: inline-flex; align-items: center; justify-content: center; cursor: pointer; padding: 0;
      opacity: 0; transform: scale(0.72); pointer-events: none;
      transition: opacity 0.16s var(--ease), transform 0.18s var(--ease), background-color 0.14s ease, border-color 0.14s ease, color 0.14s ease;
    }
    body.edit-pins:not(.is-dragging-any) .pin-tile .pin-corner-btn { opacity: 1; transform: scale(1); pointer-events: auto; }
    .pin-corner-btn:active { transform: scale(0.88); }
    .pin-corner-btn svg { width: 0.72rem; height: 0.72rem; stroke: currentColor; fill: none; stroke-width: 2.2; stroke-linecap: round; stroke-linejoin: round; }
    .pin-remove { top: -0.38rem; }
    .pin-edit { bottom: -0.38rem; }

    .add-pin-btn { border-style: dashed; }
    .add-pin-btn .plus-glyph {
      width: 1.45rem; height: 1.45rem; display: block;
      stroke: currentColor; fill: none; stroke-width: 1.8; stroke-linecap: round;
      transform-origin: center; will-change: transform;
      transition: transform 0.34s var(--ease);
    }

    /* Corner Controls + Button Reactions */
    .top-right-actions { position: fixed; top: max(0.85rem, env(safe-area-inset-top)); right: max(0.85rem, env(safe-area-inset-right)); z-index: 20; }
    .top-right-actions.is-hidden, .bottom-left-actions.is-hidden { display: none; }

    .icon-circle-btn {
      width: 2.45rem; height: 2.45rem; border-radius: 50%;
      background: var(--surface); border: 1px solid var(--border);
      color: var(--text-muted); display: inline-flex; align-items: center; justify-content: center;
      cursor: pointer; box-shadow: var(--shadow-sm);
      transition: transform 0.18s var(--ease), background-color 0.15s ease, color 0.15s ease, border-color 0.15s ease, box-shadow 0.18s var(--ease);
    }
    .icon-circle-btn svg {
      width: 1.15rem; height: 1.15rem; display: block;
      stroke: currentColor; fill: none; stroke-width: 2; stroke-linecap: round; stroke-linejoin: round;
      transform-origin: center; will-change: transform;
      transition: transform 0.42s var(--ease);
    }
    .icon-circle-btn:active { transform: scale(0.9); }

    .bottom-left-actions { position: fixed; left: max(0.85rem, env(safe-area-inset-left)); bottom: max(0.85rem, env(safe-area-inset-bottom)); z-index: 20; }
    .bottom-actions {
      position: fixed; right: max(0.85rem, env(safe-area-inset-right)); bottom: max(0.85rem, env(safe-area-inset-bottom)); z-index: 20;
      display: flex; align-items: center; gap: 0.42rem;
    }

    .pill-corner-btn, .btn {
      padding: 0.56rem 1.05rem; border-radius: var(--radius-pill);
      background: var(--surface); border: 1px solid var(--border);
      color: var(--text-muted); font-size: 0.8rem; font-weight: 700; cursor: pointer;
      display: inline-flex; align-items: center; justify-content: center; gap: 0.4rem;
      line-height: 1; text-decoration: none; white-space: nowrap;
      transition: transform 0.16s var(--ease), background-color 0.15s ease, color 0.15s ease, border-color 0.15s ease, box-shadow 0.16s var(--ease), opacity 0.14s ease;
    }
    .btn { color: var(--text); background: var(--surface-hover); border-color: var(--border-strong); }
    .pill-corner-btn:active, .btn:active { transform: scale(0.93); }
    .pill-corner-btn.active, .btn-primary {
      background: var(--accent); color: var(--accent-text); border-color: var(--accent);
    }

    /* Desktop Pointer-Fine Hover Reactions (never stick on touch!) */
    @media (hover: hover) and (pointer: fine) {
      .nyx-home-search-btn:hover { opacity: 0.92; transform: translateY(-1px); box-shadow: 0 4px 12px rgba(0,0,0,0.18); }
      body:not(.is-dragging-any) .pin-tile:hover {
        transform: translateY(-3px) scale(1.03); background: var(--surface-hover); border-color: var(--border-strong); box-shadow: var(--shadow-md);
      }
      body:not(.is-dragging-any) .pin-tile:hover .pin-label { opacity: 1; transform: translate3d(-50%, 0, 0); }
      body:not(.is-dragging-any) .pin-tile:hover .pin-corner-btn { opacity: 1; transform: scale(1); pointer-events: auto; }
      .pin-corner-btn:hover { background: var(--surface-hover); border-color: var(--text); transform: scale(1.14); }
      .pin-remove:hover { color: #ef4444; border-color: rgba(239, 68, 68, 0.55); }
      .add-pin-btn:hover .plus-glyph { transform: rotate(90deg) scale(1.1); }
      .icon-circle-btn:hover { color: var(--text); background: var(--surface-hover); border-color: var(--border-strong); transform: scale(1.07); box-shadow: var(--shadow-md); }
      .icon-circle-btn:hover svg { transform: rotate(90deg); }
      .pill-corner-btn:hover, .btn:hover { color: var(--text); background: var(--surface-hover); border-color: var(--border-strong); transform: translateY(-1.5px); box-shadow: var(--shadow-sm); }
      .pill-corner-btn.active:hover, .btn-primary:hover { opacity: 0.92; background: var(--accent); color: var(--accent-text); }
      .bm-grip:hover { color: var(--text); background: var(--surface-hover); transform: scale(1.08); }
      .bm-row:hover { background: var(--surface-hover); border-color: var(--border-strong); }
      .bm-del:hover { color: #ef4444; border-color: rgba(239, 68, 68, 0.55); transform: scale(1.1) rotate(90deg); }
      .bm-folder-add:hover { color: var(--text); border-color: var(--border-strong); transform: scale(1.1) rotate(90deg); }
      .bm-folder-head:hover { background: var(--surface-hover); }
    }

    /* Tactile Pill Toggle Switch */
    .toggle-switch { position: relative; display: inline-block; width: 2.85rem; height: 1.55rem; flex-shrink: 0; cursor: pointer; }
    .toggle-switch input { opacity: 0; width: 0; height: 0; position: absolute; }
    .toggle-slider {
      position: absolute; inset: 0; border-radius: 9999px; background-color: var(--border-strong);
      transition: background-color 0.22s var(--ease), box-shadow 0.16s ease;
    }
    .toggle-slider::before {
      content: ""; position: absolute; height: 1.15rem; width: 1.15rem;
      left: 0.2rem; bottom: 0.2rem; border-radius: 9999px; background-color: var(--surface);
      transition: transform 0.24s var(--ease), width 0.16s var(--ease), background-color 0.2s ease;
      box-shadow: 0 2px 4px rgba(0, 0, 0, 0.24);
    }
    .toggle-switch:active .toggle-slider::before { width: 1.38rem; }
    .toggle-switch input:checked + .toggle-slider { background-color: var(--accent); }
    .toggle-switch input:checked + .toggle-slider::before { transform: translateX(1.3rem); background-color: var(--accent-text); }
    .toggle-switch input:checked:active + .toggle-slider::before { transform: translateX(1.07rem); }
    .row-between.is-disabled { opacity: 0.42; pointer-events: none; }

    /* Left Bookmarks Sidebar */
    .sidebar-backdrop {
      position: fixed; inset: 0; background: rgba(0, 0, 0, 0.56); z-index: 40;
      opacity: 0; visibility: hidden; pointer-events: none;
      transition: opacity 0.22s var(--ease), visibility 0s linear 0.22s;
    }
    .sidebar-backdrop.open { opacity: 1; visibility: visible; pointer-events: auto; transition: opacity 0.22s var(--ease), visibility 0s; }
    .bookmarks-sidebar {
      position: fixed; top: 0; left: 0; bottom: 0; z-index: 45;
      width: min(24rem, 94vw); max-width: 95vw; min-width: min(17.5rem, 90vw);
      background: var(--surface); border-right: 1px solid var(--border);
      padding: max(1rem, env(safe-area-inset-top)) 1.15rem max(1rem, env(safe-area-inset-bottom)); overflow: hidden;
      display: flex; flex-direction: column; gap: 0; text-align: center;
      transform: translate3d(-104%, 0, 0); transition: transform 0.26s var(--ease);
    }
    .bookmarks-sidebar.open { transform: translate3d(0, 0, 0); }
    .bookmarks-sidebar.is-resizing { transition: none !important; user-select: none; }
    .bm-resizer { position: absolute; top: 0; right: 0; bottom: 0; width: 10px; cursor: ew-resize; touch-action: none; z-index: 10; display: flex; align-items: center; justify-content: center; }
    .bm-resizer::after { content: ""; width: 3px; height: 2.75rem; border-radius: 9999px; background: var(--border-strong); opacity: 0.35; transition: opacity 0.16s ease, height 0.16s var(--ease); }
    .bm-header { display: flex; flex-direction: column; align-items: center; justify-content: center; gap: 0.7rem; padding-bottom: 0.85rem; border-bottom: 1px solid var(--border); position: relative; flex-shrink: 0; }
    .bm-header h2 { margin: 0; font-size: 1.15rem; font-weight: 800; letter-spacing: -0.02em; line-height: 1.2; }
    .bm-close-corner { position: absolute; top: -0.15rem; right: 0; width: 1.85rem; height: 1.85rem; padding: 0 !important; border-radius: 50%; line-height: 1; }
    .bm-toolbar { display: flex; align-items: center; justify-content: center; gap: 0.4rem; flex-wrap: wrap; }
    .bm-drawer { display: grid; grid-template-rows: 0fr; opacity: 0; margin-top: 0; flex-shrink: 0; transition: grid-template-rows 0.22s var(--ease), opacity 0.18s ease, margin-top 0.22s var(--ease); }
    .bm-drawer.open { grid-template-rows: 1fr; opacity: 1; margin-top: 0.75rem; }
    .bm-drawer-inner { overflow: hidden; min-height: 0; }
    .bm-add-card { display: flex; flex-direction: column; gap: 0.5rem; padding: 0.8rem; border-radius: 16px; background: var(--bg); border: 1px solid var(--border); }
    .bm-list { flex: 1; min-height: 0; overflow-y: auto; overflow-x: hidden; display: flex; flex-direction: column; padding: 0.75rem 0.2rem 1rem; contain: layout style; }
    .bm-list-inner { width: 100%; min-width: 0; display: flex; flex-direction: column; gap: 0.55rem; }
    .bm-grip { width: 1.45rem; height: 1.65rem; border-radius: 8px; display: inline-flex; align-items: center; justify-content: center; color: var(--text-muted); cursor: grab; touch-action: none; flex-shrink: 0; transition: color 0.14s ease, background-color 0.14s ease, transform 0.14s var(--ease); }
    .bm-grip svg { width: 0.82rem; height: 1.1rem; fill: currentColor; display: block; pointer-events: none; }
    .bm-row { width: 100%; min-width: 0; display: flex; align-items: center; justify-content: space-between; gap: 0.45rem; padding: 0.5rem 0.6rem 0.5rem 0.4rem; border-radius: 14px; background: var(--bg); border: 1px solid var(--border); text-align: left; transition: background-color 0.14s ease, border-color 0.14s ease; }
    .bm-link { flex: 1; min-width: 0; text-decoration: none; color: var(--text); display: flex; flex-direction: column; justify-content: center; gap: 0.1rem; }
    .bm-title { font-size: 0.85rem; font-weight: 600; line-height: 1.25; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .bm-url { font-size: 0.72rem; color: var(--text-muted); line-height: 1.2; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .bm-del, .bm-folder-add { width: 1.65rem; height: 1.65rem; border-radius: 50%; border: 1px solid var(--border); background: var(--surface); color: var(--text-muted); display: inline-flex; align-items: center; justify-content: center; cursor: pointer; flex-shrink: 0; font-size: 0.95rem; font-weight: 600; line-height: 1; padding: 0; transition: transform 0.18s var(--ease), color 0.14s ease, border-color 0.14s ease; }
    .bm-del:active, .bm-folder-add:active { transform: scale(0.88); }
    .bm-folder { width: 100%; min-width: 0; border-radius: 16px; border: 1px solid var(--border); background: var(--surface-2); padding: 0.42rem; display: flex; flex-direction: column; gap: 0; }
    .bm-folder.is-drop-target-into { border-color: var(--text) !important; background: var(--surface-hover) !important; }
    .bm-folder-head { display: flex; align-items: center; justify-content: space-between; gap: 0.4rem; padding: 0.22rem 0.2rem 0.22rem 0.1rem; min-height: 2.1rem; cursor: pointer; border-radius: 10px; transition: background-color 0.14s ease; }
    .bm-folder-left { display: flex; align-items: center; gap: 0.42rem; min-width: 0; flex: 1; text-align: left; }
    .bm-chevron { width: 0.85rem; height: 0.85rem; stroke: var(--text-muted); fill: none; stroke-width: 2.3; transition: transform 0.2s var(--ease); flex-shrink: 0; }
    .bm-folder.open .bm-chevron { transform: rotate(90deg); }
    .bm-folder-name { font-size: 0.86rem; font-weight: 700; line-height: 1; overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
    .bm-folder-count { display: inline-flex; align-items: center; justify-content: center; line-height: 1; font-size: 0.7rem; font-weight: 700; color: var(--text-muted); min-width: 1.35rem; height: 1.35rem; padding: 0 0.4rem; border-radius: 9999px; background: var(--bg); border: 1px solid var(--border); }
    .bm-folder-actions { display: flex; align-items: center; gap: 0.35rem; flex-shrink: 0; }
    .bm-folder-body { display: grid; grid-template-rows: 0fr; opacity: 0; margin-top: 0; transition: grid-template-rows 0.22s var(--ease), opacity 0.18s ease, margin-top 0.22s var(--ease); }
    .bm-folder.open .bm-folder-body { grid-template-rows: 1fr; opacity: 1; margin-top: 0.42rem; }
    .bm-folder-items { overflow: hidden; min-height: 0; display: flex; flex-direction: column; gap: 0.35rem; }
    .bm-folder-form { display: none; flex-direction: column; gap: 0.45rem; padding: 0.65rem; border-radius: 12px; background: var(--bg); border: 1px solid var(--border); }
    .bm-folder-form.open { display: flex; animation: fadeLiftIn 0.18s var(--ease); }
    .bm-floating-drag { position: fixed !important; z-index: 90 !important; margin: 0 !important; transform: scale(1.02) !important; border-color: var(--text) !important; box-shadow: var(--shadow-md) !important; transition: none !important; pointer-events: none !important; opacity: 0.96; }
    .bm-placeholder { width: 100%; border-radius: 14px; border: 1.5px dashed var(--border-strong); background: rgba(128, 128, 128, 0.08); pointer-events: none; flex-shrink: 0; }
    .bm-empty { text-align: center; color: var(--text-muted); font-size: 0.84rem; padding: 1.25rem 0.5rem; }

    /* 100% Opaque Solid Modals */
    .modal-backdrop { position: fixed; inset: 0; background: rgba(0, 0, 0, 0.65); z-index: 50; display: flex; align-items: center; justify-content: center; padding: 1rem; opacity: 0; visibility: hidden; pointer-events: none; transition: opacity 0.2s var(--ease), visibility 0s linear 0.2s; }
    .modal-backdrop.open { opacity: 1; visibility: visible; pointer-events: auto; transition: opacity 0.2s var(--ease), visibility 0s; }
    .modal-card {
      width: 100%; max-width: 24.5rem; max-height: 90dvh; overflow-y: auto;
      background: #ffffff; color: #09090b; border: 1px solid #e4e4e7;
      border-radius: 24px; padding: clamp(1.1rem, 3vw, 1.45rem);
      display: flex; flex-direction: column; gap: 0.9rem;
      box-shadow: 0 20px 50px rgba(0, 0, 0, 0.25); opacity: 1; backdrop-filter: none; text-align: center;
      transform: translate3d(0, 12px, 0) scale(0.96); transition: transform 0.22s var(--ease);
    }
    html[data-theme="dark"] .modal-card { background: #121215; color: #fafafa; border: 1px solid #27272a; box-shadow: 0 20px 50px rgba(0, 0, 0, 0.72); }
    .modal-backdrop.open .modal-card { transform: translate3d(0, 0, 0) scale(1); }
    .modal-card h2 { margin: 0; font-size: 1.08rem; font-weight: 800; text-align: center; }
    .field-label { font-size: 0.78rem; font-weight: 600; color: var(--text-muted); display: block; margin-bottom: 0.35rem; text-align: center; }
    .input-box { width: 100%; padding: 0.65rem 0.85rem; border-radius: 12px; border: 1px solid var(--border); background: var(--bg); color: var(--text); font-size: 0.9rem; text-align: center; outline: none; transition: border-color 0.14s ease, box-shadow 0.14s ease; }
    .input-box:focus { border-color: var(--text); box-shadow: 0 0 0 3px var(--focus-ring); }
    .row-between { display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; font-size: 0.88rem; text-align: left; padding: 0.15rem 0.2rem; }
    .file-pick-wrap { display: flex; flex-direction: column; align-items: center; gap: 0.45rem; }
    .actions { display: flex; justify-content: center; gap: 0.5rem; margin-top: 0.25rem; flex-wrap: wrap; }

    .toast-msg {
      position: fixed; top: 4.1rem; right: 1.1rem; z-index: 60; padding: 0.45rem 0.85rem; border-radius: 9999px;
      background: var(--surface); border: 1px solid var(--border-strong); color: var(--text); font-size: 0.76rem; font-weight: 600;
      box-shadow: var(--shadow-md); opacity: 0; pointer-events: none; transform: translate3d(0, -6px, 0);
      transition: opacity 0.18s var(--ease), transform 0.18s var(--ease);
    }
    .toast-msg.show { opacity: 1; transform: translate3d(0, 0, 0); }

    @keyframes fadeLiftIn { from { opacity: 0; transform: translate3d(0, 8px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }

    /* Responsive Breakpoints: Phone -> Flip Phone -> Quarter Monitor */
    @media (max-width: 440px) {
      .pin-tile, .pin-placeholder { width: 3.7rem; height: 3.7rem; border-radius: 16px; }
      .pins-grid { gap: 1.35rem 0.7rem; }
      .pill-corner-btn, .btn { padding: 0.46rem 0.8rem; font-size: 0.74rem; }
    }
    @media (max-width: 340px) {
      .pin-tile, .pin-placeholder { width: 3.2rem; height: 3.2rem; border-radius: 14px; }
      .nyx-home-search-btn { padding: 0.48rem 0.7rem; font-size: 0.75rem; }
      .pill-corner-btn { padding: 0.4rem 0.65rem; font-size: 0.7rem; }
      .bottom-actions { gap: 0.3rem; }
    }
    @media (prefers-reduced-motion: reduce) {
      *, *::before, *::after { animation-duration: 0.001ms !important; transition-duration: 0.001ms !important; }
    }
    html[data-no-anim="1"] *, html[data-no-anim="1"] *::before, html[data-no-anim="1"] *::after {
      animation-duration: 0.001ms !important; transition-duration: 0.001ms !important;
    }
  </style>
</head>
<body>
  <div class="top-right-actions" id="settingsCornerWrap">
    <button class="icon-circle-btn" id="openTopSettingsBtn" type="button" title="Browser Settings" aria-label="Settings">
      <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="3"/><path d="M19.4 15a1.65 1.65 0 0 0 .33 1.82l.06.06a2 2 0 1 1-2.83 2.83l-.06-.06a1.65 1.65 0 0 0-1.82-.33 1.65 1.65 0 0 0-1 1.51V21a2 2 0 0 1-4 0v-.09A1.65 1.65 0 0 0 9 19.4a1.65 1.65 0 0 0-1.82.33l-.06.06a2 2 0 1 1-2.83-2.83l.06-.06a1.65 1.65 0 0 0 .33-1.82 1.65 1.65 0 0 0-1.51-1H3a2 2 0 0 1 0-4h.09A1.65 1.65 0 0 0 4.6 9a1.65 1.65 0 0 0-.33-1.82l-.06-.06a2 2 0 1 1 2.83-2.83l.06.06a1.65 1.65 0 0 0 1.82.33H9a1.65 1.65 0 0 0 1-1.51V3a2 2 0 0 1 4 0v.09a1.65 1.65 0 0 0 1 1.51 1.65 1.65 0 0 0 1.82-.33l.06-.06a2 2 0 1 1 2.83 2.83l-.06.06a1.65 1.65 0 0 0-.33 1.82V9c.26.6.77 1 1.51 1H21a2 2 0 0 1 0 4h-.09a1.65 1.65 0 0 0-1.51 1z"/></svg>
    </button>
  </div>

  <main class="stage">
    <h1 class="nyx-title">Nyx</h1>
    <form class="nyx-home-search-wrap" id="nyxHomeSearchForm" autocomplete="off">
      <div class="nyx-home-search-box">
        <input class="nyx-home-search-input" id="nyxHomeSearchInput" type="search"
            placeholder="Search privately with SearXNG..." aria-label="Search privately with SearXNG" />
        <button class="nyx-home-search-btn" type="submit">Search</button>
      </div>
    </form>
    <div class="pins-grid" id="pinsGrid"></div>
  </main>

  <div class="bottom-left-actions" id="bookmarksCornerWrap">
    <button class="pill-corner-btn" id="openBookmarksBtn" type="button">Bookmarks</button>
  </div>

  <div class="bottom-actions">
    <button class="pill-corner-btn" id="editModeBtn" type="button">Edit</button>
    <button class="pill-corner-btn" id="openSettingsBtn" type="button">Customize</button>
  </div>

  <div class="sidebar-backdrop" id="bmBackdrop"></div>
  <aside class="bookmarks-sidebar" id="bookmarksSidebar" aria-label="Bookmarks">
    <div class="bm-resizer" id="bmResizer" title="Drag to resize"></div>
    <div class="bm-header">
      <h2>Bookmarks</h2>
      <button class="btn bm-close-corner" id="bmCloseBtn" type="button" aria-label="Close">×</button>
      <div class="bm-toolbar">
        <button class="btn btn-primary" id="bmToggleAdd" type="button">+ Add</button>
        <button class="btn" id="bmToggleFolder" type="button">+ Folder</button>
        <button class="btn" id="bmImportBtn" type="button">Import</button>
        <button class="btn" id="bmExportBtn" type="button">Export</button>
        <input id="bmImportFile" type="file" accept=".html,.htm,.json" hidden />
      </div>
    </div>
    <div class="bm-drawer" id="bmFolderDrawer">
      <div class="bm-drawer-inner">
        <form class="bm-add-card" id="bmFolderForm">
          <input class="input-box" id="bmFolderNameInput" type="text" placeholder="Folder name (e.g. Work)" required />
          <div class="actions">
            <button class="btn" id="bmCancelFolder" type="button">Cancel</button>
            <button class="btn btn-primary" type="submit">Create Folder</button>
          </div>
        </form>
      </div>
    </div>
    <div class="bm-drawer" id="bmAddDrawer">
      <div class="bm-drawer-inner">
        <form class="bm-add-card" id="bmAddForm">
          <input class="input-box" id="bmTitleInput" type="text" placeholder="Title (e.g. GitHub)" required />
          <input class="input-box" id="bmUrlInput" type="text" placeholder="URL (e.g. https://github.com)" required />
          <div class="actions">
            <button class="btn" id="bmCancelAdd" type="button">Cancel</button>
            <button class="btn btn-primary" type="submit">Save</button>
          </div>
        </form>
      </div>
    </div>
    <div class="bm-list" id="bmList"></div>
  </aside>

  <div class="modal-backdrop" id="addModal">
    <form class="modal-card" id="addForm">
      <h2 id="pinModalTitle">Pin Website</h2>
      <div>
        <label class="field-label" for="pinLabelInput">Label (optional)</label>
        <input class="input-box" id="pinLabelInput" type="text" placeholder="e.g. GitHub" />
      </div>
      <div>
        <label class="field-label" for="domainInput">Domain (e.g. github.com)</label>
        <input class="input-box" id="domainInput" type="text" placeholder="example.com" required />
      </div>
      <div class="actions">
        <button class="btn" type="button" id="cancelAdd">Cancel</button>
        <button class="btn btn-primary" type="submit" id="savePinBtn">Pin</button>
      </div>
    </form>
  </div>

  <div class="modal-backdrop" id="settingsModal">
    <div class="modal-card">
      <h2>Home Screen</h2>
      <div class="row-between">
        <span>Theme</span>
        <button class="btn" id="themeToggle" type="button">Dark</button>
      </div>
      <div class="row-between">
        <span>Low-End Animation Mode</span>
        <label class="toggle-switch">
          <input id="lowEndHomeToggle" type="checkbox" />
          <span class="toggle-slider"></span>
        </label>
      </div>
      <div class="row-between" id="showSettingsRow">
        <span>Show Settings button</span>
        <label class="toggle-switch">
          <input id="showSettingsToggle" type="checkbox" checked />
          <span class="toggle-slider"></span>
        </label>
      </div>
      <div class="row-between" id="showBmRow">
        <span>Show Bookmarks button</span>
        <label class="toggle-switch">
          <input id="showBmToggle" type="checkbox" checked />
          <span class="toggle-slider"></span>
        </label>
      </div>
      <div class="row-between">
        <span>Disable home screen</span>
        <label class="toggle-switch">
          <input id="blankToggle" type="checkbox" />
          <span class="toggle-slider"></span>
        </label>
      </div>
      <div>
        <label class="field-label" for="customUrlInput">Custom New Tab URL (optional)</label>
        <input class="input-box" id="customUrlInput" type="url" placeholder="https://..." />
      </div>
      <div class="file-pick-wrap">
        <label class="field-label" for="bgFile">Custom Background Image</label>
        <input id="bgFile" type="file" accept="image/*" hidden />
        <div class="actions">
          <button class="btn" id="pickBgBtn" type="button">Choose Image</button>
          <button class="btn" id="clearBgBtn" type="button">Reset Solid</button>
        </div>
      </div>
      <div class="actions">
        <a class="btn" href="../onboarding/index.html">Run Setup</a>
        <button class="btn btn-primary" id="saveSettingsBtn" type="button">Done</button>
      </div>
    </div>
  </div>

  <div class="toast-msg" id="navToast">Opens nyx://settings inside Nyx</div>

  <script>
    function nyxSvg(viewBox, paths, cls) {
      const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      s.setAttribute("viewBox", viewBox);
      if (cls) s.setAttribute("class", cls);
      for (const d of paths) {
        const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
        p.setAttribute("d", d);
        s.appendChild(p);
      }
      return s;
    }
    function makeGripSvg() {
      const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      s.setAttribute("viewBox", "0 0 12 18");
      for (const cy of [3.5, 9, 14.5]) {
        for (const cx of [3.5, 8.5]) {
          const c = document.createElementNS("http://www.w3.org/2000/svg", "circle");
          c.setAttribute("cx", String(cx)); c.setAttribute("cy", String(cy)); c.setAttribute("r", "1.35");
          s.appendChild(c);
        }
      }
      return s;
    }
    function nyxClear(el) { while (el.firstChild) el.removeChild(el.firstChild); }

    const root = document.documentElement;
    const store = {
      get: (k, d) => { try { return JSON.parse(localStorage.getItem("nyx_" + k)) ?? d; } catch { return d; } },
      set: (k, v) => localStorage.setItem("nyx_" + k, JSON.stringify(v))
    };

    if (!store.get("setupDone", false)) {
      window.location.replace("../onboarding/index.html");
    }

    let lowEnd = store.get("lowEnd", false);
    root.dataset.noAnim = lowEnd ? "1" : "0";
    document.getElementById("lowEndHomeToggle").checked = lowEnd;
    document.getElementById("lowEndHomeToggle").onchange = (e) => {
      lowEnd = e.target.checked; store.set("lowEnd", lowEnd);
      root.dataset.noAnim = lowEnd ? "1" : "0";
    };

    const noAnim = () => root.dataset.noAnim === "1" || window.matchMedia("(prefers-reduced-motion: reduce)").matches;
    function flipAnimate(elements, mutateDOM, duration = 220) {
      if (noAnim()) { mutateDOM(); return; }
      const first = new Map();
      for (const el of elements) first.set(el, el.getBoundingClientRect());
      mutateDOM();
      for (const el of elements) {
        const prev = first.get(el);
        if (!prev) continue;
        const next = el.getBoundingClientRect();
        const dx = prev.left - next.left, dy = prev.top - next.top;
        if (Math.abs(dx) < 0.5 && Math.abs(dy) < 0.5) continue;
        el.getAnimations().forEach(a => a.cancel());
        el.animate([{ transform: `translate3d(${dx}px, ${dy}px, 0)` }, { transform: "translate3d(0, 0, 0)" }],
          { duration, easing: "cubic-bezier(0.22, 1, 0.36, 1)", fill: "none" });
      }
    }

    const customUrl = store.get("customUrl", "");
    const sysDark = window.matchMedia("(prefers-color-scheme: dark)").matches;
    let theme = store.get("theme", sysDark ? "dark" : "light");
    root.dataset.theme = theme;
    document.getElementById("themeToggle").textContent = theme === "dark" ? "Dark" : "Light";

    let blankMode = store.get("blankMode", false);
    let showBmBtn = store.get("showBookmarksBtn", true);
    let showSettingsBtn = store.get("showSettingsBtn", true);
    const showSettingsToggle = document.getElementById("showSettingsToggle");
    const showBmToggle = document.getElementById("showBmToggle");
    const showSettingsRow = document.getElementById("showSettingsRow");
    const showBmRow = document.getElementById("showBmRow");

    function applyHomeVisibility() {
      document.body.classList.toggle("blank-mode", blankMode);
      document.getElementById("blankToggle").checked = blankMode;
      if (blankMode) {
        showSettingsToggle.checked = false; showBmToggle.checked = false;
        showSettingsToggle.disabled = true; showBmToggle.disabled = true;
        showSettingsRow.classList.add("is-disabled"); showBmRow.classList.add("is-disabled");
        document.getElementById("settingsCornerWrap").classList.add("is-hidden");
        document.getElementById("bookmarksCornerWrap").classList.add("is-hidden");
      } else {
        showSettingsToggle.disabled = false; showBmToggle.disabled = false;
        showSettingsRow.classList.remove("is-disabled"); showBmRow.classList.remove("is-disabled");
        showSettingsToggle.checked = showSettingsBtn; showBmToggle.checked = showBmBtn;
        document.getElementById("settingsCornerWrap").classList.toggle("is-hidden", !showSettingsBtn);
        document.getElementById("bookmarksCornerWrap").classList.toggle("is-hidden", !showBmBtn);
      }
    }
    document.getElementById("customUrlInput").value = customUrl;
    applyHomeVisibility();

    const savedBg = store.get("bgImage", "");
    if (savedBg) { document.body.style.backgroundImage = `url(${savedBg})`; document.body.classList.add("has-wallpaper"); }

    document.getElementById("nyxHomeSearchForm").addEventListener("submit", (e) => {
      e.preventDefault();
      const q = document.getElementById("nyxHomeSearchInput").value.trim();
      if (!q) return;
      if (/^https?:\/\//i.test(q)) window.location.href = q;
      else window.location.href = "https://search.faresfares.org/search?q=" + encodeURIComponent(q);
    });

    let pins = store.get("pins", []).map(p => typeof p === "string" ? { domain: p, label: "" } : { domain: p.domain, label: p.label || "" });
    const pinDataMap = new WeakMap();
    let editingIndex = null, suppressNextClick = false;
    const grid = document.getElementById("pinsGrid");
    const cleanDomain = (raw) => raw.trim().replace(/^https?:\/\//, "").replace(/\/.*$/, "");

    function openPinModal(idx = null) {
      editingIndex = idx;
      const isEdit = idx !== null;
      document.getElementById("pinModalTitle").textContent = isEdit ? "Edit Website" : "Pin Website";
      document.getElementById("savePinBtn").textContent = isEdit ? "Save" : "Pin";
      document.getElementById("pinLabelInput").value = isEdit ? (pins[idx].label || "") : "";
      document.getElementById("domainInput").value = isEdit ? pins[idx].domain : "";
      document.getElementById("addModal").classList.add("open");
      document.getElementById("pinLabelInput").focus();
    }

    function loadBestIcon(clean, displayLabel, wrap) {
      const candidates = [];
      if (location.protocol === "chrome:") {
        candidates.push(`chrome://favicon2/?size=128&scaleFactor=2x&allowGoogleServerFallback=0&pageUrl=https://${clean}`);
      }
      candidates.push(`https://${clean}/favicon.svg`, `https://${clean}/apple-touch-icon.png`, `https://www.${clean}/apple-touch-icon.png`, `https://${clean}/favicon.ico`);
      let i = 0;
      const img = document.createElement("img");
      img.alt = ""; img.draggable = false;
      const tryNext = () => {
        if (i >= candidates.length) {
          nyxClear(wrap);
          const sp = document.createElement("span");
          sp.className = "pin-fallback";
          sp.textContent = (displayLabel || clean).trim().charAt(0) || "?";
          wrap.appendChild(sp);
          return;
        }
        img.src = candidates[i++];
      };
      img.onload = () => {
        if (img.naturalWidth === 0) { tryNext(); return; }
        img.className = (img.src.endsWith(".svg") || img.naturalWidth >= 64) ? "is-hd" : "is-sd";
      };
      img.onerror = tryNext;
      wrap.appendChild(img);
      tryNext();
    }

    function attachPointerDrag(tile) {
      let startX = 0, startY = 0, baseLeft = 0, baseTop = 0, dragging = false, holdTimer = null, pointerId = null, placeholder = null, lastSwapTime = 0;
      const beginDrag = (e) => {
        dragging = true; suppressNextClick = true; document.body.classList.add("is-dragging-any");
        const rect = tile.getBoundingClientRect(); baseLeft = rect.left; baseTop = rect.top;
        placeholder = document.createElement("div"); placeholder.className = "pin-placeholder";
        grid.insertBefore(placeholder, tile);
        tile.style.left = baseLeft + "px"; tile.style.top = baseTop + "px";
        tile.classList.add("is-floating-drag"); document.body.appendChild(tile);
        try { tile.setPointerCapture(pointerId); } catch {}
        if (e.pointerType === "touch" && navigator.vibrate) navigator.vibrate(15);
      };
      tile.addEventListener("pointerdown", (e) => {
        if (e.target.closest(".pin-corner-btn") || e.button > 0) return;
        pointerId = e.pointerId; startX = e.clientX; startY = e.clientY; dragging = false;
        if (e.pointerType === "touch" && !document.body.classList.contains("edit-pins")) holdTimer = setTimeout(() => beginDrag(e), 220);
      });
      tile.addEventListener("pointermove", (e) => {
        if (pointerId !== e.pointerId) return;
        const dx = e.clientX - startX, dy = e.clientY - startY;
        if (!dragging) {
          if (e.pointerType === "touch" && !document.body.classList.contains("edit-pins")) { if (Math.hypot(dx, dy) > 8) clearTimeout(holdTimer); return; }
          if (Math.hypot(dx, dy) > 6) beginDrag(e); else return;
        }
        e.preventDefault();
        tile.style.left = (baseLeft + dx) + "px"; tile.style.top = (baseTop + dy) + "px";
        const now = performance.now(); if (now - lastSwapTime < 110) return;
        const tr = tile.getBoundingClientRect(), cx = tr.left + tr.width / 2, cy = tr.top + tr.height / 2;
        const siblings = [...grid.querySelectorAll(".pin-tile:not(.add-pin-btn)")];
        const hit = siblings.find(el => {
          const r = el.getBoundingClientRect(), mx = r.width * 0.1, my = r.height * 0.1;
          return cx >= r.left + mx && cx <= r.right - mx && cy >= r.top + my && cy <= r.bottom - my;
        });
        if (hit) {
          lastSwapTime = now;
          const allNodes = [...grid.children], pIdx = allNodes.indexOf(placeholder), hIdx = allNodes.indexOf(hit);
          flipAnimate(siblings, () => { if (pIdx < hIdx) grid.insertBefore(placeholder, hit.nextSibling); else grid.insertBefore(placeholder, hit); }, 230);
        }
      });
      const finish = (e) => {
        if (pointerId !== e.pointerId) return;
        clearTimeout(holdTimer);
        if (dragging) {
          const fromRect = tile.getBoundingClientRect();
          tile.classList.remove("is-floating-drag"); tile.style.left = ""; tile.style.top = "";
          grid.insertBefore(tile, placeholder); placeholder.remove(); placeholder = null;
          const toRect = tile.getBoundingClientRect();
          document.body.classList.remove("is-dragging-any");
          pins = [...grid.querySelectorAll(".pin-tile:not(.add-pin-btn)")].map(el => pinDataMap.get(el));
          store.set("pins", pins);
          const dx = fromRect.left - toRect.left, dy = fromRect.top - toRect.top;
          if (!noAnim() && (Math.abs(dx) > 1 || Math.abs(dy) > 1)) {
            tile.animate([{ transform: `translate3d(${dx}px, ${dy}px, 0) scale(1.08)` }, { transform: "translate3d(0, 0, 0) scale(1)" }],
              { duration: 200, easing: "cubic-bezier(0.22, 1, 0.36, 1)" }).onfinish = () => renderPins();
          } else renderPins();
          setTimeout(() => { suppressNextClick = false; }, 60);
        }
        dragging = false; pointerId = null;
      };
      tile.addEventListener("pointerup", finish);
      tile.addEventListener("pointercancel", finish);
    }

    function renderPins() {
      nyxClear(grid);
      const editBtn = document.getElementById("editModeBtn");
      if (pins.length === 0) {
        editBtn.style.display = "none";
        document.body.classList.remove("edit-pins");
        editBtn.classList.remove("active"); editBtn.textContent = "Edit";
      } else editBtn.style.display = "";

      pins.forEach((pin, idx) => {
        const clean = cleanDomain(pin.domain), displayLabel = (pin.label || "").trim() || clean;
        const a = document.createElement("a"); a.className = "pin-tile"; a.href = "https://" + clean; a.draggable = false;
        pinDataMap.set(a, pin);
        a.addEventListener("click", (e) => { if (suppressNextClick || document.body.classList.contains("edit-pins")) e.preventDefault(); });
        const wrap = document.createElement("div"); wrap.className = "pin-icon-wrap";
        loadBestIcon(clean, displayLabel, wrap);
        const label = document.createElement("span"); label.className = "pin-label"; label.textContent = displayLabel;
        const rm = document.createElement("button"); rm.className = "pin-corner-btn pin-remove"; rm.type = "button"; rm.title = "Remove";
        rm.appendChild(nyxSvg("0 0 24 24", ["M18 6L6 18", "M6 6l12 12"]));
        rm.onclick = (e) => { e.preventDefault(); e.stopPropagation(); pins.splice(idx, 1); store.set("pins", pins); renderPins(); };
        const edit = document.createElement("button"); edit.className = "pin-corner-btn pin-edit"; edit.type = "button"; edit.title = "Edit website";
        edit.appendChild(nyxSvg("0 0 24 24", ["M12 20h9", "M16.5 3.5a2.121 2.121 0 1 1 3 3L7 19l-4 1 1-4L16.5 3.5z"]));
        edit.onclick = (e) => { e.preventDefault(); e.stopPropagation(); openPinModal(idx); };
        a.append(wrap, label, rm, edit);
        attachPointerDrag(a);
        grid.appendChild(a);
      });
      const add = document.createElement("button"); add.className = "pin-tile add-pin-btn"; add.type = "button"; add.title = "Pin website";
      add.appendChild(nyxSvg("0 0 24 24", ["M12 5v14", "M5 12h14"], "plus-glyph"));
      const al = document.createElement("span"); al.className = "pin-label"; al.textContent = "Add site";
      add.appendChild(al);
      add.onclick = () => openPinModal(null);
      grid.appendChild(add);
    }
    renderPins();

    let bookmarks = store.get("bookmarks", []).map(item => item.type === "folder" ? item : { type: "link", title: item.title || item.url, url: item.url });
    const bmDataMap = new WeakMap();
    const sidebar = document.getElementById("bookmarksSidebar"), bmBackdrop = document.getElementById("bmBackdrop");
    const bmList = document.getElementById("bmList"), bmAddDrawer = document.getElementById("bmAddDrawer"), bmFolderDrawer = document.getElementById("bmFolderDrawer");
    const setSidebar = (open) => { sidebar.classList.toggle("open", open); bmBackdrop.classList.toggle("open", open); };
    document.getElementById("openBookmarksBtn").onclick = () => setSidebar(true);
    document.getElementById("bmCloseBtn").onclick = () => setSidebar(false);
    bmBackdrop.onclick = () => setSidebar(false);

    const savedBmWidth = store.get("bmWidth", null);
    if (savedBmWidth) sidebar.style.width = savedBmWidth + "px";
    const bmResizer = document.getElementById("bmResizer");
    bmResizer.addEventListener("pointerdown", (e) => {
      if (e.button > 0) return; e.preventDefault();
      const pid = e.pointerId; sidebar.classList.add("is-resizing");
      try { bmResizer.setPointerCapture(pid); } catch {}
      const onMove = (ev) => { if (ev.pointerId === pid) sidebar.style.width = Math.max(260, Math.min(Math.min(760, window.innerWidth * 0.95), ev.clientX)) + "px"; };
      const onEnd = (ev) => {
        if (ev.pointerId !== pid) return;
        bmResizer.removeEventListener("pointermove", onMove); bmResizer.removeEventListener("pointerup", onEnd); bmResizer.removeEventListener("pointercancel", onEnd);
        sidebar.classList.remove("is-resizing"); store.set("bmWidth", Math.round(sidebar.getBoundingClientRect().width));
      };
      bmResizer.addEventListener("pointermove", onMove); bmResizer.addEventListener("pointerup", onEnd); bmResizer.addEventListener("pointercancel", onEnd);
    });

    const normalizeUrl = (raw) => /^https?:\/\//i.test(raw.trim()) ? raw.trim() : "https://" + raw.trim();

    function syncBookmarksFromDOM(listInner) {
      const next = [];
      for (const node of listInner.children) {
        if (node.classList.contains("bm-folder")) {
          const folderData = bmDataMap.get(node);
          const itemsBox = node.querySelector(".bm-folder-items");
          folderData.items = [...itemsBox.children].filter(ch => ch.classList.contains("bm-row")).map(ch => bmDataMap.get(ch));
          next.push(folderData);
        } else if (node.classList.contains("bm-row")) next.push(bmDataMap.get(node));
      }
      bookmarks = next; store.set("bookmarks", bookmarks);
    }

    function attachBookmarkDrag(gripEl, itemEl, isFolder) {
      gripEl.addEventListener("pointerdown", (e) => {
        if (e.button > 0) return; e.preventDefault(); e.stopPropagation();
        const listInner = bmList.querySelector(".bm-list-inner"); if (!listInner) return;
        const pid = e.pointerId, rect = itemEl.getBoundingClientRect(), startX = e.clientX, startY = e.clientY, baseLeft = rect.left, baseTop = rect.top;
        const placeholder = document.createElement("div"); placeholder.className = "bm-placeholder"; placeholder.style.height = rect.height + "px";
        itemEl.parentElement.insertBefore(placeholder, itemEl);
        itemEl.style.left = baseLeft + "px"; itemEl.style.top = baseTop + "px"; itemEl.style.width = rect.width + "px";
        itemEl.classList.add("bm-floating-drag"); document.body.appendChild(itemEl);
        try { gripEl.setPointerCapture(pid); } catch {}
        let hoveredFolder = null, lastMoveTime = 0;
        const placeSmoothly = (parent, beforeNode) => {
          if (placeholder.parentElement === parent && placeholder.nextSibling === beforeNode) return;
          const now = performance.now(); if (now - lastMoveTime < 90) return; lastMoveTime = now;
          flipAnimate([...listInner.querySelectorAll(".bm-row, .bm-folder")], () => parent.insertBefore(placeholder, beforeNode || null), 200);
        };
        const clearHL = () => { if (hoveredFolder) { hoveredFolder.classList.remove("is-drop-target-into"); hoveredFolder = null; } };
        const onMove = (ev) => {
          if (ev.pointerId !== pid) return; ev.preventDefault();
          itemEl.style.left = (baseLeft + (ev.clientX - startX)) + "px"; itemEl.style.top = (baseTop + (ev.clientY - startY)) + "px";
          clearHL();
          const dr = itemEl.getBoundingClientRect(), y = dr.top + dr.height / 2;
          const topChildren = [...listInner.children].filter(n => n !== placeholder && (n.classList.contains("bm-row") || n.classList.contains("bm-folder")));
          if (!topChildren.length) { placeSmoothly(listInner, null); return; }
          if (y < topChildren[0].getBoundingClientRect().top) { placeSmoothly(listInner, topChildren[0]); return; }
          if (y > topChildren[topChildren.length - 1].getBoundingClientRect().bottom) { placeSmoothly(listInner, null); return; }
          for (const child of topChildren) {
            const cr = child.getBoundingClientRect(); if (y < cr.top || y > cr.bottom) continue;
            if (child.classList.contains("bm-row")) { placeSmoothly(listInner, y < cr.top + cr.height / 2 ? child : child.nextSibling); return; }
            if (child.classList.contains("bm-folder")) {
              if (isFolder) { placeSmoothly(listInner, y < cr.top + cr.height / 2 ? child : child.nextSibling); return; }
              const headRect = child.querySelector(".bm-folder-head").getBoundingClientRect(), isOpen = child.classList.contains("open");
              if (y < headRect.top + headRect.height * 0.25) { placeSmoothly(listInner, child); return; }
              if (y > (isOpen ? cr.bottom - 8 : headRect.bottom - headRect.height * 0.25)) { placeSmoothly(listInner, child.nextSibling); return; }
              hoveredFolder = child; child.classList.add("is-drop-target-into");
              const itemsBox = child.querySelector(".bm-folder-items"), subRows = [...itemsBox.children].filter(n => n.classList.contains("bm-row"));
              if (!isOpen || !subRows.length) { placeSmoothly(itemsBox, null); return; }
              for (const sub of subRows) { const sr = sub.getBoundingClientRect(); if (y < sr.top + sr.height / 2) { placeSmoothly(itemsBox, sub); return; } }
              placeSmoothly(itemsBox, null); return;
            }
          }
        };
        const onEnd = (ev) => {
          if (ev.pointerId !== pid) return;
          gripEl.removeEventListener("pointermove", onMove); gripEl.removeEventListener("pointerup", onEnd); gripEl.removeEventListener("pointercancel", onEnd);
          clearHL();
          const fromRect = itemEl.getBoundingClientRect();
          itemEl.classList.remove("bm-floating-drag"); itemEl.style.left = ""; itemEl.style.top = ""; itemEl.style.width = "";
          const parentFolder = placeholder.closest(".bm-folder");
          if (parentFolder && !isFolder) { const fData = bmDataMap.get(parentFolder); if (fData) fData.open = true; }
          placeholder.parentElement.insertBefore(itemEl, placeholder); placeholder.remove();
          const toRect = itemEl.getBoundingClientRect(); syncBookmarksFromDOM(listInner);
          const dx = fromRect.left - toRect.left, dy = fromRect.top - toRect.top;
          if (!noAnim() && (Math.abs(dx) > 1 || Math.abs(dy) > 1)) {
            itemEl.animate([{ transform: `translate3d(${dx}px, ${dy}px, 0) scale(1.02)` }, { transform: "translate3d(0, 0, 0) scale(1)" }],
              { duration: 190, easing: "cubic-bezier(0.22, 1, 0.36, 1)" }).onfinish = () => renderBookmarks();
          } else renderBookmarks();
        };
        gripEl.addEventListener("pointermove", onMove); gripEl.addEventListener("pointerup", onEnd); gripEl.addEventListener("pointercancel", onEnd);
      });
    }

    function makeBookmarkRow(bm, onRemove) {
      const row = document.createElement("div"); row.className = "bm-row"; bmDataMap.set(row, bm);
      const grip = document.createElement("span"); grip.className = "bm-grip"; grip.title = "Drag to move anywhere"; grip.appendChild(makeGripSvg());
      const a = document.createElement("a"); a.className = "bm-link"; a.href = bm.url;
      const t = document.createElement("span"); t.className = "bm-title"; t.textContent = bm.title || bm.url;
      const u = document.createElement("span"); u.className = "bm-url"; u.textContent = bm.url;
      a.append(t, u);
      const del = document.createElement("button"); del.className = "bm-del"; del.type = "button"; del.title = "Remove bookmark"; del.textContent = "×";
      del.onclick = onRemove;
      row.append(grip, a, del);
      attachBookmarkDrag(grip, row, false);
      return row;
    }

    function renderBookmarks() {
      nyxClear(bmList);
      const listInner = document.createElement("div"); listInner.className = "bm-list-inner"; bmList.appendChild(listInner);
      if (!bookmarks.length) {
        const em = document.createElement("div"); em.className = "bm-empty";
        em.textContent = "No bookmarks yet. Click + Add, + Folder, or Import a bookmarks.html file.";
        listInner.appendChild(em); return;
      }
      bookmarks.forEach((item, idx) => {
        if (item.type === "folder") {
          const box = document.createElement("div"); box.className = "bm-folder" + (item.open !== false ? " open" : ""); bmDataMap.set(box, item);
          const head = document.createElement("div"); head.className = "bm-folder-head";
          const grip = document.createElement("span"); grip.className = "bm-grip"; grip.title = "Drag to reorder folder"; grip.appendChild(makeGripSvg());
          const left = document.createElement("div"); left.className = "bm-folder-left";
          const chev = nyxSvg("0 0 24 24", ["M9 18l6-6-6-6"], "bm-chevron");
          const fn = document.createElement("span"); fn.className = "bm-folder-name"; fn.textContent = item.name;
          const fc = document.createElement("span"); fc.className = "bm-folder-count"; fc.textContent = String(item.items.length);
          left.append(grip, chev, fn, fc);
          const actions = document.createElement("div"); actions.className = "bm-folder-actions";
          const addInFolderBtn = document.createElement("button"); addInFolderBtn.className = "bm-folder-add"; addInFolderBtn.type = "button"; addInFolderBtn.textContent = "+";
          const delFolder = document.createElement("button"); delFolder.className = "bm-del"; delFolder.type = "button"; delFolder.textContent = "×";
          delFolder.onclick = (e) => { e.stopPropagation(); bookmarks.splice(idx, 1); store.set("bookmarks", bookmarks); renderBookmarks(); };
          actions.append(addInFolderBtn, delFolder); head.append(left, actions);
          const body = document.createElement("div"); body.className = "bm-folder-body";
          const inner = document.createElement("div"); inner.className = "bm-folder-items";
          const fForm = document.createElement("form"); fForm.className = "bm-folder-form";
          const fTitle = document.createElement("input"); fTitle.className = "input-box"; fTitle.type = "text"; fTitle.placeholder = "Title (e.g. Docs)"; fTitle.required = true;
          const fUrl = document.createElement("input"); fUrl.className = "input-box"; fUrl.type = "text"; fUrl.placeholder = "URL (e.g. https://...)"; fUrl.required = true;
          const fActs = document.createElement("div"); fActs.className = "actions";
          const fCan = document.createElement("button"); fCan.className = "btn"; fCan.type = "button"; fCan.textContent = "Cancel";
          const fSub = document.createElement("button"); fSub.className = "btn btn-primary"; fSub.type = "submit"; fSub.textContent = "Add";
          fActs.append(fCan, fSub); fForm.append(fTitle, fUrl, fActs);
          fCan.onclick = () => fForm.classList.remove("open");
          fForm.onsubmit = (e) => {
            e.preventDefault(); const url = normalizeUrl(fUrl.value);
            if (url) { item.items.unshift({ type: "link", title: fTitle.value.trim() || url, url }); item.open = true; store.set("bookmarks", bookmarks); renderBookmarks(); }
          };
          inner.appendChild(fForm);
          addInFolderBtn.onclick = (e) => {
            e.stopPropagation();
            if (!box.classList.contains("open")) { item.open = true; store.set("bookmarks", bookmarks); box.classList.add("open"); }
            if (fForm.classList.toggle("open")) fTitle.focus();
          };
          head.onclick = (e) => {
            if (e.target.closest(".bm-folder-actions") || e.target.closest(".bm-grip")) return;
            item.open = item.open === false; store.set("bookmarks", bookmarks); box.classList.toggle("open", item.open);
          };
          if (!item.items.length) {
            const empty = document.createElement("div"); empty.className = "bm-empty"; empty.style.padding = "0.5rem";
            empty.textContent = "Empty folder — click + or drag links here"; inner.appendChild(empty);
          } else {
            item.items.forEach((sub, subIdx) => {
              inner.appendChild(makeBookmarkRow(sub, () => { item.items.splice(subIdx, 1); store.set("bookmarks", bookmarks); renderBookmarks(); }));
            });
          }
          body.appendChild(inner); box.append(head, body); attachBookmarkDrag(grip, box, true); listInner.appendChild(box);
        } else {
          listInner.appendChild(makeBookmarkRow(item, () => { bookmarks.splice(idx, 1); store.set("bookmarks", bookmarks); renderBookmarks(); }));
        }
      });
    }
    renderBookmarks();

    document.getElementById("bmToggleAdd").onclick = () => { bmFolderDrawer.classList.remove("open"); if (bmAddDrawer.classList.toggle("open")) document.getElementById("bmTitleInput").focus(); };
    document.getElementById("bmCancelAdd").onclick = () => bmAddDrawer.classList.remove("open");
    document.getElementById("bmAddForm").onsubmit = (e) => {
      e.preventDefault(); const title = document.getElementById("bmTitleInput").value.trim(), url = normalizeUrl(document.getElementById("bmUrlInput").value);
      if (url) { bookmarks.unshift({ type: "link", title: title || url, url }); store.set("bookmarks", bookmarks); renderBookmarks(); }
      e.target.reset(); bmAddDrawer.classList.remove("open");
    };
    document.getElementById("bmToggleFolder").onclick = () => { bmAddDrawer.classList.remove("open"); if (bmFolderDrawer.classList.toggle("open")) document.getElementById("bmFolderNameInput").focus(); };
    document.getElementById("bmCancelFolder").onclick = () => bmFolderDrawer.classList.remove("open");
    document.getElementById("bmFolderForm").onsubmit = (e) => {
      e.preventDefault(); const name = document.getElementById("bmFolderNameInput").value.trim();
      if (name) { bookmarks.unshift({ type: "folder", name, open: false, items: [] }); store.set("bookmarks", bookmarks); renderBookmarks(); }
      e.target.reset(); bmFolderDrawer.classList.remove("open");
    };
    document.getElementById("bmExportBtn").onclick = () => {
      const esc = (s) => String(s).replace(/&/g, "&amp;").replace(/</g, "&lt;").replace(/"/g, "&quot;");
      const lines = bookmarks.map(item => item.type === "folder"
        ? `    <DT><H3>${esc(item.name)}</H3>\n    <DL><p>\n${item.items.map(b => `        <DT><A HREF="${esc(b.url)}">${esc(b.title)}</A>`).join("\n")}\n    </DL><p>`
        : `    <DT><A HREF="${esc(item.url)}">${esc(item.title)}</A>`).join("\n");
      const blob = new Blob([`<!DOCTYPE NETSCAPE-Bookmark-file-1>\n<META HTTP-EQUIV="Content-Type" CONTENT="text/html; charset=UTF-8">\n<TITLE>Nyx Bookmarks</TITLE>\n<H1>Bookmarks</H1>\n<DL><p>\n${lines}\n</DL><p>\n`], { type: "text/html" });
      const a = document.createElement("a"); a.href = URL.createObjectURL(blob); a.download = "nyx-bookmarks.html"; a.click(); URL.revokeObjectURL(a.href);
    };
    document.getElementById("bmImportBtn").onclick = () => document.getElementById("bmImportFile").click();
    document.getElementById("bmImportFile").onchange = async (e) => {
      const file = e.target.files[0]; if (!file) return;
      const text = await file.text();
      const doc = new DOMParser().parseFromString(text, "text/html");
      const topLinks = [...doc.querySelectorAll("a[href]")], folderNodes = [...doc.querySelectorAll("dt > h3")], inFolders = new Set();
      folderNodes.forEach(h3 => {
        const dl = h3.parentElement.querySelector("dl"); if (!dl) return;
        const sub = [...dl.querySelectorAll("a[href]")].map(a => { inFolders.add(a); return { type: "link", title: (a.textContent || a.href).trim(), url: a.getAttribute("href") }; }).filter(x => /^https?:\/\//i.test(x.url));
        bookmarks.push({ type: "folder", name: h3.textContent.trim() || "Imported", open: false, items: sub });
      });
      topLinks.forEach(a => { if (!inFolders.has(a) && /^https?:\/\//i.test(a.getAttribute("href") || "")) bookmarks.push({ type: "link", title: (a.textContent || a.href).trim(), url: a.getAttribute("href") }); });
      store.set("bookmarks", bookmarks); renderBookmarks(); e.target.value = "";
    };

    document.getElementById("editModeBtn").onclick = (e) => {
      const active = document.body.classList.toggle("edit-pins");
      e.target.classList.toggle("active", active); e.target.textContent = active ? "Done" : "Edit";
    };
    document.getElementById("cancelAdd").onclick = () => document.getElementById("addModal").classList.remove("open");
    document.getElementById("addForm").onsubmit = (e) => {
      e.preventDefault();
      const label = document.getElementById("pinLabelInput").value.trim(), domain = cleanDomain(document.getElementById("domainInput").value);
      if (domain) {
        const entry = { domain, label };
        if (editingIndex !== null) pins[editingIndex] = entry; else pins.push(entry);
        store.set("pins", pins); renderPins();
      }
      document.getElementById("pinLabelInput").value = ""; document.getElementById("domainInput").value = "";
      document.getElementById("addModal").classList.remove("open");
    };
    const settingsModal = document.getElementById("settingsModal");
    document.getElementById("openSettingsBtn").onclick = () => settingsModal.classList.add("open");
    let toastTimer = null;
    document.getElementById("openTopSettingsBtn").onclick = () => {
      if (location.protocol === "chrome:") window.location.href = "chrome://settings";
      else { const t = document.getElementById("navToast"); t.classList.add("show"); clearTimeout(toastTimer); toastTimer = setTimeout(() => t.classList.remove("show"), 2000); }
    };
    [settingsModal, document.getElementById("addModal")].forEach(b => b.addEventListener("click", (e) => { if (e.target === b) b.classList.remove("open"); }));
    document.getElementById("themeToggle").onclick = (e) => {
      theme = theme === "dark" ? "light" : "dark"; root.dataset.theme = theme; store.set("theme", theme);
      e.target.textContent = theme === "dark" ? "Dark" : "Light";
    };
    showSettingsToggle.onchange = (e) => { showSettingsBtn = e.target.checked; store.set("showSettingsBtn", showSettingsBtn); applyHomeVisibility(); };
    showBmToggle.onchange = (e) => { showBmBtn = e.target.checked; store.set("showBookmarksBtn", showBmBtn); applyHomeVisibility(); };
    document.getElementById("blankToggle").onchange = (e) => {
      blankMode = e.target.checked; store.set("blankMode", blankMode);
      if (blankMode) { document.body.classList.remove("edit-pins"); const eb = document.getElementById("editModeBtn"); eb.classList.remove("active"); eb.textContent = "Edit"; }
      applyHomeVisibility();
    };
    document.getElementById("pickBgBtn").onclick = () => document.getElementById("bgFile").click();
    document.getElementById("bgFile").onchange = (e) => {
      const file = e.target.files[0]; if (!file) return;
      const reader = new FileReader();
      reader.onload = () => { store.set("bgImage", reader.result); document.body.style.backgroundImage = `url(${reader.result})`; document.body.classList.add("has-wallpaper"); };
      reader.readAsDataURL(file);
    };
    document.getElementById("clearBgBtn").onclick = () => { store.set("bgImage", ""); document.body.style.backgroundImage = ""; document.body.classList.remove("has-wallpaper"); };
    document.getElementById("saveSettingsBtn").onclick = () => { store.set("customUrl", document.getElementById("customUrlInput").value.trim()); settingsModal.classList.remove("open"); };
  </script>
</body>
</html>
NEWTAB_HTML

# 3. Clean Non-Clipping Onboarding Priority Picker (Tactile + All-Screen Fluid)
cat << 'ONB_HTML' > ui/onboarding/index.html
<!DOCTYPE html>
<html lang="en" data-theme="dark">
<head>
  <meta charset="UTF-8" />
  <meta name="viewport" content="width=device-width, initial-scale=1.0, viewport-fit=cover" />
  <title>Welcome to Nyx — Choose Your Priorities</title>
  <style>
    :root {
      --bg: #ffffff; --surface: #f4f4f6; --surface-2: #fafafa; --surface-hover: #e8e8ec;
      --border: #e4e4e7; --border-strong: #c4c4cc; --text: #09090b; --text-muted: #71717a;
      --accent: #09090b; --accent-text: #ffffff;
      --warn-bg: rgba(234, 88, 12, 0.12); --warn-border: rgba(234, 88, 12, 0.45); --warn-text: #c2410c;
      --ok-text: #15803d; --ok-bg: rgba(22, 163, 74, 0.12);
      --ease: cubic-bezier(0.22, 1, 0.36, 1); --radius-lg: 22px; --radius-pill: 9999px;
      --shadow-sm: 0 2px 10px rgba(0, 0, 0, 0.06); --shadow-md: 0 14px 32px rgba(0, 0, 0, 0.12);
    }
    html[data-theme="dark"] {
      --bg: #000000; --surface: #121215; --surface-2: #18181d; --surface-hover: #222229;
      --border: #27272a; --border-strong: #3f3f46; --text: #ffffff; --text-muted: #a1a1aa;
      --accent: #ffffff; --accent-text: #09090b;
      --warn-bg: rgba(251, 146, 60, 0.14); --warn-border: rgba(251, 146, 60, 0.45); --warn-text: #fdba74;
      --ok-text: #4ade80; --ok-bg: rgba(74, 222, 128, 0.12);
      --shadow-sm: 0 2px 10px rgba(0, 0, 0, 0.45); --shadow-md: 0 16px 38px rgba(0, 0, 0, 0.72);
    }
    * { box-sizing: border-box; -webkit-tap-highlight-color: transparent; }
    button, a, input, label { touch-action: manipulation; }
    html, body {
      margin: 0; min-height: 100dvh;
      font-family: -apple-system, BlinkMacSystemFont, "Inter", "Segoe UI", Roboto, sans-serif;
      background: var(--bg); color: var(--text); -webkit-font-smoothing: antialiased;
    }
    body {
      display: flex; flex-direction: column; align-items: center; justify-content: flex-start;
      padding: max(1.25rem, env(safe-area-inset-top) + 1rem) clamp(0.75rem, 3vw, 1.5rem) max(3.5rem, env(safe-area-inset-bottom) + 2rem);
      text-align: center;
    }
    .wrap { width: 100%; max-width: 52rem; display: flex; flex-direction: column; align-items: center; gap: clamp(1.1rem, 3vw, 1.75rem); animation: fadeLift 0.3s var(--ease); }
    .top-row { width: 100%; display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; flex-wrap: wrap; }
    .brand-pill { padding: 0.38rem 0.9rem; border-radius: var(--radius-pill); background: var(--surface); border: 1px solid var(--border); font-size: 0.78rem; font-weight: 800; }
    .btn {
      padding: 0.56rem 1.15rem; border-radius: var(--radius-pill); background: var(--surface); border: 1px solid var(--border);
      color: var(--text); font-size: 0.82rem; font-weight: 700; cursor: pointer;
      display: inline-flex; align-items: center; justify-content: center; gap: 0.4rem;
      transition: transform 0.16s var(--ease), background-color 0.14s ease, border-color 0.14s ease, box-shadow 0.16s ease;
    }
    .btn:active { transform: scale(0.94); }
    .btn-primary { background: var(--accent); color: var(--accent-text); border-color: var(--accent); }
    .btn:disabled { opacity: 0.4; pointer-events: none; }
    header h1 { margin: 0; font-size: clamp(1.45rem, 4vw, 2.5rem); font-weight: 800; letter-spacing: -0.035em; }
    header p { margin: 0.55rem auto 0; max-width: 34rem; color: var(--text-muted); font-size: clamp(0.84rem, 2vw, 0.95rem); line-height: 1.5; }
    .genre-grid { width: 100%; display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 15rem), 1fr)); gap: 0.85rem; contain: layout style; }
    .genre-card {
      position: relative; text-align: left; padding: clamp(0.95rem, 2.5vw, 1.2rem); border-radius: var(--radius-lg);
      background: var(--surface); border: 1.5px solid var(--border); color: var(--text); cursor: pointer;
      display: flex; flex-direction: column; gap: 0.5rem; box-shadow: var(--shadow-sm);
      transition: transform 0.18s var(--ease), background-color 0.15s ease, border-color 0.15s ease, box-shadow 0.18s var(--ease);
    }
    .genre-card:active { transform: scale(0.97); }
    .genre-card.selected { border-color: var(--accent); background: var(--surface-2); box-shadow: 0 0 0 1px var(--accent), var(--shadow-md); }
    .card-top { display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; width: 100%; }
    .card-title { font-size: 1rem; font-weight: 800; letter-spacing: -0.02em; }
    .check-dot { width: 1.35rem; height: 1.35rem; border-radius: 50%; border: 1.5px solid var(--border-strong); display: inline-flex; align-items: center; justify-content: center; flex-shrink: 0; transition: background-color 0.16s ease, border-color 0.16s ease, transform 0.2s var(--ease); }
    .check-dot svg { width: 0.78rem; height: 0.78rem; stroke: var(--accent-text); fill: none; stroke-width: 2.8; opacity: 0; transform: scale(0.6); transition: opacity 0.14s ease, transform 0.2s var(--ease); }
    .genre-card.selected .check-dot { background: var(--accent); border-color: var(--accent); transform: scale(1.06); }
    .genre-card.selected .check-dot svg { opacity: 1; transform: scale(1); }
    .card-desc { margin: 0; font-size: 0.83rem; color: var(--text-muted); line-height: 1.45; }
    .tag-row { display: flex; flex-wrap: wrap; gap: 0.35rem; margin-top: 0.25rem; }
    .mini-tag { font-size: 0.7rem; font-weight: 700; padding: 0.2rem 0.55rem; border-radius: var(--radius-pill); background: var(--bg); border: 1px solid var(--border); color: var(--text-muted); }
    .summary-panel { width: 100%; background: var(--surface); border: 1px solid var(--border); border-radius: var(--radius-lg); padding: clamp(0.95rem, 2.5vw, 1.25rem); display: flex; flex-direction: column; gap: 1rem; text-align: left; }
    .summary-head { display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 0.5rem; }
    .summary-head h2 { margin: 0; font-size: 0.98rem; font-weight: 800; }
    .status-chip { font-size: 0.72rem; font-weight: 700; padding: 0.22rem 0.65rem; border-radius: var(--radius-pill); background: var(--ok-bg); color: var(--ok-text); }
    .settings-preview { display: grid; grid-template-columns: repeat(auto-fit, minmax(min(100%, 15rem), 1fr)); gap: 0.6rem; }
    .setting-row { display: flex; align-items: center; justify-content: space-between; gap: 0.75rem; padding: 0.65rem 0.85rem; border-radius: 14px; background: var(--bg); border: 1px solid var(--border); font-size: 0.82rem; font-weight: 600; }
    .toggle-switch { position: relative; display: inline-block; width: 2.75rem; height: 1.5rem; flex-shrink: 0; cursor: pointer; }
    .toggle-switch input { opacity: 0; width: 0; height: 0; position: absolute; }
    .toggle-slider { position: absolute; inset: 0; border-radius: 9999px; background: var(--border-strong); transition: background-color 0.22s var(--ease); }
    .toggle-slider::before { content: ""; position: absolute; width: 1.1rem; height: 1.1rem; left: 0.2rem; bottom: 0.2rem; border-radius: 9999px; background: var(--surface); transition: transform 0.24s var(--ease), width 0.16s var(--ease), background-color 0.2s ease; }
    .toggle-switch:active .toggle-slider::before { width: 1.32rem; }
    .toggle-switch input:checked + .toggle-slider { background: var(--accent); }
    .toggle-switch input:checked + .toggle-slider::before { transform: translateX(1.25rem); background: var(--accent-text); }
    .toggle-switch input:checked:active + .toggle-slider::before { transform: translateX(1.03rem); }
    .warn-toast {
      position: fixed; left: 50%; bottom: max(1rem, env(safe-area-inset-bottom)); z-index: 80; width: min(32rem, calc(100vw - 1.5rem));
      transform: translate3d(-50%, 120%, 0); opacity: 0; pointer-events: none;
      background: var(--surface); border: 1.5px solid var(--warn-border); border-radius: 20px;
      padding: 1rem 1.15rem; box-shadow: var(--shadow-md); display: flex; flex-direction: column; gap: 0.65rem; text-align: left;
      transition: transform 0.26s var(--ease), opacity 0.2s ease;
    }
    .warn-toast.open { transform: translate3d(-50%, 0, 0); opacity: 1; pointer-events: auto; }
    .warn-badge { align-self: flex-start; font-size: 0.72rem; font-weight: 800; padding: 0.2rem 0.6rem; border-radius: var(--radius-pill); background: var(--warn-bg); color: var(--warn-text); }
    .warn-msg { margin: 0; font-size: 0.85rem; line-height: 1.45; color: var(--text); }
    .warn-actions { display: flex; justify-content: flex-end; gap: 0.5rem; flex-wrap: wrap; }
    @media (hover: hover) and (pointer: fine) {
      .btn:hover { background: var(--surface-hover); border-color: var(--border-strong); transform: translateY(-1.5px); box-shadow: var(--shadow-sm); }
      .btn-primary:hover { opacity: 0.92; background: var(--accent); color: var(--accent-text); }
      .genre-card:hover { transform: translateY(-2px); background: var(--surface-hover); border-color: var(--border-strong); box-shadow: var(--shadow-md); }
    }
    @keyframes fadeLift { from { opacity: 0; transform: translate3d(0, 10px, 0); } to { opacity: 1; transform: translate3d(0, 0, 0); } }
    @media (prefers-reduced-motion: reduce) { *, *::before, *::after { animation-duration: 0.001ms !important; transition-duration: 0.001ms !important; } }
    html[data-no-anim="1"] *, html[data-no-anim="1"] *::before, html[data-no-anim="1"] *::after { animation-duration: 0.001ms !important; transition-duration: 0.001ms !important; }
  </style>
</head>
<body>
  <div class="wrap">
    <div class="top-row">
      <span class="brand-pill">Nyx Setup</span>
      <button class="btn" id="themeBtn" type="button">Dark</button>
    </div>
    <header>
      <h1>What matters most to you?</h1>
      <p>Pick one or more priorities. Nyx sets safe, matching defaults automatically—you can still adjust them later, though Nyx will warn you before weakening any protection.</p>
    </header>
    <section class="genre-grid" id="genreGrid"></section>
    <section class="summary-panel">
      <div class="summary-head">
        <h2>Defaults Applied &amp; Guarded Settings Preview</h2>
        <span class="status-chip" id="profileLabel">Select at least 1 priority</span>
      </div>
      <div class="settings-preview" id="settingsPreview"></div>
    </section>
    <div style="display:flex; gap:0.65rem; flex-wrap:wrap; justify-content:center;">
      <button class="btn" id="skipBtn" type="button">Back to New Tab</button>
      <button class="btn btn-primary" id="finishBtn" type="button" disabled>Save Setup &amp; Start Browsing</button>
    </div>
  </div>
  <div class="warn-toast" id="warnToast" role="alertdialog" aria-live="assertive">
    <span class="warn-badge">Protection Warning</span>
    <p class="warn-msg" id="warnMsg"></p>
    <div class="warn-actions">
      <button class="btn" id="warnKeepSafe" type="button">Keep Protected</button>
      <button class="btn btn-primary" id="warnProceed" type="button">Change Anyway</button>
    </div>
  </div>
  <script>
    function nyxSvg(viewBox, paths) {
      const s = document.createElementNS("http://www.w3.org/2000/svg", "svg");
      s.setAttribute("viewBox", viewBox);
      for (const d of paths) {
        const p = document.createElementNS("http://www.w3.org/2000/svg", "path");
        p.setAttribute("d", d);
        s.appendChild(p);
      }
      return s;
    }
    function nyxClear(el) { while (el.firstChild) el.removeChild(el.firstChild); }

    const root = document.documentElement;
    const store = {
      get: (k, d) => { try { return JSON.parse(localStorage.getItem("nyx_" + k)) ?? d; } catch { return d; } },
      set: (k, v) => localStorage.setItem("nyx_" + k, JSON.stringify(v))
    };

    let theme = store.get("theme", "dark");
    root.dataset.theme = theme;
    const themeBtn = document.getElementById("themeBtn");
    themeBtn.textContent = theme === "dark" ? "Dark" : "Light";
    themeBtn.onclick = () => {
      theme = theme === "dark" ? "light" : "dark";
      root.dataset.theme = theme; store.set("theme", theme);
      themeBtn.textContent = theme === "dark" ? "Dark" : "Light";
    };

    const PRIORITIES = [
      { id: "security", title: "Maximum Security", desc: "Blocks hackers and risky browser features. Disables add-ons, streaming DRM, and unsafe page scripts by default.", tags: ["Extensions Off", "DRM Off", "Strict Isolation"] },
      { id: "anonymity", title: "True Anonymity", desc: "Helps you blend in with other users so sites cannot identify your device or real location.", tags: ["Tor Incognito", "Uniform Window", "Anti-Fingerprint"] },
      { id: "sovereignty", title: "Zero-Cloud Control", desc: "Nothing goes to Big Tech. Keeps your search, translation, passwords, and sync self-hosted or local.", tags: ["SearXNG", "LibreTranslate", ".kdbx Vault"] },
      { id: "comfort", title: "Daily Comfort", desc: "Smooth everyday browsing with adblocking, video playlists, web apps, and media playback ready.", tags: ["adblock-rust", "MP4 Playlist", "No Search AI"] },
      { id: "lowend", title: "Older / Low-End Device", desc: "Turns off heavy blurs and animations so older phones and laptops stay fast and responsive.", tags: ["Reduced Motion", "No Blur", "Light Memory"] }
    ];

    const SETTINGS_META = [
      { key: "allowLocalExtensions", label: "Allow Local Extensions (.crx / .zip)", safeWhen: { security: false, anonymity: false }, warn: "Turning on extensions expands your browser's attack surface and makes your browser fingerprint easier to spot. Proceed anyway?" },
      { key: "enableWidevineDRM", label: "Enable Streaming DRM (Widevine)", safeWhen: { security: false, sovereignty: false }, warn: "Widevine uses proprietary closed-source code and can uniquely identify your device. Enable anyway?" },
      { key: "disableJitUntrusted", label: "Block Fast JS (JIT) on Untrusted Sites", safeWhen: { security: true }, warn: "Re-enabling JIT speeds up heavy web apps, but removes a major defense against browser memory exploits. Disable this protection?" },
      { key: "torInIncognito", label: "Auto-Route Incognito via Tor (arti)", safeWhen: { anonymity: true }, warn: "Turning off Tor routing in Incognito lets websites and your ISP see your real IP address in Incognito Mode. Continue?" },
      { key: "uniformLetterboxing", label: "Standardize Screen Size (Letterboxing)", safeWhen: { anonymity: true }, warn: "Disabling window standardization reveals your exact screen resolution, making you stand out from other Nyx users. Continue?" },
      { key: "blockSearchAI", label: "Block AI Slop in Search Results", safeWhen: {}, warn: "Turning this off allows AI-generated summaries and known AI content farms back into your search results. Proceed?" },
      { key: "lowEndMode", label: "Low-End Animation Mode", safeWhen: { lowend: true }, warn: "Re-enabling heavy animations and glass blurs may slow down older devices. Continue?" }
    ];

    let selected = new Set(store.get("priorities", ["sovereignty", "comfort"]));
    let currentSettings = {};

    function computeDefaults() {
      const s = { allowLocalExtensions: false, enableWidevineDRM: false, disableJitUntrusted: false, torInIncognito: false, uniformLetterboxing: false, blockSearchAI: true, lowEndMode: false };
      if (selected.has("comfort")) { s.allowLocalExtensions = true; s.enableWidevineDRM = true; }
      if (selected.has("lowend")) s.lowEndMode = true;
      if (selected.has("anonymity")) { s.torInIncognito = true; s.uniformLetterboxing = true; s.allowLocalExtensions = false; }
      if (selected.has("sovereignty")) s.enableWidevineDRM = false;
      if (selected.has("security")) { s.allowLocalExtensions = false; s.enableWidevineDRM = false; s.disableJitUntrusted = true; }
      return s;
    }

    currentSettings = computeDefaults();
    root.dataset.noAnim = currentSettings.lowEndMode ? "1" : "0";
    const genreGrid = document.getElementById("genreGrid"), previewEl = document.getElementById("settingsPreview");
    const profileLabel = document.getElementById("profileLabel"), finishBtn = document.getElementById("finishBtn");

    function renderCards() {
      nyxClear(genreGrid);
      PRIORITIES.forEach(p => {
        const card = document.createElement("button"); card.type = "button";
        card.className = "genre-card" + (selected.has(p.id) ? " selected" : "");
        const ct = document.createElement("div"); ct.className = "card-top";
        const cti = document.createElement("span"); cti.className = "card-title"; cti.textContent = p.title;
        const dot = document.createElement("span"); dot.className = "check-dot"; dot.appendChild(nyxSvg("0 0 24 24", ["M20 6L9 17l-5-5"]));
        ct.append(cti, dot);
        const cd = document.createElement("p"); cd.className = "card-desc"; cd.textContent = p.desc;
        const tr = document.createElement("div"); tr.className = "tag-row";
        for (const t of p.tags) { const mt = document.createElement("span"); mt.className = "mini-tag"; mt.textContent = t; tr.appendChild(mt); }
        card.append(ct, cd, tr);
        card.onclick = () => {
          if (selected.has(p.id)) selected.delete(p.id); else selected.add(p.id);
          currentSettings = computeDefaults();
          root.dataset.noAnim = currentSettings.lowEndMode ? "1" : "0";
          renderCards(); renderSettings();
        };
        genreGrid.appendChild(card);
      });
    }

    const warnToast = document.getElementById("warnToast"), warnMsg = document.getElementById("warnMsg");
    let pendingChange = null;
    function needsWarning(meta, nextVal) {
      for (const [prio, safeVal] of Object.entries(meta.safeWhen)) if (selected.has(prio) && nextVal !== safeVal) return true;
      return meta.key === "blockSearchAI" && nextVal === false;
    }

    function renderSettings() {
      const count = selected.size;
      finishBtn.disabled = count === 0;
      profileLabel.textContent = count ? `${count} priorit${count === 1 ? "y" : "ies"} active` : "Select at least 1 priority";
      nyxClear(previewEl);
      SETTINGS_META.forEach(meta => {
        const row = document.createElement("div"); row.className = "setting-row";
        const span = document.createElement("span"); span.textContent = meta.label;
        const label = document.createElement("label"); label.className = "toggle-switch";
        const input = document.createElement("input"); input.type = "checkbox"; input.checked = !!currentSettings[meta.key];
        input.onchange = () => {
          const nextVal = input.checked;
          if (needsWarning(meta, nextVal)) {
            input.checked = !nextVal; pendingChange = { key: meta.key, nextVal, input };
            warnMsg.textContent = meta.warn; warnToast.classList.add("open");
          } else {
            currentSettings[meta.key] = nextVal;
            if (meta.key === "lowEndMode") root.dataset.noAnim = nextVal ? "1" : "0";
          }
        };
        const slider = document.createElement("span"); slider.className = "toggle-slider";
        label.append(input, slider); row.append(span, label); previewEl.appendChild(row);
      });
    }

    document.getElementById("warnKeepSafe").onclick = () => { pendingChange = null; warnToast.classList.remove("open"); };
    document.getElementById("warnProceed").onclick = () => {
      if (pendingChange) {
        currentSettings[pendingChange.key] = pendingChange.nextVal;
        pendingChange.input.checked = pendingChange.nextVal;
        if (pendingChange.key === "lowEndMode") root.dataset.noAnim = pendingChange.nextVal ? "1" : "0";
        pendingChange = null;
      }
      warnToast.classList.remove("open");
    };
    document.getElementById("skipBtn").onclick = () => { store.set("setupDone", true); window.location.href = "../newtab/index.html"; };
    finishBtn.onclick = () => {
      store.set("setupDone", true); store.set("priorities", [...selected]);
      store.set("profileDefaults", currentSettings); store.set("lowEnd", !!currentSettings.lowEndMode);
      window.location.href = "../newtab/index.html";
    };
    renderCards(); renderSettings();
  </script>
</body>
</html>
ONB_HTML

git add ui/newtab/ ui/onboarding/ scripts/init-ui-pages.sh
git commit -m "feat(ui): GPU micro-animations, tactile button reactions & fluid all-screen responsiveness"
git push
echo "✅ Upgraded animations, tactile reactions & all-screen responsiveness!"
