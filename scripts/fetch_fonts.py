"""Download Google Fonts as self-hosted woff2 with Vietnamese subsets.

The defence machine may be offline, and generic serif fonts can drop Vietnamese
tone marks, so the demo ships its own font files and @font-face rules.

Usage:
    python scripts/fetch_fonts.py
"""
from __future__ import annotations

import re
import sys
from pathlib import Path

import requests

ROOT = Path(__file__).resolve().parent.parent
OUT_DIR = ROOT / "web" / "public" / "fonts"
UA = (
    "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
)

FAMILIES = [
    ("Be Vietnam Pro", "Be+Vietnam+Pro:wght@400;500;600;700"),
    ("Lora", "Lora:wght@500;600;700"),
    ("IBM Plex Mono", "IBM+Plex+Mono:wght@400;500"),
]

# Keep only the subsets the UI needs (Vietnamese text + latin fallback).
KEEP_SUBSETS = {"vietnamese", "latin"}


def fetch_css(families: list[tuple[str, str]]) -> str:
    query = "&".join(f"family={q}" for _, q in families)
    url = f"https://fonts.googleapis.com/css2?{query}&display=swap"
    res = requests.get(url, headers={"User-Agent": UA}, timeout=30)
    res.raise_for_status()
    return res.text


def parse_faces(css: str):
    faces = []
    for block in re.findall(r"@font-face\s*{(.*?)}", css, flags=re.S):
        family = re.search(r"font-family:\s*'([^']+)'", block)
        weight = re.search(r"font-weight:\s*(\d+)", block)
        url = re.search(r"url\((https://[^)]+\.woff2)\)", block)
        rng = re.search(r"unicode-range:\s*([^;]+);", block)
        if not (family and weight and url):
            continue
        urange = rng.group(1).strip() if rng else ""
        # Vietnamese and latin subsets are distinguishable by their range text.
        if "1EA0" in urange or "0102" in urange:
            subset = "vietnamese"
        elif urange.startswith("U+0000-00FF") or "U+0000-00FF" in urange:
            subset = "latin"
        else:
            subset = "other"
        faces.append(
            {
                "family": family.group(1),
                "weight": weight.group(1),
                "url": url.group(1),
                "range": urange,
                "subset": subset,
            }
        )
    return faces


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    css = fetch_css(FAMILIES)
    faces = [f for f in parse_faces(css) if f["subset"] in KEEP_SUBSETS]
    if not faces:
        sys.exit("no matching @font-face blocks (latin/vietnamese) returned")

    rules = []
    for f in faces:
        slug = f["family"].lower().replace(" ", "-")
        name = f"{slug}-{f['weight']}-{f['subset']}.woff2"
        target = OUT_DIR / name
        if not target.exists():
            r = requests.get(f["url"], headers={"User-Agent": UA}, timeout=60)
            r.raise_for_status()
            target.write_bytes(r.content)
        rules.append(
            "@font-face {\n"
            f"  font-family: '{f['family']}';\n"
            "  font-style: normal;\n"
            f"  font-weight: {f['weight']};\n"
            "  font-display: swap;\n"
            f"  src: url('/fonts/{name}') format('woff2');\n"
            f"  unicode-range: {f['range']};\n"
            "}"
        )
        print(f"{name:44s} {target.stat().st_size/1024:6.1f} KB  ({f['subset']})")

    (OUT_DIR / "fonts.css").write_text("\n".join(rules), encoding="utf-8")
    print(f"\nwrote {OUT_DIR / 'fonts.css'} ({len(rules)} faces)")


if __name__ == "__main__":
    main()
