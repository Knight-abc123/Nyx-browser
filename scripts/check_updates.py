#!/usr/bin/env python3
import json
import subprocess
import urllib.request
from pathlib import Path

LOCK_FILE = Path(__file__).resolve().parent.parent / "versions.lock.json"

SOURCES = {
    "portablelinux": ("github_release", "ungoogled-software/ungoogled-chromium-portablelinux"),
    "adblock_rust": ("github_tag", "brave/adblock-rust"),
    "vanadium": ("github_tag", "GrapheneOS/Vanadium"),
    "ublock_origin": ("github_release", "gorhill/uBlock"),
    "sponsorblock": ("github_release", "ajayyy/SponsorBlock"),
    "librewolf": ("codeberg_tag", "librewolf/source"),
    "arti": ("crates_io", "arti"),
    "keepass": ("crates_io", "keepass"),
}

def fetch_json(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Nyx-Browser-Updater/1.0"})
    with urllib.request.urlopen(req, timeout=15) as resp:
        return json.loads(resp.read().decode("utf-8"))

def get_latest_version(kind, repo):
    try:
        if kind == "github_release":
            return fetch_json(f"https://api.github.com/repos/{repo}/releases/latest").get("tag_name", "").lstrip("v")
        if kind == "github_tag":
            data = fetch_json(f"https://api.github.com/repos/{repo}/tags?per_page=1")
            return data[0]["name"].lstrip("v") if data else "unknown"
        if kind == "codeberg_tag":
            data = fetch_json(f"https://codeberg.org/api/v1/repos/{repo}/tags?limit=1")
            return data[0]["name"].lstrip("v") if data else "unknown"
        if kind == "crates_io":
            return fetch_json(f"https://crates.io/api/v1/crates/{repo}")["crate"]["max_version"]
    except Exception as e:
        return f"ERROR ({e})"

def get_latest_chromium():
    try:
        data = fetch_json("https://chromiumdash.appspot.com/fetch_releases?channel=Stable&platform=Linux&num=1")
        return data[0]["version"] if data else "unknown"
    except Exception as e:
        return f"ERROR ({e})"

def main():
    current = json.loads(LOCK_FILE.read_text())
    updates = {}

    latest_chr = get_latest_chromium()
    chr_cur = current.get("chromium", "none")
    chr_status = "ERROR" if latest_chr.startswith("ERROR") else ("OK" if latest_chr == chr_cur else "UPDATE AVAILABLE")
    if chr_status == "UPDATE AVAILABLE":
        updates["chromium"] = latest_chr
    print(f"chromium       | current: {chr_cur:18} | latest: {latest_chr:18} [{chr_status}]")

    for name, (kind, repo) in SOURCES.items():
        latest = get_latest_version(kind, repo)
        cur = current.get(name, "none")
        status = "ERROR" if latest.startswith("ERROR") else ("OK" if latest == cur else "UPDATE AVAILABLE")
        if status == "UPDATE AVAILABLE":
            updates[name] = latest
        print(f"{name:14} | current: {cur:18} | latest: {latest:18} [{status}]")

    if not updates:
        print("\n✅ All tracked components are up to date!")
        return

    choice = input(f"\nUpdate versions.lock.json for {list(updates.keys())} and push? [y/N]: ").strip().lower()
    if choice == "y":
        current.update(updates)
        LOCK_FILE.write_text(json.dumps(current, indent=2) + "\n")
        subprocess.run(["git", "add", str(LOCK_FILE)], check=True)
        subprocess.run(["git", "commit", "-m", f"chore(deps): bump {', '.join(updates.keys())}"], check=True)
        subprocess.run(["git", "push"], check=True)
        print("🚀 Pushed updated versions.lock.json to GitHub!")

if __name__ == "__main__":
    main()
