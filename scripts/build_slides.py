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
              <li><b>Bidirectional</b> &mdash; two fronts, strong on mid-range &amp; small graphs</li>
            </ul>
            <div class="big-row">
              <div class="big"><span>1.8%</span>Dijkstra wins</div>
              <div class="big"><span>82.5%</span>A* wins</div>
              <div class="big"><span>15.7%</span>Bidirectional</div>
            </div>
            <p class="muted">3,000 dev queries, Ha Noi extended (116k nodes), median of 11 runs each
            (<code>label_quality.json</code>). Best fixed by total time on dev: <b>A*</b> (8.01 s vs 8.55 s Bidir).
            On smaller graphs (24k&ndash;51k), Bidirectional wins 46&ndash;59% and has the lowest total time.</p>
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
          <li><b>Does per-query selection pay off net of decision cost?</b><br>
              Across graph scales (24k&ndash;297k), query mixes, and a learned cost gate vs fixed distance gate.</li>
          <li><b>Can a pooled selector transfer to unseen graphs?</b><br>
              Scale-invariant + graph-context features (V2) trained leave-one-graph-out (LOGO).</li>
          <li><b>Where are the boundaries?</b><br>
              Can a small pilot forecast breakeven, and what happens when ALT landmarks go stale under congestion?</li>
        </ol>
        """,
    ),
    # 4 -------------------------------------------------------------------
    dict(
        title="Approach: a frozen benchmark plus a gated selector",
        html="""
        <div class="flow">
          <div class="step"><b>OSM PBF</b><span>Geofabrik, ODbL</span></div>
          <div class="arrow">&rarr;</div>
          <div class="step"><b>9 surveyed / 7 active</b><span>24k &rarr; 297k nodes</span></div>
          <div class="arrow">&rarr;</div>
          <div class="step"><b>dev + hold1 + hold2</b><span>3k / 2k / 2k + 1k uniform</span></div>
          <div class="arrow">&rarr;</div>
          <div class="step"><b>C++17 benchmark</b><span>11 runs, median, rotated</span></div>
          <div class="arrow">&rarr;</div>
          <div class="step"><b>V2 + MLP + G2 gate</b><span>ONNX + NumPy gate</span></div>
          <div class="arrow">&rarr;</div>
          <div class="step"><b>Live demo</b><span>FastAPI + MapLibre</span></div>
        </div>
        <p class="center muted">The API calls the same C++ binary and frozen ONNX/G2 artifacts: benchmark numbers and demo numbers come from one implementation.</p>
        """,
    ),
    # 5 -------------------------------------------------------------------
    dict(
        title="Protocol &amp; scope: two frozen evaluations (v1 &rarr; v2)",
        html="""
        <table class="tbl small">
          <tr><th>Component</th><th>v1 (<code>freeze-v1</code>)</th><th>v2 (<code>freeze-v2</code>)</th></tr>
          <tr><td>Graphs</td><td>4 regions (24k &rarr; 297k nodes)</td><td>9 surveyed, <b>7 active</b> (4 original + 3 new). The 25k minimum applies only to new regions.</td></tr>
          <tr><td>Evaluation sets</td><td><code>hold1</code> (2k stratified, seed 2027)</td><td><code>hold2</code> (2k stratified 30/40/30, seed 3031) + <code>hold2u</code> (1k uniform, seed 3032)</td></tr>
          <tr><td>Correctness (<code>verify</code>)</td><td>0 mismatches on 20,000 length queries</td><td>+ 0 mismatches on 6,000 dynamic time-weight queries (5 algos, tol 1e-6)</td></tr>
          <tr><td>Decision cost (measured)</td><td>51.0 &micro;s (3 &micro;s feat + 48.1 &micro;s ONNX)</td><td><b>108.8 &micro;s</b>/call (66.1 &micro;s feat + 42.8 &micro;s ONNX) + <b>3.1 &micro;s</b>/q G2 gate</td></tr>
          <tr><td>Baseline rule</td><td><code>B_dev</code> (lowest total time on dev)</td><td><b>Conservative headline</b> = min(net vs <code>B_dev</code>, net vs <code>B_hold</code>)</td></tr>
        </table>
        <p class="center muted">Both configurations were committed with SHA256 hashes and git tags <i>before</i> generating their holdout queries; each holdout was scored once.</p>
        """,
    ),
    # 6 -------------------------------------------------------------------
    dict(
        title="Features: cheap, causal, and scale-invariant (V0 &rarr; V2)",
        html="""
        <div class="three">
          <div class="card"><h3>Scale-invariant ratios</h3><p>landmark tightness <code>lb/d_hav</code>, sorted landmark ratios, degree &amp; hop ratios, plus <code>log_euclidean</code></p><div class="muted">19 dims (no raw meters)</div></div>
          <div class="card"><h3>Graph context (<code>g_*</code>)</h3><p><code>g_log_n</code>, <code>g_lbtight</code>, <code>g_oneway_share</code>, <code>g_mean_edge_len</code></p><div class="muted">4 dims, O(1) per graph</div></div>
          <div class="card"><h3>Landmarks (ALT)</h3><p>16 two-sided bounds, sorted descending (32 offline Dijkstras)</p><div class="muted">V2 total: <b>23 dims</b> (vs 38 in V0)</div></div>
        </div>
        <p class="center">On a directed graph the valid bound is
        <b>max(0, d(L,t)&minus;d(L,s), d(s,L)&minus;d(t,L))</b>, not |d(L,s)&minus;d(L,t)| (verified max lb/d = 1.0000).
        Dropping raw meters and adding 4 graph descriptors enabled cross-graph transfer.</p>
        """,
    ),
    # 7 -------------------------------------------------------------------
    dict(
        title="Models, two baselines, and one net metric",
        html="""
        <div class="two">
          <div>
            <h3>Models &amp; gating</h3>
            <ul>
              <li>Compared on dev: Logistic Regression, Random Forest, HistGradientBoosting, MLP (64&ndash;32)</li>
              <li><b>Deployed:</b> StandardScaler + MLP (64&ndash;32), ONNX single-row <b>42.8 &micro;s</b> (batch 256: 0.68 &micro;s/row)</li>
              <li><b>Gate G2:</b> pooled linear Ridge predicting log(T<sub>base</sub>), opens if T&#770;<sub>base</sub> &gt; <b>1.578 ms</b> (<b>3.1 &micro;s</b> NumPy)</li>
            </ul>
          </div>
          <div>
            <h3>Baselines &amp; metric</h3>
            <ul>
              <li><code>B_dev</code>: fastest fixed algorithm by total time on dev (used when gate is closed)</li>
              <li><code>B_hold</code>: fastest fixed algorithm by total time on the test set itself</li>
              <li><b>Conservative headline</b> = min(net(<code>B_dev</code>), net(<code>B_hold</code>))</li>
              <li>Net speedup = &Sigma;T<sub>base</sub> / &Sigma;(T<sub>policy</sub> + c<sub>decision</sub>), paired bootstrap 95% CI (2,000 resamples)</li>
            </ul>
          </div>
        </div>
        """,
    ),
    # 8 -------------------------------------------------------------------
    dict(
        title="Frozen v1 holdout (hold1): reproduced exactly, with B_hold note",
        html="""
        <table class="tbl small">
          <tr><th>Graph (v1)</th><th>B_dev / B_hold1</th><th>v1 Net (B_dev)</th><th>95% CI (B_dev)</th><th>Net vs B_hold1</th><th>p95 &Delta;</th><th>Oracle</th></tr>
          <tr><td>Da Nang &middot; 24k</td><td>bidir / bidir</td><td>0.991</td><td>[0.984; 0.999]</td><td>0.991</td><td>&minus;2.9%</td><td>1.104</td></tr>
          <tr><td>Ha Noi &middot; 51k</td><td>bidir / bidir</td><td>1.005</td><td>[0.996; 1.014]</td><td>1.005</td><td>&minus;2.2%</td><td>1.104</td></tr>
          <tr><td>Ha Noi ext. &middot; 116k</td><td><b>astar / bidir</b></td><td class="good"><b>1.089</b></td><td>[1.063; 1.115]</td><td class="good"><b>1.048</b></td><td class="good"><b>+12.3%</b></td><td>1.211</td></tr>
          <tr><td>Northern VN &middot; 297k</td><td>astar / astar</td><td class="good"><b>1.066</b></td><td>[1.046; 1.087]</td><td class="good"><b>1.066</b></td><td class="good"><b>+9.2%</b></td><td>1.122</td></tr>
        </table>
        <p class="muted">Reproduced in v2 with |&Delta;| = 0.00000 on all 4 graphs (V0 38 dims, 10 km gate, 51 &micro;s).
        <b>Key audit finding:</b> on <code>ha_noi_big</code> dev, asymmetric session drift slowed <code>bidir</code> (&minus;31.4% on re-measure),
        making <code>B_dev = astar</code> while clean holdout has <code>B_hold1 = bidir</code> (4.39 s vs 4.56 s). Even vs <code>bidir</code>, v1 still gained <b>1.048</b>.</p>
        """,
    ),
    # 9 -------------------------------------------------------------------
    dict(
        title="v2 holdout (hold2 &amp; hold2u): 3/3 large graphs win, 4/4 small graphs lose",
        html="""
        <table class="tbl small">
          <tr><th>Region (bbox)</th><th>Nodes</th><th>B_dev / B_hold2</th><th>hold2 Headline</th><th>95% CI (hold2)</th><th>hold2u (uniform)</th><th>Oracle</th></tr>
          <tr><td>Da Nang</td><td>24,576</td><td>bidir / bidir</td><td>0.997</td><td>[0.993; 1.003]</td><td>0.994</td><td>1.112</td></tr>
          <tr><td>Hue (new)</td><td>26,075</td><td>bidir / bidir</td><td>0.983</td><td>[0.981; 0.985]</td><td>0.982</td><td>1.140</td></tr>
          <tr><td>Hai Phong (new)</td><td>30,513</td><td>bidir / bidir</td><td>0.979</td><td>[0.975; 0.982]</td><td>0.982</td><td>1.090</td></tr>
          <tr><td>Ha Noi</td><td>50,909</td><td>bidir / bidir</td><td>0.994</td><td>[0.988; 1.000]</td><td>0.990</td><td>1.106</td></tr>
          <tr><td><b>Ho Chi Minh (new)</b></td><td><b>82,451</b></td><td>bidir / bidir</td><td class="good"><b>1.041</b></td><td>[1.020; 1.061]</td><td class="good"><b>1.046</b></td><td>1.223</td></tr>
          <tr><td><b>Ha Noi ext.</b></td><td><b>116,073</b></td><td>astar / bidir</td><td class="good"><b>1.040</b></td><td>[1.025; 1.056]</td><td class="good"><b>1.070</b></td><td>1.142</td></tr>
          <tr><td><b>Northern VN</b></td><td><b>297,114</b></td><td>astar / astar</td><td class="good"><b>1.028</b></td><td>[1.012; 1.045]</td><td class="good"><b>1.051</b></td><td>1.104</td></tr>
        </table>
        <p class="muted">Conservative headline (108.8 &micro;s + 3.1 &micro;s G2). New regions excluded pre-freeze (&lt;25k): Can Tho (17.2k), Nha Trang (18.5k).
        On <code>ha_noi_big</code>, net vs <code>B_dev=astar</code> is 1.117; vs <code>B_hold2=bidir</code> is <b>1.040</b>. All 3 graphs &gt;80k have CI lower &gt; 1 on both <code>hold2</code> and natural <code>hold2u</code>.</p>
        """,
    ),
    # 10 ------------------------------------------------------------------
    dict(
        title="Learned cost gate G2 beats 10 km gate &amp; holds across query mixes",
        html=f"""
        <div class="two">
          <div>
            <table class="tbl small">
              <tr><th>Gate (7-graph mean, hold2)</th><th>Cov.</th><th>Within-graph</th><th>LOGO F100</th></tr>
              <tr><td>G0 (no gate, 108.8 &micro;s)</td><td>100%</td><td>0.9441</td><td>0.9221</td></tr>
              <tr><td>G1 (10 km fixed, 35.6 &micro;s)</td><td>32.7%</td><td>0.9947</td><td>0.9771</td></tr>
              <tr><td><b>G2 (learned, 32.2 &micro;s)</b></td><td><b>26.8%</b></td><td class="good"><b>1.0089</b></td><td class="good"><b>1.0028</b></td></tr>
            </table>
            <ul style="margin-top:16px">
              <li>G2 &minus; G1: <b>+0.0142</b> [+0.0121; +0.0163] within-graph; <b>+0.0258</b> on LOGO F100.</li>
              <li>Closes on cheap small-graph queries (Da Nang 4% cov, Hai Phong 6%) and opens on expensive mid-range queries on large graphs.</li>
              <li>All 3 large graphs reach <b>p* = 0.0%</b>: net &gt; 1 across the entire far-query share 0%&ndash;60%.</li>
            </ul>
          </div>
          <div class="fig">{img("net_vs_far_share.png", "net vs far share")}</div>
        </div>
        """,
    ),
    # 11 ------------------------------------------------------------------
    dict(
        title="Pooled multi-graph transfer (LOGO): V2 fixes v1&rsquo;s transfer failure",
        html=f"""
        <div class="two">
          <div>
            <p class="muted" style="margin-top:0">v1 single-source V0 (raw meters) failed completely: <b>0.820&ndash;0.962</b> (mean 0.900).
            v2 pooled LOGO (6 source graphs, V2 + G2) transfers to unseen graphs:</p>
            <table class="tbl small">
              <tr><th>Mode</th><th>Target q</th><th>hold2 mean</th><th>vs Within</th><th>hold2u</th></tr>
              <tr><td>Z0 (zero-shot)</td><td>0</td><td>0.994</td><td>&minus;0.015</td><td>1.010</td></tr>
              <tr><td><b>F100 (baseline only)</b></td><td><b>100</b></td><td class="good"><b>1.003</b></td><td>&minus;0.006</td><td class="good"><b>1.012</b></td></tr>
              <tr><td><b>F+(300) (pooled retrain)</b></td><td><b>300</b></td><td class="good"><b>1.008</b></td><td>&minus;0.001</td><td class="good"><b>1.016</b></td></tr>
              <tr><td>Within-graph</td><td>3,000</td><td>1.009</td><td>0.000</td><td>1.016</td></tr>
            </table>
            <p class="muted"><b>F100</b> never retrains the MLP &mdash; it only picks the default baseline (6/7 right vs 3/7 for Z0) and beats within-graph on Ha Noi ext. (1.054 vs 1.040). <b>F+(300)</b> matches 3,000-query within-graph at 10&times; less target data.</p>
          </div>
          <div class="fig">{img("transfer_hold2.png", "LOGO transfer hold2")}</div>
        </div>
        """,
    ),
    # 12 ------------------------------------------------------------------
    dict(
        title="Breakeven forecast from N = 300 pilot queries: P2 wins, P1 is partial",
        html="""
        <div class="two">
          <div>
            <table class="tbl small">
              <tr><th>Forecaster (N=300, 50 reps &rarr; hold2)</th><th>MAE (7 len)</th><th>Const 1.00</th><th>Decision Acc</th></tr>
              <tr><td><b>P2</b> (pooled zero-shot &rarr; pooled net)</td><td class="good"><b>0.0200</b></td><td>0.0246</td><td class="good"><b>92.9%</b> (7/7 med)</td></tr>
              <tr><td><b>P1</b> (model-free &rarr; within net)</td><td>0.0320</td><td>0.0223</td><td class="good"><b>100.0%</b> (7/7)</td></tr>
              <tr><td>P2 on 13 P3 points (len + time)</td><td class="good"><b>0.0208</b></td><td>&mdash;</td><td class="good"><b>94.9%</b></td></tr>
              <tr><td>P1 on 13 P3 points (len + time)</td><td>0.0295</td><td>0.0182</td><td class="good"><b>100.0%</b> (13/13)</td></tr>
            </table>
            <p class="muted" style="margin-top:14px">Evaluated strictly out-of-sample (OLS fit only on other graphs&rsquo; dev; 50 pilot draws from dev vs true <code>hold2</code> net).</p>
          </div>
          <div>
            <h3>Honest verdict: PARTIAL</h3>
            <ul>
              <li><b>P2 beats both baselines</b> on MAE (0.0200 vs 0.0246 / 0.0322) and go/no-go accuracy (92.9% vs 57.1%).</li>
              <li><b>P1 gets 100% go/no-go accuracy</b> (7/7 and 13/13), but its quantitative MAE (0.0320) loses to predicting constant 1.00 (0.0223) because G2 compresses small-graph net near 1.00 while P1 extrapolates linearly.</li>
              <li><b>Practical takeaway:</b> run 300 pilot queries with P2 to decide whether to deploy a selector on a new graph.</li>
            </ul>
          </div>
        </div>
        """,
    ),
    # 13 ------------------------------------------------------------------
    dict(
        title="ALT &amp; stale landmarks: why not just use ALT?",
        html=f"""
        <div class="two">
          <div class="fig">{img("alt_regimes_hold2.png", "ALT regimes hold2")}</div>
          <div>
            <ul>
              <li><b>Fresh ALT dominates:</b> 5.33&times;&ndash;7.69&times; faster than A* across all 6 dynamic regimes on <code>hold2</code>. ML on Portfolio 5 gets <b>0/6</b> net &gt; 1 (0.942&ndash;0.989 with G2).</li>
              <li><b>Local incidents (<code>tinc</code>):</b> stale landmarks keep <code>lb/d = 0.80&ndash;0.85</code>, still beat A* <b>3.54&times;&ndash;5.55&times;</b> and Bidir (recompute breakeven: 7.9k&ndash;30.2k queries).</li>
              <li><b>Global peak congestion (<code>tpeak</code>):</b> <code>lb/d</code> drops to 0.50&ndash;0.54 &mdash; <b><code>alt_stale</code> becomes 1.59&times;&ndash;1.87&times; slower than unindexed Bidirectional</b>! Recomputing landmarks (1.45&ndash;7.09 s) pays off in <b>1.8k&ndash;3.6k queries</b>.</li>
            </ul>
            <p class="muted"><b>Answer:</b> if you can maintain fresh landmarks, use ALT &mdash; not ML selection. Query-level selection belongs to the <b>index-free</b> regime (Portfolio 3).</p>
          </div>
        </div>
        """,
    ),
    # 14 ------------------------------------------------------------------
    dict(
        title="Live demo: both branches of the G2 cost gate",
        html=f"""
        <div class="two">
          <div class="fig">{img("demo_gated.png", "gated demo")}</div>
          <div class="fig">{img("demo_ha_noi.png", "model demo")}</div>
        </div>
        <p class="center muted">v2 API serves 7 active graphs with V2 (23 features) + G2 gate (&theta; = 1.578 ms):
        below gate &rarr; default baseline in <b>3.1 &micro;s</b> (model skipped);
        above gate &rarr; ONNX MLP picks per query in <b>111.9 &micro;s</b> total.</p>
        """,
    ),
    # 15 ------------------------------------------------------------------
    dict(
        title="Limitations (post-v2) and next steps",
        html="""
        <div class="two">
          <div>
            <h3>Limitations</h3>
            <ul>
              <li><b>Index-free scope:</b> once <code>alt_fresh</code> is in the portfolio, ML selection loses (0/6 on <code>hold2</code>); no CH/MLD/OSRM in the same harness.</li>
              <li><b>Single machine, single thread</b> (i7-9850H): session drift reached 33.6% on Ha Noi and &minus;31.4% asymmetric drift on Ha Noi ext. dev <code>bidir</code>.</li>
              <li><b>7 active graphs:</b> enough for empirical scale boundaries, not enough for complex graph-level regression; P1 MAE (0.0320) trails constant 1.00.</li>
              <li><b>Synthetic traffic &amp; Python feat overhead:</b> <code>tpeak</code>/<code>tinc</code> are simulated; DataFrame feature prep (66.1 &micro;s) is 61% of the 108.8 &micro;s cost.</li>
            </ul>
          </div>
          <div>
            <h3>Next steps</h3>
            <ul>
              <li>Move V2 feature extraction to C++/NumPy (cut 108.8 &micro;s &rarr; ~45 &micro;s)</li>
              <li>Cross-machine ranking validation on a second CPU architecture</li>
              <li>Batched k &times; m serving (ONNX batch 256 already at <b>0.68 &micro;s/row</b>)</li>
              <li>Evaluate with real floating-car travel-time feeds and hybrid landmark refresh triggers</li>
            </ul>
            <p class="muted"><b>Rule of thumb:</b> below ~50k nodes (queries &lt; 1 ms), use Bidirectional; above ~80k nodes without an index, deploy V2 + G2 (or F+(300) from pooled).</p>
          </div>
        </div>
        """,
    ),
    # 16 ------------------------------------------------------------------
    dict(
        title="Summary &amp; Q&amp;A",
        html="""
        <div class="hero">
          <div><span>3 / 3</span>large graphs (&gt;80k) net &gt; 1 (CI &gt; 1)</div>
          <div><span>1.008</span>LOGO F+(300) vs 1.009 within-graph</div>
          <div><span>1.59&ndash;1.87&times;</span>alt_stale slower than Bidir in peak</div>
        </div>
        <table class="tbl small">
          <tr><th>Appendix: Frozen Artifacts</th><th>Reference</th></tr>
          <tr><td>v1 frozen baseline &amp; hold1</td><td>tag <code>freeze-v1</code> &middot; <code>docs/results/RESULTS_FINAL.md</code> (reproduced |&Delta;| = 0.00000)</td></tr>
          <tr><td>v2 frozen config &amp; hold2/hold2u</td><td>tag <code>freeze-v2</code> &middot; <code>ml/freeze_v2.json</code> &middot; <code>docs/results/RESULTS_FINAL_V2.md</code></td></tr>
          <tr><td>5-weakness verdict &amp; audited claims</td><td><code>docs/results/V2_FINDINGS.md</code> (3 Pass, 2 Partial) &middot; <code>claims.json</code> (76 entries)</td></tr>
        </table>
        <div class="thanks">Thank you &mdash; Questions &amp; Discussion</div>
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
code { font-family:var(--mono); font-size:0.88em; color:var(--navy); }
ul, ol { margin:0; padding-left:20px; font-size:19px; line-height:1.5; }
li { margin-bottom:9px; }
.two { display:grid; grid-template-columns:1.05fr 1fr; gap:40px; align-items:start; flex:1; min-height:0; padding-top:10px; }
.three { display:grid; grid-template-columns:repeat(3,1fr); gap:18px; margin:22px 0; }
.card { background:var(--surface); border:1px solid var(--rule-strong); padding:18px; }
.card.good { border-color:var(--olive); }
.card.bad { border-color:var(--terra); }
.card p { font-size:14px; color:var(--muted); margin:8px 0 0; }
.num-big { font-family:var(--mono); font-size:30px; font-weight:500; color:var(--navy); }
.card.bad .num-big { color:var(--terra); }
.big-row { display:flex; gap:34px; margin:24px 0 12px; }
.big { font-size:13px; color:var(--muted); text-transform:uppercase; letter-spacing:.08em; }
.big span { display:block; font-family:var(--serif); font-size:44px; font-weight:600; color:var(--navy); letter-spacing:-0.02em; }
.hero { display:flex; gap:34px; margin:8px 0 26px; }
.hero div { font-size:13px; color:var(--muted); text-transform:uppercase; letter-spacing:.08em; }
.hero span { display:block; font-family:var(--serif); font-size:52px; font-weight:600; color:var(--navy); letter-spacing:-0.02em; }
.tbl { width:100%; border-collapse:collapse; font-size:16px; }
.tbl.small { font-size:14.5px; }
.tbl th { text-align:left; font-size:10px; letter-spacing:.1em; text-transform:uppercase; color:var(--muted); font-weight:600; border-bottom:1px solid var(--rule-strong); padding:8px 10px 8px 0; }
.tbl td { padding:7px 10px 7px 0; border-bottom:1px solid var(--rule); }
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
