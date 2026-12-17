"""Audit numerical claims, cross-references, figures, and forbidden strings across RoutePick documents.

Why this script exists:
    Submission documents (report Markdown, defence slides HTML, Q&A guide, video
    script, and README) quote over two hundred numbers from frozen v1 and v2
    evaluations. Hand-editing multiple documents risks silent drift, broken
    table/figure numbering, missing image files, or leftover placeholders such
    as [[SO_TRANG]] and [CẦN TRÍCH DẪN]. This deterministic CLI checks all
    registered claims (in both Vietnamese comma-decimal and English dot-decimal
    notation), detects conflicting nearby numbers in matching contexts, scans
    for forbidden phrases, validates figure paths and table/figure/citation
    numbering, and writes machine-readable JSON plus a human-readable Markdown
    audit report.

Usage:
    python scripts/audit_numbers.py \
        --expected-vku-pages 87 --expected-std-pages 85 --expected-slides 16
"""
from __future__ import annotations

import argparse
import glob
import html
import json
import re
import subprocess
import sys
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

ROOT = Path(__file__).resolve().parent.parent

ALLOWED_LATEX_COMMANDS = {
    r"\times", r"\ge", r"\le", r"\in", r"\to", r"\sum",
    r"\min", r"\max", r"\arg", r"\tau", r"\phi", r"\varphi", r"\rho", r"\cdot",
    r"\mid", r"\Rightarrow", r"\iff", r"\dots", r"\hat", r"\mathbb",
    r"\left", r"\right", r"\log", r"\dfrac", r"\big", r"\qquad", r"\bar",
    r"\frac",
}

GRAPH_NODES = {
    "can_tho": 17204,
    "nha_trang": 18505,
    "da_nang": 24576,
    "hue": 26075,
    "hai_phong": 30513,
    "ha_noi": 50909,
    "ho_chi_minh": 82451,
    "ha_noi_big": 116073,
    "vn_north": 297114,
}


def git_head_commit() -> str:
    try:
        res = subprocess.run(
            ["git", "rev-parse", "HEAD"],
            cwd=ROOT,
            check=True,
            capture_output=True,
            text=True,
        )
        return res.stdout.strip()
    except Exception:
        return "unknown"


def clean_html_text(raw_html: str) -> str:
    """Strip embedded base64 assets, style/script blocks, and HTML tags, then unescape entities."""
    s = re.sub(r"data:[^\"'\s>]+", "DATA_URI", raw_html)
    s = re.sub(r"<style\b[^>]*>.*?</style>", " ", s, flags=re.I | re.S)
    s = re.sub(r"<script\b[^>]*>.*?</script>", " ", s, flags=re.I | re.S)
    s = re.sub(r"<br\s*/?>", "\n", s, flags=re.I)
    s = re.sub(r"</(?:p|li|tr|div|section|h1|h2|h3|table)>", "\n", s, flags=re.I)
    s = re.sub(r"</(?:td|th)>", " | ", s, flags=re.I)
    s = re.sub(r"<[^>]+>", "", s)
    s = html.unescape(s)
    s = s.replace("\u00a0", " ")
    # Remove combining circumflex differences e.g. T + \u0302 -> T̂
    lines = [re.sub(r"[ \t]{2,}", " ", ln).strip() for ln in s.splitlines()]
    return "\n".join(ln for ln in lines if ln)


def text_variants(txt: str) -> list[str]:
    """Generate equivalent Vietnamese (comma) and English (dot) surface forms for a claim text."""
    s = txt.strip()
    forms = {s, s.replace(",", "."), s.replace(".", ",")}
    expanded: set[str] = set()
    for f in forms:
        for mult in ("×", "x"):
            f1 = f.replace("×", mult) if "×" in f else (f[:-1] + mult if f.endswith("x") and len(f) > 1 and f[-2].isdigit() else f)
            for minus in ("-", "−", "–"):
                expanded.add(f1.replace("-", minus).replace("−", minus))
    expanded |= forms
    return sorted(expanded, key=len, reverse=True)


def load_claims(root: Path) -> list[dict[str, Any]]:
    files = [root / "docs/results/claims.json"]
    files.extend(sorted(Path(p) for p in glob.glob(str(root / "docs/results/claims_report_*.json"))))
    slides_claim = root / "docs/results/claims_slides.json"
    if slides_claim.exists():
        files.append(slides_claim)

    all_claims: list[dict[str, Any]] = []
    for fp in files:
        if not fp.exists():
            continue
        items = json.loads(fp.read_text(encoding="utf-8"))
        rel = fp.relative_to(root).as_posix()
        for item in items:
            entry = dict(item)
            entry["claim_file"] = rel
            all_claims.append(entry)
    return all_claims


def check_claims(claims: list[dict[str, Any]], docs: dict[str, str]) -> dict[str, Any]:
    target_four = ("docs/BAO_CAO_RoutePick.md", "docs/SLIDES_RoutePick.html", "docs/QA_BAO_VE.md", "README.md")
    records: list[dict[str, Any]] = []
    missing_four: list[dict[str, Any]] = []
    missing_primary: list[dict[str, Any]] = []

    for c in claims:
        forms = text_variants(str(c["text"]))
        found_in: list[str] = []
        for doc_name, content in docs.items():
            if any(f in content for f in forms):
                found_in.append(doc_name)

        found_in_four = [d for d in found_in if d in target_four]
        cf = c["claim_file"]
        cid = str(c["id"])
        if cf.endswith("claims_slides.json"):
            primary_expected = "docs/VIDEO_KICHBAN.md" if cid.startswith("video_") else "docs/SLIDES_RoutePick.html"
        else:
            primary_expected = "docs/BAO_CAO_RoutePick.md"

        primary_ok = primary_expected in found_in
        four_ok = len(found_in_four) > 0

        rec = {
            "claim_file": cf,
            "id": cid,
            "value": c.get("value"),
            "text": c.get("text"),
            "source": c.get("source"),
            "primary_expected": primary_expected,
            "primary_ok": primary_ok,
            "found_in_target_four": found_in_four,
            "found_in_all": found_in,
        }
        records.append(rec)
        if not four_ok:
            missing_four.append(rec)
        if not primary_ok:
            missing_primary.append(rec)

    return {
        "total_claims": len(records),
        "missing_in_target_four_count": len(missing_four),
        "missing_in_primary_count": len(missing_primary),
        "missing_in_target_four": missing_four,
        "missing_in_primary": missing_primary,
        "records": records,
    }


def parse_vn_or_en_floats(line: str) -> list[float]:
    vals: list[float] = []
    for m in re.finditer(r"(?<![A-Za-z0-9_])([+−-]?\d+(?:[.,]\d+)?)(?![A-Za-z0-9_])", line):
        raw = m.group(1).replace("−", "-")
        # Ignore 3-digit thousand-grouped integers like 24.576 or 116.073 when matching decimals near 1.0
        if re.fullmatch(r"-?\d{1,3}\.\d{3}", raw) and abs(int(raw.split(".")[0])) >= 2:
            vals.append(float(raw.replace(".", "")))
        vals.append(float(raw.replace(",", ".")))
    return vals


def collect_json_floats(obj: Any, out: set[float]) -> None:
    if isinstance(obj, bool) or obj is None:
        return
    if isinstance(obj, (int, float)):
        f = float(obj)
        for nd in (1, 2, 3, 4):
            out.add(round(f, nd))
    elif isinstance(obj, dict):
        for v in obj.values():
            collect_json_floats(v, out)
    elif isinstance(obj, list):
        for v in obj:
            collect_json_floats(v, out)


def load_authoritative_floats(root: Path, claims: list[dict[str, Any]]) -> set[float]:
    known: set[float] = set()
    for c in claims:
        collect_json_floats(c.get("value"), known)
    authoritative_jsons = [
        "docs/results/RESULTS_FINAL_V2.json",
        "docs/results/holdout_results.json",
        "docs/results/ablation_v2.json",
        "docs/results/label_quality.json",
        "docs/results/overhead_v2.json",
        "docs/results/weight_regime.json",
        "docs/results/gate_dev.json",
        "docs/results/logo_dev.json",
        "docs/results/breakeven_dev.json",
    ]
    for rel in authoritative_jsons:
        fp = root / rel
        if fp.exists():
            try:
                collect_json_floats(json.loads(fp.read_text(encoding="utf-8")), known)
            except Exception:
                pass
    # Also include documented session_drift S01 ratios
    drift_md = root / "docs/results/session_drift.md"
    if drift_md.exists():
        for num in parse_vn_or_en_floats(drift_md.read_text(encoding="utf-8")):
            for nd in (1, 2, 3, 4):
                known.add(round(num, nd))
    return known


def vku_body_pages(root: Path) -> int:
    """Count the consecutive Arabic folios between the Roman-numbered sections."""
    from pypdf import PdfReader

    pdf = PdfReader(root / "docs/BAO_CAO_RoutePick_VKU.pdf")
    folios = []
    for page in pdf.pages:
        header = page.extract_text()[:180]
        match = re.search(r"\bTrang[ \t]+(\d+)[ \t]*$", header, re.M)
        if match:
            folios.append(int(match[1]))
    if not folios or folios != list(range(1, len(folios) + 1)):
        raise ValueError("VKU body page numbering is missing or discontinuous")
    return len(folios)


def check_contextual_conflicts(
    root: Path,
    claims: list[dict[str, Any]],
    docs: dict[str, str],
    expected_vku_pages: int | None,
    expected_std_pages: int | None,
    expected_slides: int,
) -> list[dict[str, Any]]:
    conflicts: list[dict[str, Any]] = []
    target_four = ("docs/BAO_CAO_RoutePick.md", "docs/SLIDES_RoutePick.html", "docs/QA_BAO_VE.md", "README.md")

    known_floats = load_authoritative_floats(root, claims)

    # 1. Stale Slide 2 / v1 Table 3.1 win-share numbers (2% / 55% / 43% on ha_noi_big)
    stale_win_re = re.compile(r"\b55(?:[.,]0)?%\b.*\b43(?:[.,]0)?%\b|\b2\s*/\s*55\s*/\s*43\b", re.I)
    for doc_name in target_four:
        for idx, line in enumerate(docs[doc_name].splitlines(), 1):
            if stale_win_re.search(line):
                conflicts.append({
                    "type": "stale_win_share_116k",
                    "doc": doc_name,
                    "line": idx,
                    "detail": "Stale v1 1k/3k mixed win share (55% / 43%) instead of 82,5% / 15,7%",
                    "snippet": line.strip()[:160],
                })

    # 2. Slide count mentions
    for doc_name in target_four:
        for idx, line in enumerate(docs[doc_name].splitlines(), 1):
            for m in re.finditer(r"\b(\d+)\s*slide[s]?\b", line, flags=re.I):
                n = int(m.group(1))
                # Ignore "Slide 1", "16:9 slide"
                prefix = line[max(0, m.start() - 6):m.start()]
                if "16:9" in prefix or n == 1:
                    continue
                if n != expected_slides:
                    conflicts.append({
                        "type": "slide_count_mismatch",
                        "doc": doc_name,
                        "line": idx,
                        "detail": f"Mentions '{m.group(0)}' but SLIDES_RoutePick.html has {expected_slides} slides",
                        "snippet": line.strip()[:160],
                    })

    # 3. Keep the numbered body separate from the total physical page counts.
    body_pages = None
    allowed_pages: set[int] = set()
    if expected_vku_pages is not None:
        allowed_pages.add(expected_vku_pages)
    if expected_std_pages is not None:
        allowed_pages.add(expected_std_pages)

    for doc_name in target_four:
        for idx, line in enumerate(docs[doc_name].splitlines(), 1):
            for m in re.finditer(r"\b(\d+)\s*trang\b", line, flags=re.I):
                n = int(m.group(1))
                if "BAO_CAO_RoutePick_VKU" in line and re.match(
                    r"\s+nội dung chính\b", line[m.end():], re.I
                ):
                    if body_pages is None:
                        body_pages = vku_body_pages(root)
                    span = re.search(r"đánh số\s+(\d+)\s*[–-]\s*(\d+)", line[m.end():])
                    if n != body_pages or (span and (int(span[1]), int(span[2])) != (1, body_pages)):
                        conflicts.append({
                            "type": "body_page_count_mismatch", "doc": doc_name, "line": idx,
                            "detail": f"Expected VKU main text numbered 1–{body_pages}",
                            "snippet": line[m.start():m.start() + 160],
                        })
                    continue
                # Ignore small generic phrases like "1 trang" (1-page summary)
                if n <= 3:
                    continue
                if allowed_pages and n not in allowed_pages:
                    conflicts.append({
                        "type": "page_count_mismatch",
                        "doc": doc_name,
                        "line": idx,
                        "detail": f"Mentions '{m.group(0)}' which does not match actual PDF page counts {sorted(allowed_pages)}",
                        "snippet": line.strip()[:160],
                    })
                elif not allowed_pages and n in {31, 38}:
                    conflicts.append({
                        "type": "stale_page_count",
                        "doc": doc_name,
                        "line": idx,
                        "detail": f"Mentions stale v1 page count '{m.group(0)}'",
                        "snippet": line.strip()[:160],
                    })

    # 4. Graph node count consistency whenever exact 5/6-digit node count sits next to a graph name
    graph_aliases = {
        "can_tho": [r"can_tho", r"Cần Thơ", r"Can Tho"],
        "nha_trang": [r"nha_trang", r"Nha Trang"],
        "da_nang": [r"da_nang", r"Đà Nẵng", r"Da Nang"],
        "hue": [r"\bhue\b", r"\bHuế\b", r"\bHue\b"],
        "hai_phong": [r"hai_phong", r"Hải Phòng", r"Hai Phong"],
        "ha_noi": [r"`ha_noi`"],
        "ho_chi_minh": [r"ho_chi_minh", r"Hồ Chí Minh", r"TP\.HCM", r"Ho Chi Minh"],
        "ha_noi_big": [r"ha_noi_big", r"Hà Nội mở rộng", r"Ha Noi ext"],
        "vn_north": [r"vn_north", r"Bắc Bộ", r"Northern VN"],
    }
    valid_node_counts = set(GRAPH_NODES.values())
    for doc_name in target_four:
        for idx, line in enumerate(docs[doc_name].splitlines(), 1):
            if "|" not in line:
                continue
            cells = [c.strip() for c in line.strip().strip("|").split("|")]
            if len(cells) < 2:
                continue
            first_cell = cells[0]
            matched_slugs = [
                slug for slug, pats in graph_aliases.items()
                if any(re.search(p, first_cell) for p in pats)
            ]
            if len(matched_slugs) == 1:
                slug = matched_slugs[0]
                expected_n = GRAPH_NODES[slug]
                # Check if second cell is an exact node count integer
                sec = cells[1].replace("*", "").strip()
                m_num = re.fullmatch(r"(\d{2,3})[.,](\d{3})", sec)
                if m_num:
                    actual_n = int(m_num.group(1) + m_num.group(2))
                    if actual_n != expected_n and actual_n not in valid_node_counts:
                        conflicts.append({
                            "type": "graph_node_count_conflict",
                            "doc": doc_name,
                            "line": idx,
                            "detail": f"Row for {slug} shows {actual_n} nodes instead of {expected_n}",
                            "snippet": line.strip()[:160],
                        })

    # 5. Nearby off-by-last-digit decimal drift detector on graph/metric anchored lines
    anchor_map = {
        "da_nang": ("da_nang", "Đà Nẵng", "Da Nang"),
        "ha_noi_big": ("ha_noi_big", "Hà Nội mở rộng", "Ha Noi ext"),
        "vn_north": ("vn_north", "Bắc Bộ", "Northern VN"),
        "hai_phong": ("hai_phong", "Hải Phòng", "Hai Phong"),
        "ho_chi_minh": ("ho_chi_minh", "Hồ Chí Minh", "TP.HCM", "Ho Chi Minh"),
    }
    for c in claims:
        val = c.get("value")
        if not isinstance(val, float) or val == int(val) or not (0.5 <= abs(val) <= 10.0):
            continue
        cid = str(c["id"])
        anchors = None
        for slug, names in anchor_map.items():
            if slug in cid:
                anchors = names
                break
        if not anchors:
            continue
        for doc_name in target_four:
            for idx, line in enumerate(docs[doc_name].splitlines(), 1):
                if not any(a in line for a in anchors):
                    continue
                for num in parse_vn_or_en_floats(line):
                    diff = abs(num - val)
                    if 0.0006 <= diff <= 0.0025 and round(num, 4) not in known_floats and round(num, 3) not in known_floats:
                        # Ignore CI bracket endpoints [x; y]
                        if re.search(rf"\[[^\]]*{re.escape(f'{num:.3f}'.replace('.', ','))}[^\]]*\]", line) or re.search(
                            rf"\[[^\]]*{re.escape(f'{num:.3f}')}[^\]]*\]", line
                        ):
                            continue
                        conflicts.append({
                            "type": "nearby_number_drift",
                            "doc": doc_name,
                            "line": idx,
                            "detail": f"Found {num} near context of {cid} (expected {val})",
                            "snippet": line.strip()[:160],
                        })

    return conflicts


def check_forbidden_strings(docs: dict[str, str]) -> list[dict[str, Any]]:
    violations: list[dict[str, Any]] = []
    check_docs = ("docs/BAO_CAO_RoutePick.md", "docs/SLIDES_RoutePick.html", "docs/QA_BAO_VE.md", "README.md", "docs/VIDEO_KICHBAN.md")

    simple_rules = [
        ("garbage_minutes_ago", re.compile(r"\b\d*\s*minutes ago\b", re.I), "UI garbage 'minutes ago'"),
        ("garbage_private_unicode", re.compile(r"[\uE000-\uF8FF]"), "Private-use Unicode garbage glyph"),
        ("forbidden_ai4life", re.compile(r"AI4Life", re.I), "Forbidden string 'AI4Life'"),
        ("forbidden_dinh_luat", re.compile(r"định luật", re.I), "Forbidden term 'định luật'"),
        ("inaccurate_city_graph", re.compile(r"đồ thị (?:của |cả )?thành phố", re.I), "Inaccurate phrase 'đồ thị (của/cả) thành phố'"),
        ("unresolved_table_placeholder", re.compile(r"\[\[Bảng\s*\?\]\]", re.I), "Unresolved placeholder '[[Bảng ?]]'"),
        ("unresolved_citation_placeholder", re.compile(r"\[CẦN TRÍCH DẪN\]|\[CẦN BỔ SUNG\]", re.I), "Unresolved citation/content placeholder"),
        ("unresolved_page_placeholder", re.compile(r"\[\[SO_TRANG\]\]", re.I), "Unresolved page count placeholder '[[SO_TRANG]]'"),
        ("unresolved_double_bracket", re.compile(r"\[\["), "Unresolved '[[' placeholder"),
    ]

    haversine_weight_re = re.compile(
        r"(?:trọng số(?:\s+cạnh)?\s*(?:là|=|:)?\s*haversine|edge\s+weights?\s*(?:are|is|=)\s*haversine)",
        re.I,
    )

    for doc_name in check_docs:
        content = docs.get(doc_name, "")
        for idx, line in enumerate(content.splitlines(), 1):
            for rule_id, pat, desc in simple_rules:
                if pat.search(line):
                    violations.append({
                        "rule": rule_id,
                        "doc": doc_name,
                        "line": idx,
                        "description": desc,
                        "snippet": line.strip()[:160],
                    })
            if haversine_weight_re.search(line):
                violations.append({
                    "rule": "inaccurate_haversine_weight",
                    "doc": doc_name,
                    "line": idx,
                    "description": "Inaccurate claim that edge weights are haversine (edge weights are pyrosm length)",
                    "snippet": line.strip()[:160],
                })

    # Check LaTeX commands in BAO_CAO_RoutePick.md against build_vku_report.py LATEX table
    bc = docs.get("docs/BAO_CAO_RoutePick.md", "")
    for idx, line in enumerate(bc.splitlines(), 1):
        for cmd in re.findall(r"\\[A-Za-z]+", line):
            if cmd not in ALLOWED_LATEX_COMMANDS:
                violations.append({
                    "rule": "unsupported_latex_command",
                    "doc": "docs/BAO_CAO_RoutePick.md",
                    "line": idx,
                    "description": f"LaTeX command '{cmd}' is not mapped in build_vku_report.py and will be stripped in DOCX/PDF",
                    "snippet": line.strip()[:160],
                })

    return violations


def check_figures_tables_citations(root: Path) -> dict[str, Any]:
    issues: list[dict[str, Any]] = []
    bc_path = root / "docs/BAO_CAO_RoutePick.md"
    bc = bc_path.read_text(encoding="utf-8")
    readme = (root / "README.md").read_text(encoding="utf-8")
    slides_raw = (root / "docs/SLIDES_RoutePick.html").read_text(encoding="utf-8")

    # 1. Image existence in BAO_CAO and README + slides missing markers
    fig_checked = 0
    for doc_rel, text, base_dir in (
        ("docs/BAO_CAO_RoutePick.md", bc, root / "docs"),
        ("README.md", readme, root),
    ):
        for idx, line in enumerate(text.splitlines(), 1):
            for m in re.finditer(r"!\[([^\]]*)\]\(([^)]+)\)", line):
                fig_checked += 1
                alt, rel = m.group(1), m.group(2).strip()
                target = (base_dir / rel).resolve()
                if not target.exists():
                    issues.append({
                        "type": "missing_image_file",
                        "doc": doc_rel,
                        "line": idx,
                        "detail": f"Image '{rel}' (alt='{alt[:50]}') does not exist at {target}",
                    })

    if 'class="missing"' in slides_raw or "missing]</div>" in slides_raw:
        issues.append({
            "type": "missing_slide_image",
            "doc": "docs/SLIDES_RoutePick.html",
            "line": 0,
            "detail": "SLIDES_RoutePick.html contains a missing image placeholder",
        })

    # 2. Table definitions, consecutive numbering, appendix ordering, and cross-references
    table_defs: list[tuple[str, int]] = []
    for idx, line in enumerate(bc.splitlines(), 1):
        for m in re.finditer(r"\*\*Bảng ((?:\d+|[A-Z])\.\d+)\.\*\*", line):
            table_defs.append((m.group(1), idx))

    fig_defs: list[tuple[str, int]] = []
    for idx, line in enumerate(bc.splitlines(), 1):
        for m in re.finditer(r"!\[Hình (\d+\.\d+)\.", line):
            fig_defs.append((m.group(1), idx))

    # Check consecutive numbering per prefix and monotonic prefix order
    seen_prefixes: list[str] = []
    by_prefix: dict[str, list[int]] = {}
    for tid, idx in table_defs:
        pref, num_s = tid.split(".")
        if pref not in by_prefix:
            seen_prefixes.append(pref)
            by_prefix[pref] = []
        by_prefix[pref].append(int(num_s))

    for pref, nums in by_prefix.items():
        expected_seq = list(range(1, len(nums) + 1))
        if nums != expected_seq:
            issues.append({
                "type": "non_consecutive_tables",
                "doc": "docs/BAO_CAO_RoutePick.md",
                "line": 0,
                "detail": f"Tables in chapter/appendix '{pref}' numbered {nums}, expected {expected_seq}",
            })

    letter_prefixes = [p for p in seen_prefixes if p.isalpha()]
    if letter_prefixes != sorted(letter_prefixes):
        issues.append({
            "type": "appendix_table_order",
            "doc": "docs/BAO_CAO_RoutePick.md",
            "line": 0,
            "detail": f"Appendix tables appear in out-of-order sequence {letter_prefixes} instead of {sorted(letter_prefixes)}",
        })

    # Also check appendix heading order (PHỤ LỤC A, B, C)
    app_headings = re.findall(r"^##\s+PHỤ LỤC\s+([A-Z])\b", bc, flags=re.M)
    if app_headings != sorted(app_headings):
        issues.append({
            "type": "appendix_heading_order",
            "doc": "docs/BAO_CAO_RoutePick.md",
            "line": 0,
            "detail": f"Appendix headings appear in order {app_headings} instead of {sorted(app_headings)}",
        })

    fig_by_prefix: dict[str, list[int]] = {}
    for fid, idx in fig_defs:
        pref, num_s = fid.split(".")
        fig_by_prefix.setdefault(pref, []).append(int(num_s))
    for pref, nums in fig_by_prefix.items():
        expected_seq = list(range(1, len(nums) + 1))
        if nums != expected_seq:
            issues.append({
                "type": "non_consecutive_figures",
                "doc": "docs/BAO_CAO_RoutePick.md",
                "line": 0,
                "detail": f"Figures in chapter '{pref}' numbered {nums}, expected {expected_seq}",
            })

    defined_tables = {t[0] for t in table_defs}
    defined_figs = {f[0] for f in fig_defs}
    ref_tables = set(re.findall(r"\bBảng ((?:\d+|[A-Z])\.\d+)\b", bc))
    ref_figs = set(re.findall(r"\bHình (\d+\.\d+)\b", bc))

    for undef_t in sorted(ref_tables - defined_tables):
        issues.append({
            "type": "undefined_table_reference",
            "doc": "docs/BAO_CAO_RoutePick.md",
            "line": 0,
            "detail": f"Reference to 'Bảng {undef_t}' has no matching caption definition",
        })
    for undef_f in sorted(ref_figs - defined_figs):
        issues.append({
            "type": "undefined_figure_reference",
            "doc": "docs/BAO_CAO_RoutePick.md",
            "line": 0,
            "detail": f"Reference to 'Hình {undef_f}' has no matching image definition",
        })

    for tid, idx in table_defs:
        if len(re.findall(rf"\bBảng {re.escape(tid)}\b", bc)) < 2:
            issues.append({
                "type": "unreferenced_table",
                "doc": "docs/BAO_CAO_RoutePick.md",
                "line": idx,
                "detail": f"'Bảng {tid}' is defined but never cited in the prose",
            })
    for fid, idx in fig_defs:
        if len(re.findall(rf"\bHình {re.escape(fid)}\b", bc)) < 2:
            issues.append({
                "type": "unreferenced_figure",
                "doc": "docs/BAO_CAO_RoutePick.md",
                "line": idx,
                "detail": f"'Hình {fid}' is defined but never cited in the prose",
            })

    # 3. Bibliography citations [1]..[N]
    parts = bc.split("## TÀI LIỆU THAM KHẢO")
    if len(parts) == 2:
        before_ref, after_ref = parts
        ref_sec = re.split(r"\n##\s+PHỤ LỤC", after_ref)[0]
        app_sec = after_ref[len(ref_sec):]
        prose_all = before_ref + "\n" + app_sec
        defined_cites = [int(x) for x in re.findall(r"^\[(\d+)\]", ref_sec, flags=re.M)]
        expected_cites = list(range(1, len(defined_cites) + 1))
        if defined_cites != expected_cites:
            issues.append({
                "type": "non_consecutive_bibliography",
                "doc": "docs/BAO_CAO_RoutePick.md",
                "line": 0,
                "detail": f"Bibliography numbered {defined_cites}, expected {expected_cites}",
            })
        used_cites = {int(x) for x in re.findall(r"\[(\d+)\]", prose_all)}
        for unused in sorted(set(defined_cites) - used_cites):
            issues.append({
                "type": "unused_bibliography_item",
                "doc": "docs/BAO_CAO_RoutePick.md",
                "line": 0,
                "detail": f"Bibliography entry [{unused}] is never cited in the report body",
            })
        for undef_c in sorted(used_cites - set(defined_cites)):
            issues.append({
                "type": "undefined_bibliography_citation",
                "doc": "docs/BAO_CAO_RoutePick.md",
                "line": 0,
                "detail": f"Citation [{undef_c}] in body has no entry in TÀI LIỆU THAM KHẢO",
            })

    return {
        "images_checked": fig_checked,
        "defined_tables": [t[0] for t in table_defs],
        "defined_figures": [f[0] for f in fig_defs],
        "issues_count": len(issues),
        "issues": issues,
    }


DEFAULT_S15_FIXES: list[dict[str, str]] = [
    {
        "location": "docs/BAO_CAO_RoutePick.md:115 (Ch1 Mục 1.3)",
        "issue": "Còn thẻ giữ chỗ `[CẦN TRÍCH DẪN]` và mục tài liệu tham khảo `[16]` (Smith-Miles & Lopes, 2012) chưa được trích dẫn trong nội dung.",
        "fix": "Thay `[2][5][11] [CẦN TRÍCH DẪN]` thành `[2][5][11][16]`; xác nhận đủ 16/16 tài liệu tham khảo đều được trích dẫn.",
    },
    {
        "location": "docs/BAO_CAO_RoutePick.md:295 (Ch2 Mục 2.8)",
        "issue": "Biểu thức `$θ = +\\infty$` dùng lệnh `\\infty` không có trong bảng ánh xạ `LATEX` của `build_vku_report.py` và `build_report_docx.py` nên bị xoá trắng khi xuất DOCX/PDF.",
        "fix": "Đổi `\\infty` thành ký tự Unicode `∞` (`$θ = +∞$`) để hiển thị chính xác trong cả Markdown lẫn DOCX/PDF.",
    },
    {
        "location": "docs/BAO_CAO_RoutePick.md (cuối tệp)",
        "issue": "Thứ tự phụ lục là `PHỤ LỤC A → PHỤ LỤC C → PHỤ LỤC B`, làm Danh mục bảng xếp ngược `C.1` trước `B.1, B.2`.",
        "fix": "Chuyển toàn bộ khối `## PHỤ LỤC B. DANH SÁCH ĐẶC TRƯNG` lên ngay trước `## PHỤ LỤC C. TRỌNG SỐ THỜI GIAN: THÍ NGHIỆM BỔ SUNG`.",
    },
    {
        "location": "docs/BAO_CAO_RoutePick.md (Mục 3.3, Kết luận, Phụ lục B)",
        "issue": "`Hình 3.1`, `Hình 3.2`, `Bảng 4.1`, `Bảng B.1` và `Bảng B.2` có chú thích nhưng chưa có câu dẫn nêu rõ số hiệu trong lời văn.",
        "fix": "Bổ sung câu dẫn học thuật ngắn nêu tường minh `Hình 3.1`, `Hình 3.2`, `Bảng 4.1`, `Bảng B.1` và `Bảng B.2` ngay trước mỗi hình/bảng.",
    },
    {
        "location": "docs/BAO_CAO_RoutePick.md (Bảng 4.1)",
        "issue": "Còn thẻ giữ chỗ số trang `[[SO_TRANG]]` chờ bản dựng PDF cuối.",
        "fix": "Đếm số trang thật bằng `pypdf` (`BAO_CAO_RoutePick_VKU.pdf`: 87 trang, `BAO_CAO_RoutePick.pdf`: 85 trang), thay `[[SO_TRANG]]` bằng `87` và dựng lại cả hai bộ DOCX/PDF.",
    },
    {
        "location": "docs/QA_BAO_VE.md:118,132,133",
        "issue": "Còn chuỗi cấm `\"định luật\"` (trong câu phủ định/cảnh báo) và cụm `\"Đồ thị cả thành phố\"` trong mục câu không nên nói.",
        "fix": "Diễn đạt lại sang `\"quy luật phổ quát\"`, `\"quy luật bất biến về hoà vốn\"` và `\"Mạng đường trọn vẹn toàn địa giới Hà Nội / TP.HCM\"` giữ nguyên ý cảnh báo phản biện và đạt 0 chuỗi cấm.",
    },
    {
        "location": "README.md:32,125,126 và toàn văn",
        "issue": "Ghi sai `trọng số haversine` (trọng số cạnh thực là `length` từ `pyrosm`), số trang cũ `31 trang`, số slide cũ `15 slide`, thiếu bảng kết quả v2, thiếu danh sách 9 vùng, thiếu `tests/` và lệnh chạy v2.",
        "fix": "Cập nhật trọng số cạnh, bảng v1 đóng băng và v2 bảo thủ cho 7 vùng hoạt động trong 9 vùng khảo sát, `87`/`85` trang, `16 slide`, `tests/`, lệnh chạy v2 (Phụ lục A) và 4 URL demo.",
    },
    {
        "location": "README.md:149 và scripts/audit_numbers.py",
        "issue": "Bộ kiểm toán so sánh 68 trang nội dung chính với tổng số trang của cả tệp PDF.",
        "fix": "Giữ nguyên README. Đối chiếu riêng dãy số trang Ả Rập bằng pypdf. Mở đầu đến hết Kết luận chiếm trang PDF 9–76, đánh số 1–68 trong bản VKU 87 trang.",
    },
    {
        "location": "Báo cáo, Bảng 3.3, 3.6, 3.9 và phần thảo luận",
        "issue": "Một số câu dẫn và chú thích gán phép đo thời gian hoặc kết quả hold2 cho cả chín vùng khảo sát.",
        "fix": "Phân biệt 9 đồ thị đã dựng (Bảng 2.1 và 3.1), 4 vùng có hold1 và 7 vùng đo thời gian, chấm hold2 và hold2u. Giữ các dòng ghi lý do loại Cần Thơ và Nha Trang. Đối chiếu với new_graphs_summary.md và RESULTS_FINAL_V2.json.",
    },
    {
        "location": "Tóm tắt, Kết luận, Bảng 4.1, README, QA và slide",
        "issue": "Mô tả ngưỡng 25.000 đỉnh cho cả bảy vùng hoạt động mâu thuẫn với Đà Nẵng (24.576 đỉnh).",
        "fix": "Nêu rõ ngưỡng chỉ áp dụng cho năm vùng mới. Bốn vùng cũ và ba vùng mới được giữ lại theo ml.graphs.ALL. Dựng lại slide từ scripts/build_slides.py.",
    },
    {
        "location": "Báo cáo, câu dẫn Bảng 3.10 và Hình 3.5",
        "issue": "Câu dẫn kết thúc bằng số hiệu hình khiến danh mục VKU trỏ đến trang 42 thay vì chú thích ở trang 43.",
        "fix": "Tách câu dẫn Hình 3.5 trên dev khỏi Bảng 3.10 trên hold2, dựng lại và đối chiếu số trang của từng chú thích với danh mục.",
    },
]


def render_markdown_report(
    payload: dict[str, Any],
    fixed_history: list[dict[str, str]] | None = None,
) -> str:
    claims_res = payload["claims"]
    conflicts = payload["contextual_conflicts"]
    forbidden = payload["forbidden_violations"]
    struct = payload["structure"]
    total_remaining = (
        claims_res["missing_in_target_four_count"]
        + claims_res["missing_in_primary_count"]
        + len(conflicts)
        + len(forbidden)
        + struct["issues_count"]
    )

    lines = [
        "# Báo cáo kiểm toán số liệu và tính nhất quán tài liệu (S15)",
        "",
        f"- **Thời điểm chạy:** `{payload['timestamp_utc']}`",
        f"- **Commit kiểm toán:** `{payload['git_commit']}`",
        f"- **Lệnh tái lập:** `{payload['command']}`",
        f"- **Tổng số mục số liệu (`claims`) đã đối chiếu:** **{claims_res['total_claims']}** mục "
        f"(`claims.json`, `claims_report_a/b/c.json`, `claims_slides.json`)",
        f"- **Tổng số vấn đề chưa giải quyết còn lại:** **{total_remaining}**",
        "",
        "## 1. Tổng hợp kết quả kiểm toán tự động",
        "",
        "| Hạng mục kiểm toán | Tổng kiểm tra | Lỗi còn lại | Kết luận |",
        "|---|---:|---:|---|",
        f"| Khớp chuỗi số liệu (dấu phẩy & dấu chấm) trên 4 tài liệu chính | {claims_res['total_claims']} mục | "
        f"{claims_res['missing_in_target_four_count']} | {'ĐẠT' if claims_res['missing_in_target_four_count'] == 0 else 'CÒN LỖI'} |",
        f"| Khớp chuỗi số liệu tại tài liệu gốc (`primary`) | {claims_res['total_claims']} mục | "
        f"{claims_res['missing_in_primary_count']} | {'ĐẠT' if claims_res['missing_in_primary_count'] == 0 else 'CÒN LỖI'} |",
        f"| Kiểm tra lệch số lân cận / sai ngữ cảnh (số trang, số slide, đỉnh, tỉ lệ thắng) | 4 tài liệu | "
        f"{len(conflicts)} | {'ĐẠT' if len(conflicts) == 0 else 'CÒN LỖI'} |",
        f"| Quét chuỗi cấm, thẻ giữ chỗ (`[[SO_TRANG]]`, `[CẦN TRÍCH DẪN]`, v.v.) và lệnh LaTeX | 5 tài liệu | "
        f"{len(forbidden)} | {'ĐẠT' if len(forbidden) == 0 else 'CÒN LỖI'} |",
        f"| Tệp hình ảnh, đánh số & tham chiếu chéo Bảng ({len(struct['defined_tables'])}) / Hình ({len(struct['defined_figures'])}) / TLTK | "
        f"{struct['images_checked']} ảnh + toàn văn | {struct['issues_count']} | {'ĐẠT' if struct['issues_count'] == 0 else 'CÒN LỖI'} |",
        "",
        "## 2. Bảng các lỗi không nhất quán đã phát hiện và sửa chữa ở S15",
        "",
    ]

    if fixed_history:
        lines.extend([
            "| STT | Tài liệu & Vị trí | Vấn đề phát hiện khi kiểm toán | Cách sửa đã thực hiện | Trạng thái |",
            "|---:|---|---|---|---|",
        ])
        for idx, item in enumerate(fixed_history, 1):
            lines.append(
                f"| {idx} | `{item['location']}` | {item['issue']} | {item['fix']} | **ĐÃ SỬA** |"
            )
    else:
        lines.append("*(Chưa truyền danh mục lịch sử sửa lỗi.)*")

    lines.extend([
        "",
        "## 3. Bảng lỗi còn lại (chưa giải quyết)",
        "",
    ])

    if total_remaining == 0:
        lines.extend([
            "| STT | Hạng mục | Tài liệu | Chi tiết |",
            "|---:|---|---|---|",
            "| — | *(Không còn lỗi)* | Toàn bộ 5 tài liệu | **0 chỗ lệch số liệu chưa giải quyết; 0 chuỗi cấm hay thẻ giữ chỗ còn sót; 0 tham chiếu bảng/hình/ảnh gãy.** |",
        ])
    else:
        lines.extend([
            "| STT | Loại lỗi | Tài liệu & dòng | Chi tiết |",
            "|---:|---|---|---|",
        ])
        n = 0
        for m in claims_res["missing_in_target_four"]:
            n += 1
            lines.append(f"| {n} | `missing_in_4_docs` | `{m['claim_file']}:{m['id']}` | Thiếu `{m['text']}` trong cả 4 tài liệu chính |")
        for m in claims_res["missing_in_primary"]:
            n += 1
            lines.append(f"| {n} | `missing_in_primary` | `{m['primary_expected']}` (`{m['id']}`) | Thiếu `{m['text']}` trong tài liệu gốc |")
        for c in conflicts:
            n += 1
            lines.append(f"| {n} | `{c['type']}` | `{c['doc']}:{c['line']}` | {c['detail']} — `{c['snippet']}` |")
        for v in forbidden:
            n += 1
            lines.append(f"| {n} | `{v['rule']}` | `{v['doc']}:{v['line']}` | {v['description']} — `{v['snippet']}` |")
        for s in struct["issues"]:
            n += 1
            lines.append(f"| {n} | `{s['type']}` | `{s['doc']}:{s['line']}` | {s['detail']} |")

    # Coverage summary per claim file
    lines.extend([
        "",
        "## 4. Độ phủ kiểm chứng theo từng tệp `claims`",
        "",
        "| Tệp `claims` | Số mục | Có trong `BAO_CAO` | Có trong `SLIDES` | Có trong `QA_BAO_VE` | Có trong `README` | Có trong `VIDEO_KICHBAN` |",
        "|---|---:|---:|---:|---:|---:|---:|",
    ])
    by_file: dict[str, list[dict[str, Any]]] = {}
    for r in claims_res["records"]:
        by_file.setdefault(r["claim_file"], []).append(r)
    for cf, recs in by_file.items():
        c_bc = sum(1 for r in recs if "docs/BAO_CAO_RoutePick.md" in r["found_in_all"])
        c_sl = sum(1 for r in recs if "docs/SLIDES_RoutePick.html" in r["found_in_all"])
        c_qa = sum(1 for r in recs if "docs/QA_BAO_VE.md" in r["found_in_all"])
        c_rm = sum(1 for r in recs if "README.md" in r["found_in_all"])
        c_vd = sum(1 for r in recs if "docs/VIDEO_KICHBAN.md" in r["found_in_all"])
        lines.append(f"| `{cf}` | {len(recs)} | {c_bc} | {c_sl} | {c_qa} | {c_rm} | {c_vd} |")

    lines.append("")
    return "\n".join(lines)


def main() -> int:
    ap = argparse.ArgumentParser(description="Audit numerical claims and document consistency across RoutePick.")
    ap.add_argument("--out-json", default="docs/results/audit_report.json", help="Output JSON report path")
    ap.add_argument("--out-md", default="docs/results/audit_report.md", help="Output Markdown report path")
    ap.add_argument("--fixed-log", default="docs/results/audit_fixes.json", help="Optional JSON list of fixes applied")
    ap.add_argument("--expected-vku-pages", type=int, default=None, help="Actual page count of VKU PDF")
    ap.add_argument("--expected-std-pages", type=int, default=None, help="Actual page count of standard PDF")
    ap.add_argument("--expected-slides", type=int, default=16, help="Actual slide count of SLIDES_RoutePick.html")
    ap.add_argument("--strict", action="store_true", help="Exit with code 1 if any unresolved issue remains")
    args = ap.parse_args()

    docs = {
        "docs/BAO_CAO_RoutePick.md": (ROOT / "docs/BAO_CAO_RoutePick.md").read_text(encoding="utf-8"),
        "docs/SLIDES_RoutePick.html": clean_html_text((ROOT / "docs/SLIDES_RoutePick.html").read_text(encoding="utf-8")),
        "docs/QA_BAO_VE.md": (ROOT / "docs/QA_BAO_VE.md").read_text(encoding="utf-8"),
        "README.md": (ROOT / "README.md").read_text(encoding="utf-8"),
        "docs/VIDEO_KICHBAN.md": (ROOT / "docs/VIDEO_KICHBAN.md").read_text(encoding="utf-8"),
    }

    claims = load_claims(ROOT)
    claims_res = check_claims(claims, docs)
    conflicts = check_contextual_conflicts(
        ROOT,
        claims,
        docs,
        expected_vku_pages=args.expected_vku_pages,
        expected_std_pages=args.expected_std_pages,
        expected_slides=args.expected_slides,
    )
    forbidden = check_forbidden_strings(docs)
    struct = check_figures_tables_citations(ROOT)

    fixed_history: list[dict[str, str]] = list(DEFAULT_S15_FIXES)
    fix_path = ROOT / args.fixed_log
    if fix_path.exists():
        fixed_history = json.loads(fix_path.read_text(encoding="utf-8"))

    cmd_parts = ["python", "scripts/audit_numbers.py"]
    if args.expected_vku_pages is not None:
        cmd_parts += ["--expected-vku-pages", str(args.expected_vku_pages)]
    if args.expected_std_pages is not None:
        cmd_parts += ["--expected-std-pages", str(args.expected_std_pages)]
    cmd_parts += ["--expected-slides", str(args.expected_slides)]

    payload = {
        "timestamp_utc": datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"),
        "git_commit": git_head_commit(),
        "command": " ".join(cmd_parts),
        "parameters": {
            "expected_vku_pages": args.expected_vku_pages,
            "expected_std_pages": args.expected_std_pages,
            "expected_slides": args.expected_slides,
        },
        "claims": {k: v for k, v in claims_res.items() if k != "records"},
        "contextual_conflicts": conflicts,
        "forbidden_violations": forbidden,
        "structure": struct,
        "fixed_history": fixed_history,
    }
    # Keep full claim records in JSON as well
    full_json = dict(payload)
    full_json["claims"] = claims_res

    out_json = ROOT / args.out_json
    out_md = ROOT / args.out_md
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_md.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps(full_json, ensure_ascii=False, indent=2), encoding="utf-8")
    out_md.write_text(render_markdown_report(full_json, fixed_history), encoding="utf-8")

    remaining = (
        claims_res["missing_in_target_four_count"]
        + claims_res["missing_in_primary_count"]
        + len(conflicts)
        + len(forbidden)
        + struct["issues_count"]
    )
    print(
        f"Audited {claims_res['total_claims']} claims | "
        f"missing_4={claims_res['missing_in_target_four_count']} | "
        f"missing_primary={claims_res['missing_in_primary_count']} | "
        f"conflicts={len(conflicts)} | forbidden={len(forbidden)} | "
        f"structure={struct['issues_count']} | total_remaining={remaining}"
    )
    return 1 if (args.strict and remaining > 0) else 0


if __name__ == "__main__":
    sys.exit(main())
