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
              <div class="big"><span>2%</span>Dijkstra wins</div>
              <div class="big"><span>55%</span>A* wins</div>
              <div class="big"><span>43%</span>Bidirectional</div>
            </div>
            <p class="muted">3,000 queries, Ha Noi extended (116k nodes), median of 11 runs each.
            The winner mix shifts with graph size &mdash; and so does the best fixed algorithm.</p>
          </div>
          <div class="fig">{img("label_share_ha_noi_big.png", "label share")}</div>
        </div>
        """,
    ),
    # 3 -------------------------------------------------------------------
    dict(
        title="Research questions",
        html="""
        <ol class="rq">
          <li><b>Does per-query selection pay off?</b><br>
              Can a light model beat the best fixed algorithm, net of its own cost?</li>
          <li><b>What drives the choice?</b><br>
              Query geometry, local graph structure, or landmark lower bounds?</li>
          <li><b>Does it transfer?</b><br>
              Train on one graph, deploy on another &mdash; and we measured it instead of assuming it does.</li>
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
          <div class="step"><b>4 graphs</b><span>24k &rarr; 297k nodes</span></div>
          <div class="arrow">&rarr;</div>
          <div class="step"><b>3k + 2k queries</b><span>train / holdout</span></div>
          <div class="arrow">&rarr;</div>
          <div class="step"><b>C++ benchmark</b><span>11 runs, median, rotated</span></div>
          <div class="arrow">&rarr;</div>
          <div class="step"><b>Features + model</b><span>5-fold CV, ONNX</span></div>
          <div class="arrow">&rarr;</div>
          <div class="step"><b>Live demo</b><span>FastAPI + MapLibre</span></div>
        </div>
        <p class="center muted">The API calls the same C++ binary: benchmark numbers and demo numbers come from one implementation.</p>
        """,
    ),
    # 5 -------------------------------------------------------------------
    dict(
        title="Four graphs, one frozen protocol",
        html="""
        <table class="tbl">
          <tr><th></th><th>Da Nang</th><th>Ha Noi</th><th>Ha Noi ext.</th><th>Northern VN</th></tr>
          <tr><td>Nodes / directed edges</td><td>24,576 / 64,210</td><td>50,909 / 124,787</td><td>116,073 / 288,443</td><td>297,114 / 733,879</td></tr>
          <tr><td>Nesting</td><td class="muted">separate city</td><td colspan="2" class="muted">Ha Noi &sub; Ha Noi ext.</td><td class="muted">&sub; Northern VN</td></tr>
          <tr><td>Queries</td><td colspan="4">3,000 train (seed 42) + 2,000 independent holdout (seed 2027), 30/40/30 near/mid/far</td></tr>
          <tr><td>Runs per query per algorithm</td><td colspan="4">1 warm-up + 11 timed, median, rotated order</td></tr>
          <tr><td>Distance check</td><td colspan="4" class="good">0 mismatches on 20,000 queries</td></tr>
          <tr><td>Decision cost measured</td><td colspan="4">3 &micro;s features + 48.1 &micro;s ONNX = <b>51 &micro;s</b> per model call</td></tr>
        </table>
        <p class="center muted">The holdout protocol was frozen in a file <i>before</i> the holdout queries were generated.</p>
        """,
    ),
    # 6 -------------------------------------------------------------------
    dict(
        title="Features must be cheap and causal",
        html="""
        <div class="three">
          <div class="card"><h3>Geometry</h3><p>great-circle distance, east/north components, log distance</p><div class="muted">6 dims, O(1)</div></div>
          <div class="card"><h3>Local structure</h3><p>source/target degree, neighbour degree, mean edge length, hop estimate</p><div class="muted">10 dims, lookup</div></div>
          <div class="card"><h3>Landmarks (ALT)</h3><p>16 two-sided bounds, sorted descending, plus invariant stats</p><div class="muted">22 dims, 32 offline Dijkstras</div></div>
        </div>
        <p class="center">On a directed graph the valid bound is
        <b>max(0, d(L,t)&minus;d(L,s), d(s,L)&minus;d(t,L))</b>, not |d(L,s)&minus;d(L,t)|.
        Sorting the values makes the vector permutation-invariant across cities.</p>
        """,
    ),
    # 7 -------------------------------------------------------------------
    dict(
        title="Models, baselines, and one metric",
        html="""
        <div class="two">
          <div>
            <h3>Models compared</h3>
            <ul>
              <li>Logistic Regression (scaled, balanced)</li>
              <li>Random Forest (50&ndash;400 trees)</li>
              <li>HistGradientBoosting (300 rounds)</li>
              <li>MLP (64&ndash;32) &mdash; <b>deployed</b>, same family at every scale</li>
              <li>Cost regression: log runtime per algorithm, pick argmin</li>
            </ul>
          </div>
          <div>
            <h3>Baseline and metric</h3>
            <ul>
              <li>Baseline = the fixed algorithm with the <b>lowest total time</b> on that graph</li>
              <li>Metric = <b>net speedup of total time</b>, with 51 &micro;s charged per decision</li>
              <li>Reported as time reduction: 1 &minus; 1/speedup, plus median and p95</li>
              <li>Bootstrap CI, paired, 2,000 resamples</li>
              <li>Mean-of-ratios is reported nowhere: it ignores cost</li>
            </ul>
          </div>
        </div>
        """,
    ),
    # 8 -------------------------------------------------------------------
    dict(
        title="Holdout: in the three-algorithm portfolio, the selector pays on large graphs",
        html="""
        <table class="tbl">
          <tr><th>Graph</th><th>Best fixed</th><th>Net speedup</th><th>95% CI</th><th>Total time</th><th>Median</th><th>p95</th><th>Oracle</th></tr>
          <tr><td>Da Nang &middot; 24k</td><td>Bidirectional</td><td>0.991</td><td>[0.984; 0.999]</td><td>&minus;0.9%</td><td>+0.5%</td><td>&minus;2.9%</td><td>1.104</td></tr>
          <tr><td>Ha Noi &middot; 51k</td><td>Bidirectional</td><td>1.005</td><td>[0.996; 1.014]</td><td>+0.5%</td><td>+3.0%</td><td>&minus;2.2%</td><td>1.104</td></tr>
          <tr><td>Ha Noi ext. &middot; 116k</td><td>A*</td><td class="good"><b>1.089</b></td><td>[1.063; 1.115]</td><td class="good"><b>+8.2%</b></td><td>&minus;0.4%</td><td class="good"><b>+12.3%</b></td><td>1.211</td></tr>
          <tr><td>Northern VN &middot; 297k</td><td>A*</td><td class="good"><b>1.066</b></td><td>[1.046; 1.087]</td><td class="good"><b>+6.2%</b></td><td>&minus;0.1%</td><td class="good"><b>+9.2%</b></td><td>1.122</td></tr>
        </table>
        <p class="muted">2,000 independent queries per graph; the configuration was frozen before the queries were generated.
        Cross-validation (3,000 queries) differs by at most 0.016 &mdash; no sign of selection bias.</p>
        <p class="center"><b>Verdict:</b> a learned selector is worth installing only where the query is expensive enough to pay for the decision.</p>
        """,
    ),
    # 9 -------------------------------------------------------------------
    dict(
        title="Where the selector pays: headroom, not node count",
        html=f"""
        <div class="fig wide" style="flex:1">{img("scaling.png", "scaling")}</div>
        <div class="three">
          <div class="card"><h3>24k &ndash; 51k</h3><p>A query costs ~1 ms, so 51 &micro;s is 5&ndash;10% of it. No payoff: 0.991 and 1.005.</p></div>
          <div class="card"><h3>116k</h3><p>Headroom 1.211, queries 2&ndash;3 ms. Net <b>1.089</b>, p95 <b>+12.3%</b>.</p></div>
          <div class="card"><h3>297k</h3><p>Headroom shrinks to 1.122 (A* is near-optimal on long routes). Net still <b>1.066</b>.</p></div>
        </div>
        <p class="center muted">Value = headroom &times; query cost, not node count. We report all four points, including the ones that look worse.</p>
        """,
    ),
    # 10 ------------------------------------------------------------------
    dict(
        title="The cost of deciding is constant &mdash; so only pay it when it pays",
        html="""
        <div class="two">
          <div>
            <h3>No gate (model on every query)</h3>
            <ul>
              <li>116k: net 1.107, but median <b>&minus;9.5%</b></li>
              <li>The median penalty equals 51 &micro;s on a 0.54 ms query</li>
            </ul>
            <h3>Gate at 10 km (deployed)</h3>
            <ul>
              <li>Below 10 km: best fixed algorithm, model <b>not called</b> (3 &micro;s)</li>
              <li>116k: net <b>1.089</b>, median <b>&minus;0.4%</b>, p95 <b>+12.3%</b></li>
              <li>297k: net 1.066, median &minus;0.1%, p95 +9.2%</li>
            </ul>
          </div>
          <div>
            <table class="tbl small">
              <tr><th>Inference cost</th><th>1 row</th><th>batch 256</th></tr>
              <tr><td>Logistic</td><td>29.1 &micro;s</td><td>0.9 &micro;s/row</td></tr>
              <tr><td>RF 50</td><td>28.2 &micro;s</td><td>1.6 &micro;s/row</td></tr>
              <tr><td>RF 400</td><td>43.7 &micro;s</td><td>6.3 &micro;s/row</td></tr>
              <tr><td><b>MLP (deployed)</b></td><td><b>48.1 &micro;s</b></td><td><b>1.8 &micro;s/row</b></td></tr>
            </table>
            <p class="muted">Runtime call overhead (~30 &micro;s) dominates model size, so cutting trees from 400 to 50 does not rescue latency &mdash; we tested it.</p>
          </div>
        </div>
        <div class="big-row">
          <div class="big"><span>51</span>microseconds per decision, measured</div>
          <div class="big"><span>&minus;9.5% &rarr; &minus;0.4%</span>median, ungated &rarr; gated</div>
          <div class="big"><span>1.089</span>net at 116k, holdout</div>
        </div>
        """,
    ),
    # 11 ------------------------------------------------------------------
    dict(
        title="The gain lives in the tail, not in the typical query",
        html="""
        <div class="two">
          <div>
            <table class="tbl small">
              <tr><th>Graph</th><th>Far tier net</th><th>Far tier time</th><th>Far median</th></tr>
              <tr><td>Da Nang</td><td>0.987</td><td>&minus;1.3%</td><td>&minus;2.2%</td></tr>
              <tr><td>Ha Noi</td><td>1.007</td><td>+0.7%</td><td>&minus;0.7%</td></tr>
              <tr><td>Ha Noi ext.</td><td class="good"><b>1.110</b></td><td class="good"><b>+9.9%</b></td><td>&minus;0.7%</td></tr>
              <tr><td>Northern VN</td><td class="good"><b>1.073</b></td><td class="good"><b>+6.8%</b></td><td>&minus;0.7%</td></tr>
            </table>
            <p class="muted">Near and mid queries never call the model, so they are exactly the baseline.
            All the gain, and all the risk, sits in the long-distance tier.</p>
          </div>
          <div>
            <div class="big-row">
              <div class="big"><span>+12.3%</span>p95 at 116k</div>
              <div class="big"><span>&minus;0.4%</span>median at 116k</div>
            </div>
            <p>Selling point: keep the common case untouched, remove the multi-millisecond tail.
            A speedup that costs median latency is not a win for a map service.</p>
          </div>
        </div>
        """,
    ),
    # 12 ------------------------------------------------------------------
    dict(
        title="Cross-city: it does not transfer (and we say so)",
        html="""
        <table class="tbl">
          <tr><th>Direction</th><th>Accuracy</th><th>Net speedup</th><th>95% CI</th><th>Total time</th></tr>
          <tr><td>Da Nang &rarr; Ha Noi</td><td>0.565</td><td>0.962</td><td>[0.956; 0.968]</td><td>&minus;3.9%</td></tr>
          <tr><td>Ha Noi &rarr; Da Nang</td><td>0.470</td><td>0.820</td><td>[0.806; 0.834]</td><td>&minus;22.0%</td></tr>
          <tr><td>Da Nang &rarr; Ha Noi ext.</td><td>0.316</td><td>0.937</td><td>[0.912; 0.960]</td><td>&minus;6.7%</td></tr>
          <tr><td>Ha Noi ext. &rarr; Ha Noi</td><td>0.428</td><td>0.883</td><td>[0.868; 0.898]</td><td>&minus;13.3%</td></tr>
        </table>
        <p class="center muted">Every direction is below 1.0. The label mix is a property of the graph, not of the model:
        A* dominates at 116k but only ties Bidirectional at 24k. <b>What transfers is the procedure, not the weights.</b></p>
        """,
    ),
    # 13 ------------------------------------------------------------------
    dict(
        title="Adding ALT: the selection problem disappears",
        html=f"""
        <div class="two">
          <div class="fig">{img("alt_portfolio.png", "ALT portfolio")}</div>
          <div>
            <ul>
              <li>ALT is <b>5.1&times;</b> faster than A* and wins <b>97.6%</b> of queries.</li>
              <li>Headroom collapses from <b>19.3%</b> to <b>0.4%</b>.</li>
              <li>Even a perfect oracle over the 4 algorithms, paying 51 &micro;s per call, gives <b>0.914</b> (no gate) or <b>0.973</b> (gated) &mdash; a loss either way.</li>
            </ul>
            <p class="muted">So the result is stronger than &ldquo;headroom shrinks&rdquo;: on a portfolio that contains ALT,
            selection <i>cannot</i> pay. Its value is bounded by portfolio headroom and is zero once one algorithm dominates.</p>
          </div>
        </div>
        """,
    ),
    # 14 ------------------------------------------------------------------
    dict(
        title="Live demo: both branches of the policy",
        html=f"""
        <div class="two">
          <div class="fig">{img("demo_gated.png", "gated demo")}</div>
          <div class="fig">{img("demo_ha_noi.png", "model demo")}</div>
        </div>
        <p class="center muted">Left: 8.30 km &lt; gate &mdash; no model call, Bidirectional, ~3 &micro;s.
        Right: 18.58 km &ge; gate &mdash; MLP picks A* at 77%, A* wins (1.16 ms vs 10.6 ms for Dijkstra).</p>
        """,
    ),
    # 15 ------------------------------------------------------------------
    dict(
        title="Limitations and what we would do next",
        html="""
        <div class="two">
          <div>
            <h3>Limitations</h3>
            <ul>
              <li>Portfolio is three textbook algorithms; ALT beats it by 5.1&times;, and with ALT even an oracle loses (0.972)</li>
              <li>Weights are distance, not travel time &mdash; no rush hour, no road classes</li>
              <li>Single machine, single thread; absolute numbers are machine-specific</li>
              <li>Query mix is our design (30/40/30) and moves the aggregate result</li>
              <li>No commercial baseline (OSRM, GraphHopper) in the same harness</li>
            </ul>
          </div>
          <div>
            <h3>Next</h3>
            <ul>
              <li>Travel-time weights and peak-hour profiles</li>
              <li>Gate on predicted cost in ms instead of distance</li>
              <li>A portfolio with ALT only for very long queries &mdash; selection becomes meaningful again</li>
              <li>Batched k &times; m serving, where a decision costs 1&ndash;2 &micro;s</li>
            </ul>
            <p class="muted">Rule of thumb from the data: below ~1 ms per query, do not install a learned selector; above ~2 ms with real headroom, install one and gate it.</p>
          </div>
        </div>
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
.two { display:grid; grid-template-columns:1.05fr 1fr; gap:40px; align-items:start; flex:1; min-height:0; padding-top:14px; }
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
.tbl { width:100%; border-collapse:collapse; font-size:17px; }
.tbl.small { font-size:15px; }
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
