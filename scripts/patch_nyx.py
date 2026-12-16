#!/usr/bin/env python3
"""Milestone 1 clean override: sets SearXNG as default search engine."""
import re
import sys
from pathlib import Path

SRC_DIR = Path(sys.argv[1]).resolve()

ENGINE_PATHS = [
    SRC_DIR / "third_party/search_engines_data/resources/definitions/prepopulated_engines.json",
    SRC_DIR / "components/search_engines/prepopulated_engines.json",
]

def replace_json_object(text: str, key: str, replacement: str) -> str:
    m = re.search(rf'"{re.escape(key)}"\s*:\s*\{{', text)
    if not m:
        raise RuntimeError(f"Could not find key '{key}' in prepopulated_engines.json")
    brace_start = text.index("{", m.start())
    depth = 0
    in_str = False
    escape = False
    end_idx = None
    for i in range(brace_start, len(text)):
        ch = text[i]
        if escape:
            escape = False
            continue
        if ch == "\\" and in_str:
            escape = True
            continue
        if ch == '"':
            in_str = not in_str
            continue
        if not in_str:
            if ch == "{":
                depth += 1
            elif ch == "}":
                depth -= 1
                if depth == 0:
                    end_idx = i + 1
                    break
    if end_idx is None:
        raise RuntimeError(f"Unbalanced braces for key '{key}'")
    return text[:m.start()] + replacement + text[end_idx:]

def patch_default_search_engine():
    target = next((p for p in ENGINE_PATHS if p.exists()), None)
    if not target:
        raise FileNotFoundError(f"Could not find prepopulated_engines.json in {SRC_DIR}")

    print(f"[Nyx M1] Setting SearXNG default search engine in {target}")
    raw = target.read_text(encoding="utf-8")

    new_block = '''"google": {
      "name": "SearXNG",
      "keyword": "search.faresfares.org",
      "favicon_url": "https://search.faresfares.org/favicon.ico",
      "search_url": "https://search.faresfares.org/search?q={searchTerms}",
      "new_tab_url": "https://search.faresfares.org/",
      "type": "SEARCH_ENGINE_GOOGLE",
      "id": 1
    }'''

    updated = replace_json_object(raw, "google", new_block)
    updated = re.sub(
        r'("kCurrentDataVersion"\s*:\s*)(\d+)',
        lambda m: f"{m.group(1)}{int(m.group(2)) + 1}",
        updated,
        count=1,
    )
    target.write_text(updated, encoding="utf-8")
    print("[Nyx M1] Default search engine set to SearXNG (https://search.faresfares.org/search?q={searchTerms})")

if __name__ == "__main__":
    patch_default_search_engine()
