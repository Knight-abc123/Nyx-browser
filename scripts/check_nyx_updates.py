#!/usr/bin/env python3
"""Generate docs/updates.json for Nyx Dev APK in-browser update alerts (zero Google/Play pings)."""
import json
import re
import urllib.request
from datetime import datetime, timezone
from pathlib import Path

ROOT = Path.home() / "Nyx-browser"

def fetch_json(url: str) -> dict:
    req = urllib.request.Request(url, headers={"User-Agent": "NyxBrowser-DevUpdater/1.0"})
    with urllib.request.urlopen(req, timeout=20) as resp:
        return json.loads(resp.read().decode())

def local_crate_ver(cargo_toml: Path, crate: str) -> str:
    lock_path = cargo_toml.with_name("Cargo.lock")
    if lock_path.exists():
        lt = lock_path.read_text()
        m = re.search(rf'\[\[package\]\]\s*name\s*=\s*"{re.escape(crate)}"\s*version\s*=\s*"([^"]+)"', lt)
        if m:
            return m.group(1)
    if not cargo_toml.exists():
        return "unknown"
    m = re.search(rf'^{re.escape(crate)}\s*=\s*(?:"([^"]+)"|\{{[^}}]*version\s*=\s*"([^"]+)")', cargo_toml.read_text(), re.M)
    return (m.group(1) or m.group(2)) if m else "unknown"

def gh_latest_tag(repo: str) -> str:
    try:
        return fetch_json(f"https://api.github.com/repos/{repo}/releases/latest").get("tag_name", "unknown")
    except Exception as e:
        return f"error:{e}"

def crate_latest(name: str) -> str:
    try:
        return fetch_json(f"https://crates.io/api/v1/crates/{name}").get("crate", {}).get("max_stable_version", "unknown")
    except Exception as e:
        return f"error:{e}"

def main():
    core_toml = ROOT / "rust/nyx_core/Cargo.toml"
    arti_toml = ROOT / "rust/nyx_arti_proxy/Cargo.toml"
    packages = [
        {"name": "ungoogled-chromium-android", "current": "159.0.8154.58", "latest": gh_latest_tag("ungoogled-software/ungoogled-chromium-android")},
        {"name": "ungoogled-chromium-linux", "current": "159.0.8154.58", "latest": gh_latest_tag("ungoogled-software/ungoogled-chromium-portablelinux")},
        {"name": "ungoogled-chromium-windows", "current": "159.0.8154.58", "latest": gh_latest_tag("ungoogled-software/ungoogled-chromium-windows")},
        {"name": "brave-shields-full-engine", "current": "v0.8.6", "latest": gh_latest_tag("ksa402/brave-shields-full-engine")},
        {"name": "sponsorblock", "current": "6.1.7", "latest": gh_latest_tag("ajayyy/SponsorBlock")},
        {"name": "iroh", "current": local_crate_ver(core_toml, "iroh"), "latest": crate_latest("iroh")},
        {"name": "arti-client", "current": local_crate_ver(arti_toml, "arti-client"), "latest": crate_latest("arti-client")},
        {"name": "keepass", "current": local_crate_ver(core_toml, "keepass"), "latest": crate_latest("keepass")},
        {"name": "ureq", "current": local_crate_ver(core_toml, "ureq"), "latest": crate_latest("ureq")},
    ]
    for p in packages:
        cur = p["current"].lstrip("v")
        lat = p["latest"].lstrip("v")
        def _ver_tuple(v: str):
            base = v.lstrip("v").split("-", 1)[0]
            nums = [int(x) for x in re.findall(r"\d+", base)]
            while len(nums) < 4: nums.append(0)
            return tuple(nums[:4])
        p["update_available"] = (not lat.startswith("error:")) and lat != "unknown" and cur != "unknown" and (_ver_tuple(lat) > _ver_tuple(cur))

    out = {
        "generated_at": datetime.now(timezone.utc).isoformat(),
        "channel": "nyx-dev",
        "updates_count": sum(1 for p in packages if p["update_available"]),
        "packages": packages,
    }
    dst = ROOT / "docs/updates.json"
    dst.write_text(json.dumps(out, indent=2) + "\n")
    print(f"✅ Wrote {dst} ({out['updates_count']} packages have updates)")
    for p in packages:
        mark = "UPDATE" if p["update_available"] else "OK"
        print(f"  [{mark:6s}] {p['name']:28s} local={p['current']:16s} latest={p['latest']}")

if __name__ == "__main__":
    main()
