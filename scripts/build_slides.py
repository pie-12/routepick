"""Build the English slide deck as a single self-contained HTML file.

Images are embedded as base64 so the file can be copied to a USB stick and
opened offline on the defence machine. Arrow keys / space navigate; printing to
PDF produces one 16:9 slide per page.

Usage:
    python scripts/build_slides.py --out docs/SLIDES_RoutePick.html
"""
from __future__ import annotations

import argparse
import base64
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
FIG = ROOT / "docs" / "figures"


def img(name: str, alt: str = "") -> str:
    path = FIG / name
    if not path.exists():
        return f'<div class="missing">[{name} missing]</div>'
    data = base64.b64encode(path.read_bytes()).decode("ascii")
    return f'<img src="data:image/png;base64,{data}" alt="{alt}">'


FONT_DIR = ROOT / "web" / "public" / "fonts"


def inline_fonts() -> str:
    """Embed the self-hosted woff2 files so the deck works offline with correct
    Vietnamese diacritics (no Google Fonts request at defence time)."""
    css_path = FONT_DIR / "fonts.css"
    if not css_path.exists():
        return ""
    css = css_path.read_text(encoding="utf-8")

    def repl(match):
        name = match.group(1)
        path = FONT_DIR / name
        if not path.exists():
            return match.group(0)
        data = base64.b64encode(path.read_bytes()).decode("ascii")
        return "url(data:font/woff2;base64," + data + ")"

    return re.sub(r"url\('/fonts/([^']+)'\)", repl, css)


SLIDES = [
    # 1 -------------------------------------------------------------------
    dict(
        cls="title",
        html="""
        <div class="kicker">Capstone Project 2 &middot; VKU &middot; 2026</div>
        <h1>RoutePick</h1>
        <div class="sub">Query-level algorithm selection for shortest paths<br>on Vietnamese road networks</div>
        <div class="meta">
          <div>Nguyen Tung Lam &ndash; 23IT138</div>
          <div>Dam Thanh Phuong &ndash; 23IT219</div>
          <div class="muted">Advisor: Dr. Dang Dai Tho &middot; Class 23JIT</div>
        </div>
        """,
    ),
    # 2 -------------------------------------------------------------------
    dict(
        title="No single algorithm is fastest for every query",
        html=f"""
        <div class="two">
          <div>
            <ul>
              <li><b>Dijkstra</b> &mdash; broad search, cheap setup</li>
              <li><b>A*</b> &mdash; fewer nodes, pays for the heuristic</li>
              <li><b>Bidirectional</b> &mdash; two fronts, wins on mid-range</li>
            </ul>
            <div class="big-row">
              <div class="big"><span>15%</span>Dijkstra wins</div>
              <div class="big"><span>35%</span>A* wins</div>
              <div class="big"><span>50%</span>Bidirectional</div>
            </div>
            <p class="muted">1,000 queries, Da Nang, median of 11 runs each.</p>
          </div>
          <div class="fig">{img("label_share_da_nang.png", "label share")}</div>
        </div>
        """,
    ),
    # 3 -------------------------------------------------------------------
    dict(
        title="Research questions",
        html="""
        <ol class="rq">
          <li><b>Does per-query selection pay off?</b><br>
              Can a light model beat the best fixed algorithm on average?</li>
          <li><b>What drives the choice?</b><br>
              Query geometry, local graph structure, or landmark lower bounds?</li>
          <li><b>Does it transfer?</b><br>
              Train in one city, deploy in another &mdash; and can abstention bound the damage?</li>
        </ol>
        """,
    ),
    # 4 -------------------------------------------------------------------
    dict(
        title="Approach: a benchmark plus a selector",
        html="""
        <div class="flow">
          <div class="step"><b>OSM PBF</b><span>Geofabrik, ODbL</span></div>
          <div class="arrow">&rarr;</div>
          <div class="step"><b>Graph</b><span>pyrosm, largest SCC, length weights</span></div>
          <div class="arrow">&rarr;</div>
          <div class="step"><b>1,000 queries</b><span>near / mid / far</span></div>
          <div class="arrow">&rarr;</div>
          <div class="step"><b>C++ benchmark</b><span>3 algorithms, 11 runs, median</span></div>
          <div class="arrow">&rarr;</div>
          <div class="step"><b>Features + model</b><span>5-fold CV, ONNX export</span></div>
          <div class="arrow">&rarr;</div>
          <div class="step"><b>Live demo</b><span>FastAPI + MapLibre</span></div>
        </div>
        <p class="center muted">The API calls the same C++ binary: benchmark numbers and demo numbers come from one implementation.</p>
        """,
    ),
    # 5 -------------------------------------------------------------------
    dict(
        title="Data and measurement protocol",
        html="""
        <table class="tbl">
          <tr><th></th><th>Da Nang</th><th>Ha Noi</th></tr>
          <tr><td>Bounding box</td><td colspan="2" class="muted">107.90&ndash;108.35, 15.95&ndash;16.15 &nbsp;|&nbsp; 105.70&ndash;105.95, 20.90&ndash;21.15</td></tr>
          <tr><td>Nodes / directed edges</td><td>24,576 / 64,210</td><td>50,909 / 124,787</td></tr>
          <tr><td>Queries</td><td>300 near / 400 mid / 300 far</td><td>300 / 400 / 300</td></tr>
          <tr><td>Runs per query per algorithm</td><td colspan="2">1 warm-up + 11 timed, median, rotated order</td></tr>
          <tr><td>Distance check</td><td colspan="2" class="good">0 mismatches on 2,000 queries</td></tr>
          <tr><td>Label stability (split-half)</td><td>92.3%</td><td>93.4%</td></tr>
          <tr><td>Median gap best vs second</td><td>22.3%</td><td>24.9%</td></tr>
        </table>
        """,
    ),
    # 6 -------------------------------------------------------------------
    dict(
        title="Features must be cheap and causal",
        html="""
        <div class="three">
          <div class="card"><h3>Geometry</h3><p>great-circle distance, east/north components, log distance</p><div class="muted">O(1)</div></div>
          <div class="card"><h3>Local structure</h3><p>source/target degree, neighbour degree, mean edge length, hop estimate</p><div class="muted">lookup</div></div>
          <div class="card"><h3>Landmarks (ALT)</h3><p>for 8 landmarks: |d(L,s) &minus; d(L,t)|, max / mean / std, ratios</p><div class="muted">8 offline Dijkstras</div></div>
        </div>
        <p class="center">The landmark term is a <b>lower bound</b> on the true distance by triangle inequality &mdash;
        its tightness tells A* how good its heuristic is, <i>before</i> running anything.</p>
        """,
    ),
    # 7 -------------------------------------------------------------------
    dict(
        title="Models and baselines",
        html="""
        <div class="two">
          <div>
            <h3>Models</h3>
            <ul>
              <li>Logistic Regression (scaled, balanced)</li>
              <li>Random Forest (400 trees)</li>
              <li>HistGradientBoosting (300 rounds)</li>
              <li>MLP (64&ndash;32)</li>
              <li>Cost regression: log runtime per algorithm, pick argmin</li>
            </ul>
          </div>
          <div>
            <h3>Baselines</h3>
            <ul>
              <li>Always Dijkstra / A* / Bidirectional</li>
              <li>Distance rule: far &rarr; A*, else Bidirectional</li>
              <li>Oracle: the fastest algorithm (upper bound)</li>
            </ul>
            <p class="muted">5-fold stratified CV; every reported number uses out-of-fold predictions.</p>
          </div>
        </div>
        """,
    ),
    # 8 -------------------------------------------------------------------
    dict(
        title="Within-city: the selector beats every fixed choice",
        html=f"""
        <div class="two">
          <div>
            <div class="hero">
              <div><span>1.123&times;</span>Da Nang</div>
              <div><span>1.166&times;</span>Ha Noi</div>
            </div>
            <table class="tbl small">
              <tr><th></th><th>Da Nang</th><th>Ha Noi</th></tr>
              <tr><td>Best fixed</td><td>1.000</td><td>1.000</td></tr>
              <tr><td>Distance rule</td><td>1.001</td><td>0.988</td></tr>
              <tr><td>Logistic Regression</td><td>1.106</td><td>1.131</td></tr>
              <tr><td><b>Random Forest</b></td><td><b>1.123</b></td><td><b>1.166</b></td></tr>
              <tr><td>HistGradientBoosting</td><td>1.120</td><td>1.149</td></tr>
              <tr><td>Oracle</td><td>1.244</td><td>1.266</td></tr>
            </table>
            <p class="muted">Top-1 accuracy 60.4% / 64.5%; mean regret 14.1% / 11.5%.</p>
          </div>
          <div class="fig">{img("speedup_da_nang.png", "speedup")}</div>
        </div>
        """,
    ),
    # 9 -------------------------------------------------------------------
    dict(
        title="Where the signal comes from",
        html=f"""
        <div class="two">
          <div>
            <table class="tbl">
              <tr><th>Feature group</th><th>Da Nang</th><th>Ha Noi</th></tr>
              <tr><td>Geometry</td><td>1.072</td><td>1.106</td></tr>
              <tr><td>Local structure</td><td>1.073</td><td>1.102</td></tr>
              <tr><td>Landmarks</td><td>1.089</td><td>1.141</td></tr>
              <tr><td>Geometry + structure</td><td>1.082</td><td>1.102</td></tr>
              <tr><td><b>Geometry + landmarks</b></td><td><b>1.121</b></td><td><b>1.158</b></td></tr>
              <tr><td>All 30</td><td>1.120</td><td>1.149</td></tr>
            </table>
            <p class="muted">Landmark features alone beat every other single group.
            Eight offline Dijkstras are enough &mdash; no graph-feature engineering needed.</p>
          </div>
          <div class="fig">{img("importance_ha_noi.png", "importance")}</div>
        </div>
        """,
    ),
    # 10 ------------------------------------------------------------------
    dict(
        title="Cross-city: it transfers, asymmetrically",
        html=f"""
        <div class="two">
          <div>
            <table class="tbl">
              <tr><th>Direction</th><th>Speedup</th><th>95% CI</th></tr>
              <tr><td>Da Nang &rarr; Ha Noi</td><td class="good">1.118</td><td>1.097 &ndash; 1.140</td></tr>
              <tr><td>Ha Noi &rarr; Da Nang</td><td class="good">1.073</td><td>1.043 &ndash; 1.106</td></tr>
            </table>
            <ul>
              <li>Da Nang covers a wide, varied box &rarr; transfers almost losslessly.</li>
              <li>Ha Noi model specialises on dense urban short trips &rarr; drops to 1.012 on far queries.</li>
            </ul>
            <p class="muted">Both directions stay above the best fixed algorithm with a CI that excludes 1.0.</p>
          </div>
          <div class="fig">{img("confusion_da_nang.png", "confusion")}</div>
        </div>
        """,
    ),
    # 11 ------------------------------------------------------------------
    dict(
        title="Selective prediction: abstain when unsure",
        html=f"""
        <div class="two">
          <div>
            <table class="tbl small">
              <tr><th>Fallback</th><th>&tau;</th><th>Coverage</th><th>Speedup</th><th>Regret</th></tr>
              <tr><td>Dijkstra</td><td>0.40</td><td>96.0%</td><td>1.493</td><td>15.3%</td></tr>
              <tr><td>Dijkstra</td><td>0.50</td><td>65.5%</td><td>1.366</td><td>26.9%</td></tr>
              <tr><td>Bidirectional</td><td>0.40</td><td>96.0%</td><td>1.122</td><td>14.0%</td></tr>
              <tr><td>Bidirectional</td><td>0.50</td><td>65.5%</td><td>1.115</td><td>13.8%</td></tr>
            </table>
            <p class="muted">Random Forest is under-confident: few probabilities exceed 0.9.
            A Dijkstra fallback looks safe but is 17&ndash;21% slower than Bidirectional.</p>
          </div>
          <div class="fig">{img("risk_coverage_da_nang.png", "risk coverage")}</div>
        </div>
        """,
    ),
    # 12 ------------------------------------------------------------------
    dict(
        title="Inference must cost less than it saves",
        html="""
        <div class="three">
          <div class="card"><h3>Features</h3><div class="num-big">3 &micro;s</div><p>lookup only, no search</p></div>
          <div class="card bad"><h3>sklearn, one row</h3><div class="num-big">28&ndash;70 ms</div><p>per-call overhead, not tree work</p></div>
          <div class="card good"><h3>ONNX Runtime</h3><div class="num-big">40 &micro;s</div><p>100% agreement with sklearn</p></div>
        </div>
        <p class="center">Overhead = <b>5.5&ndash;5.7%</b> of the 0.7 ms median search &mdash; small, but not free.
        Serving with plain scikit-learn per row would erase the entire gain.</p>
        """,
    ),
    # 13 ------------------------------------------------------------------
    dict(
        title="Live demo",
        body_cls="dark",
        html=f"""
        <div class="fig wide">{img("demo_da_nang.png", "demo")}</div>
        <p class="center muted">Pick A/B &rarr; run three algorithms &rarr; model choice, confidence, fallback, route.</p>
        """,
    ),
    # 14 ------------------------------------------------------------------
    dict(
        title="Limitations &mdash; and why not Google Maps",
        html="""
        <div class="two">
          <div>
            <h3>Limitations</h3>
            <ul>
              <li>Three basic algorithms; no ALT or CH</li>
              <li>Length weights, no travel time or traffic</li>
              <li>Ha Noi is a 0.25&deg; core box</li>
              <li>~1 ms searches: small absolute savings</li>
              <li>Label noise ~7% even with 11 runs</li>
            </ul>
          </div>
          <div>
            <h3>Not a navigation app</h3>
            <ul>
              <li>Google Maps ships a closed, end-to-end product</li>
              <li>RoutePick is an open measurement layer for routing engines</li>
              <li>We do not claim "nobody has done this"</li>
              <li>Value = reproducible evidence + a deployable selector</li>
            </ul>
          </div>
        </div>
        """,
    ),
    # 15 ------------------------------------------------------------------
    dict(
        title="Conclusion &amp; future work",
        html="""
        <div class="two">
          <div>
            <h3>What we built</h3>
            <ul>
              <li>Reproducible benchmark: 2 cities, 2,000 queries, 3 algorithms</li>
              <li>Per-query selector: <b>1.12&times; / 1.17&times;</b> vs best fixed, 50&ndash;55% of oracle</li>
              <li>Cross-city: 1.118&times; / 1.073&times;</li>
              <li>Selective fallback + ONNX serving (~40 &micro;s)</li>
            </ul>
          </div>
          <div>
            <h3>Next</h3>
            <ul>
              <li>Add ALT / Contraction Hierarchies to the portfolio</li>
              <li>Travel-time weights, larger graphs</li>
              <li>Group meetup workload: k &times; m queries per request</li>
              <li>Cost-sensitive abstention</li>
            </ul>
          </div>
        </div>
        <div class="thanks">Thank you &mdash; questions?</div>
        """,
    ),
]

CSS = """
:root {
  --paper:#faf8f3; --surface:#ffffff; --ink:#1a1d23; --ink-soft:#414852;
  --muted:#6f6a5d; --rule:#ddd7c8; --rule-strong:#c8c0ae;
  --navy:#1e3a5f; --terra:#a16207; --olive:#4f6b57;
  --serif:'Lora','Times New Roman',serif;
  --sans:'Be Vietnam Pro','Segoe UI',system-ui,sans-serif;
  --mono:'IBM Plex Mono','Consolas',monospace;
}
* { box-sizing:border-box; }
html, body { margin:0; height:100%; background:var(--paper); color:var(--ink);
  font-family:var(--sans); -webkit-font-smoothing:antialiased; }
.deck { position:relative; height:100vh; overflow:hidden; }
.slide { position:absolute; inset:0; display:none; padding:54px 72px 46px;
  background:var(--paper); flex-direction:column; }
.slide.active { display:flex; }
.slide::before { content:''; position:absolute; left:0; right:0; top:0; height:3px; background:var(--navy); }
h1 { font-family:var(--serif); font-weight:600; font-size:78px; margin:0; letter-spacing:-0.02em; color:var(--navy); }
h2 { font-family:var(--serif); font-weight:600; font-size:33px; margin:0 0 22px; letter-spacing:-0.01em; color:var(--ink); }
h2::after { content:''; display:block; width:56px; height:2px; background:var(--terra); margin-top:14px; }
h3 { font-family:var(--sans); font-size:11px; text-transform:uppercase; letter-spacing:.12em; color:var(--muted); margin:0 0 10px; font-weight:600; }
.slide.title { justify-content:center; }
.kicker { font-family:var(--mono); color:var(--terra); font-size:12px; letter-spacing:.14em; text-transform:uppercase; margin-bottom:18px; }
.sub { font-family:var(--serif); font-size:25px; color:var(--ink-soft); margin:18px 0 40px; line-height:1.4; max-width:820px; }
.meta { font-size:18px; line-height:1.75; color:var(--ink-soft); border-top:1px solid var(--rule); padding-top:18px; max-width:560px; }
.muted { color:var(--muted); }
ul, ol { margin:0; padding-left:20px; font-size:20px; line-height:1.55; }
li { margin-bottom:9px; }
.two { display:grid; grid-template-columns:1.05fr 1fr; gap:40px; align-items:center; flex:1; min-height:0; }
.three { display:grid; grid-template-columns:repeat(3,1fr); gap:18px; margin:22px 0; }
.card { background:var(--surface); border:1px solid var(--rule-strong); padding:18px; }
.card.good { border-color:var(--olive); }
.card.bad { border-color:var(--terra); }
.card p { font-size:14px; color:var(--muted); margin:8px 0 0; }
.num-big { font-family:var(--mono); font-size:30px; font-weight:500; color:var(--navy); }
.card.bad .num-big { color:var(--terra); }
.big-row { display:flex; gap:34px; margin:26px 0 12px; }
.big { font-size:13px; color:var(--muted); text-transform:uppercase; letter-spacing:.08em; }
.big span { display:block; font-family:var(--serif); font-size:46px; font-weight:600; color:var(--navy); letter-spacing:-0.02em; }
.hero { display:flex; gap:34px; margin:8px 0 22px; }
.hero div { font-size:13px; color:var(--muted); text-transform:uppercase; letter-spacing:.08em; }
.hero span { display:block; font-family:var(--serif); font-size:56px; font-weight:600; color:var(--navy); letter-spacing:-0.02em; }
.tbl { width:100%; border-collapse:collapse; font-size:16px; }
.tbl.small { font-size:14px; }
.tbl th { text-align:left; font-size:10px; letter-spacing:.1em; text-transform:uppercase; color:var(--muted); font-weight:600; border-bottom:1px solid var(--rule-strong); padding:8px 10px 8px 0; }
.tbl td { padding:8px 10px 8px 0; border-bottom:1px solid var(--rule); }
.tbl td:last-child, .tbl th:last-child { text-align:right; font-family:var(--mono); font-variant-numeric:tabular-nums; }
.tbl .good { color:var(--navy); font-weight:600; }
.fig { display:flex; align-items:center; justify-content:center; min-height:0; }
.fig img { max-width:100%; max-height:60vh; background:#fff; border:1px solid var(--rule); }
.fig.wide img { max-height:70vh; }
.missing { color:var(--terra); border:1px dashed var(--terra); padding:20px; }
.flow { display:flex; flex-wrap:wrap; gap:8px; align-items:center; justify-content:center; flex:1; }
.step { background:var(--surface); border:1px solid var(--rule-strong); padding:14px 16px; min-width:148px; }
.step b { display:block; font-size:16px; color:var(--navy); }
.step span { font-size:11px; color:var(--muted); }
.arrow { color:var(--terra); font-size:20px; }
.center { text-align:center; font-size:18px; }
.rq li { font-size:22px; margin-bottom:24px; line-height:1.5; }
.thanks { margin-top:auto; text-align:center; font-family:var(--serif); font-size:24px; color:var(--navy); }
.footer { position:absolute; right:28px; bottom:14px; font-family:var(--mono); font-size:11px; color:var(--muted); }
"""


JS = """
const slides = [...document.querySelectorAll('.slide')];
let i = 0;
function show(n) {
  i = Math.max(0, Math.min(slides.length - 1, n));
  slides.forEach((s, k) => s.classList.toggle('active', k === i));
  document.querySelector('.footer').textContent = (i + 1) + ' / ' + slides.length;
  location.hash = i + 1;
}
document.addEventListener('keydown', (e) => {
  if (['ArrowRight','ArrowDown',' ','PageDown','Enter'].includes(e.key)) { e.preventDefault(); show(i + 1); }
  if (['ArrowLeft','ArrowUp','PageUp','Backspace'].includes(e.key)) { e.preventDefault(); show(i - 1); }
  if (e.key === 'Home') show(0);
  if (e.key === 'End') show(slides.length - 1);
});
document.addEventListener('click', (e) => { if (!e.target.closest('a')) show(i + 1); });
const start = parseInt(location.hash.replace('#',''), 10);
show(Number.isFinite(start) ? start - 1 : 0);
"""


def render() -> str:
    parts = ['<!doctype html><html lang="en"><head><meta charset="utf-8">',
             '<title>RoutePick - defence slides</title>',
             f"<style>{inline_fonts()}\n{CSS}</style></head><body><div class='deck'>"]
    for s in SLIDES:
        cls = "slide" + (f" {s['cls']}" if s.get("cls") else "")
        title = f"<h2>{s['title']}</h2>" if s.get("title") else ""
        parts.append(f"<section class='{cls}'>{title}{s['html']}</section>")
    parts.append("<div class='footer'>1 / %d</div>" % len(SLIDES))
    parts.append(f"</div><script>{JS}</script></body></html>")
    return "".join(parts)


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--out", default="docs/SLIDES_RoutePick.html")
    args = ap.parse_args()
    out = ROOT / args.out
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_text(render(), encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size / 1e6:.2f} MB, {len(SLIDES)} slides)")


if __name__ == "__main__":
    main()
