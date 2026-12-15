# Reproducible setup for S05 time-weighted graphs, landmarks, and correctness verification.
#
# Inputs:
#   data/raw/vietnam-latest.osm.pbf
#   data/processed/<g>_{nodes,edges}.csv and dev queries via ml/graphs.py
#   benchmark/src/* (built into benchmark/build/routepick_bench_v2.exe without touching exe v1)
#
# Outputs:
#   benchmark/build/routepick_bench_v2.exe
#   data/processed/<g>_{tfree,tpeak,tinc}_{nodes.csv,edges.csv,graph.json,hscale.txt,landmarks.csv}
#   data/processed/<g>_tinc_zones.json
#   docs/results/landmark_recompute_time.json
#   docs/results/time_weights_setup.md
#
# Usage:
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\time_weights_experiment.ps1
#   powershell -NoProfile -ExecutionPolicy Bypass -File scripts\time_weights_experiment.ps1 -Force

param(
    [switch]$Force,
    [string]$Session = "S05",
    [string]$Pbf = "data/raw/vietnam-latest.osm.pbf",
    [string]$ExeV2 = "benchmark/build/routepick_bench_v2.exe",
    [int]$LandmarksK = 16,
    [int]$VerifyLimit = 1000
)

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$lockScript = Join-Path $PSScriptRoot "lock.ps1"
$buildScript = Join-Path $PSScriptRoot "build_bench.ps1"

& powershell -NoProfile -ExecutionPolicy Bypass -File $lockScript heavy-start $Session
Push-Location $root
try {
    if (-not (Test-Path -LiteralPath $Pbf)) {
        throw "Missing PBF input: $Pbf"
    }

    $exeV1 = "benchmark/build/routepick_bench.exe"
    $hashBefore = ""
    if (Test-Path -LiteralPath $exeV1) {
        $hashBefore = (Get-FileHash -LiteralPath $exeV1 -Algorithm SHA256).Hash
    }

    if ($Force -or -not (Test-Path -LiteralPath $ExeV2)) {
        Write-Host "[S05] Building $ExeV2 ..."
        & powershell -NoProfile -ExecutionPolicy Bypass -File $buildScript -Out $ExeV2
        if ($LASTEXITCODE -ne 0) { throw "Failed to build $ExeV2" }
    } else {
        Write-Host "[S05] Skip build (exists): $ExeV2"
    }

    if ($hashBefore) {
        $hashAfter = (Get-FileHash -LiteralPath $exeV1 -Algorithm SHA256).Hash
        if ($hashBefore -ne $hashAfter) {
            throw "CRITICAL: $exeV1 hash changed ($hashBefore -> $hashAfter)"
        }
        Write-Host "[S05] Verified $exeV1 unchanged (SHA256=$hashAfter)"
    }

    # Query registry from ml/graphs.py (never hard-code bboxes or query file names).
    $regLines = @'
from ml.graphs import GRAPHS, ROOT, path
for g in ("da_nang", "ha_noi", "ha_noi_big"):
    bbox = ",".join(str(x) for x in GRAPHS[g]["bbox"])
    dev_q = path(g, "dev_q").relative_to(ROOT).as_posix()
    print(f"{g}|{bbox}|{dev_q}")
'@ | python -
    if ($LASTEXITCODE -ne 0) { throw "Failed to read ml/graphs.py registry" }

    $graphs = @()
    foreach ($line in $regLines) {
        $parts = $line.Trim().Split("|")
        if ($parts.Count -eq 3) {
            $graphs += [PSCustomObject]@{
                Slug = $parts[0]
                Bbox = $parts[1]
                DevQ = $parts[2]
            }
        }
    }
    if ($graphs.Count -ne 3) { throw "Expected 3 graphs from registry, got $($graphs.Count)" }

    $anyChanged = $false

    # Step 2a & 2d & 2e: Build <g>_tfree, <g>_tpeak, <g>_tinc, and write hscale files.
    foreach ($item in $graphs) {
        $g = $item.Slug
        $bbox = $item.Bbox

        foreach ($wm in @(
            @{ Suffix = "tfree"; Mode = "time_free"; HScale = "0.04" },
            @{ Suffix = "tpeak"; Mode = "time_peak"; HScale = "0.047059" }
        )) {
            $cityMode = "${g}_$($wm.Suffix)"
            $nFile = "data/processed/${cityMode}_nodes.csv"
            $eFile = "data/processed/${cityMode}_edges.csv"
            $jFile = "data/processed/${cityMode}_graph.json"
            if ($Force -or -not ((Test-Path $nFile) -and (Test-Path $eFile) -and (Test-Path $jFile))) {
                Write-Host "[S05] Building graph $cityMode ($($wm.Mode)) ..."
                & python pipeline/build_graph.py --pbf $Pbf --city $cityMode --bbox $bbox --out-dir data/processed --weight-mode $wm.Mode
                if ($LASTEXITCODE -ne 0) { throw "build_graph.py failed for $cityMode" }
                $anyChanged = $true
            } else {
                Write-Host "[S05] Skip graph build (exists): $cityMode"
            }

            $hsFile = "data/processed/${cityMode}_hscale.txt"
            if ($Force -or -not (Test-Path $hsFile)) {
                [System.IO.File]::WriteAllText((Join-Path $root $hsFile), "$($wm.HScale)`n")
                $anyChanged = $true
            }
        }

        $incPrefix = "data/processed/${g}_tinc"
        if ($Force -or -not ((Test-Path "${incPrefix}_nodes.csv") -and (Test-Path "${incPrefix}_edges.csv") -and (Test-Path "${incPrefix}_graph.json") -and (Test-Path "${incPrefix}_zones.json"))) {
            Write-Host "[S05] Creating incident graph ${g}_tinc ..."
            & python pipeline/perturb_weights.py --city $g --graph-dir data/processed --n-zones 5 --radius-m 1500 --factor 3.0 --seed 11
            if ($LASTEXITCODE -ne 0) { throw "perturb_weights.py failed for $g" }
            $anyChanged = $true
        } else {
            Write-Host "[S05] Skip perturb_weights (exists): ${g}_tinc"
        }

        $hsInc = "data/processed/${g}_tinc_hscale.txt"
        if ($Force -or -not (Test-Path $hsInc)) {
            [System.IO.File]::WriteAllText((Join-Path $root $hsInc), "0.04`n")
            $anyChanged = $true
        }
    }

    # Step 2b & 2c: Validate node IDs, edge sets, weight monotonicity, and legacy *_time comparison.
    $valPath = Join-Path $env:TEMP "routepick_s05_validation.json"
    if ($Force -or $anyChanged -or -not (Test-Path $valPath)) {
        Write-Host "[S05] Validating node IDs, edge sets, monotonicity, and legacy comparison ..."
        @'
import hashlib
import json
import sys
from pathlib import Path
import numpy as np
import pandas as pd
from ml.graphs import path
from pipeline.features import haversine_m

out_path = Path(sys.argv[1])
proc = Path("data/processed")
report = {"graphs": {}, "legacy_comparison": {}}

for g in ("da_nang", "ha_noi", "ha_noi_big"):
    base_nodes = pd.read_csv(path(g, "nodes"))
    base_edges = pd.read_csv(path(g, "edges"))
    base_edge_set = set(zip(base_edges["u"].astype(int), base_edges["v"].astype(int)))

    g_info = {
        "nodes": int(len(base_nodes)),
        "edges": int(len(base_edges)),
        "modes": {},
    }

    loaded_edges = {}
    for m in ("tfree", "tpeak", "tinc"):
        mn = pd.read_csv(proc / f"{g}_{m}_nodes.csv")
        me = pd.read_csv(proc / f"{g}_{m}_edges.csv")

        if len(mn) != len(base_nodes):
            sys.exit(f"BLOCKED: {g}_{m} node count {len(mn)} != {len(base_nodes)}")
        if not (mn["id"].to_numpy() == base_nodes["id"].to_numpy()).all():
            sys.exit(f"BLOCKED: {g}_{m} node id mismatch")
        if not (mn["osm_id"].to_numpy() == base_nodes["osm_id"].to_numpy()).all():
            sys.exit(f"BLOCKED: {g}_{m} osm_id mismatch")
        if not (np.allclose(mn["lat"], base_nodes["lat"], rtol=0, atol=1e-12) and
                np.allclose(mn["lon"], base_nodes["lon"], rtol=0, atol=1e-12)):
            sys.exit(f"BLOCKED: {g}_{m} lat/lon mismatch")

        m_set = set(zip(me["u"].astype(int), me["v"].astype(int)))
        diff_missing = len(base_edge_set - m_set)
        diff_extra = len(m_set - base_edge_set)
        if diff_missing != 0 or diff_extra != 0 or len(me) != len(base_edges):
            sys.exit(
                f"BLOCKED: {g}_{m} edge set mismatch vs {g} "
                f"(missing={diff_missing}, extra={diff_extra}, len={len(me)} vs {len(base_edges)})"
            )
        loaded_edges[m] = me.set_index(["u", "v"]).sort_index()

    wf = loaded_edges["tfree"]["length_m"].to_numpy(dtype=float)
    wp = loaded_edges["tpeak"]["length_m"].to_numpy(dtype=float)
    wi = loaded_edges["tinc"]["length_m"].to_numpy(dtype=float)

    bad_peak = int(np.sum(wp < wf - 1e-12))
    bad_inc = int(np.sum(wi < wf - 1e-12))
    if bad_peak > 0:
        sys.exit(f"BLOCKED: {g}_tpeak monotonicity violated on {bad_peak} edges (w_tpeak < w_tfree)")
    if bad_inc > 0:
        sys.exit(f"BLOCKED: {g}_tinc monotonicity violated on {bad_inc} edges (w_tinc < w_tfree)")

    lat = base_nodes["lat"].to_numpy(dtype=float)
    lon = base_nodes["lon"].to_numpy(dtype=float)
    idx_uv = loaded_edges["tfree"].index
    u_arr = idx_uv.get_level_values(0).to_numpy(dtype=int)
    v_arr = idx_uv.get_level_values(1).to_numpy(dtype=int)
    chord_m = haversine_m(lat[u_arr], lon[u_arr], lat[v_arr], lon[v_arr])

    zones_data = json.loads((proc / f"{g}_tinc_zones.json").read_text(encoding="utf-8"))
    g_info["nodes_match_base"] = True
    g_info["edge_set_diff_count"] = 0
    g_info["tpeak_over_tfree_min"] = float(np.min(wp / wf))
    g_info["tpeak_over_tfree_max"] = float(np.max(wp / wf))
    g_info["tinc_over_tfree_min"] = float(np.min(wi / wf))
    g_info["tinc_over_tfree_max"] = float(np.max(wi / wf))
    g_info["tinc_affected_edges"] = int(zones_data["edges_affected"])
    g_info["tinc_affected_share"] = float(zones_data["edges_affected_share"])

    for m, w_arr, hs in (("tfree", wf, 0.04), ("tpeak", wp, 0.047059), ("tinc", wi, 0.04)):
        h_edge = chord_m * hs
        max_over = float(np.max(h_edge - w_arr))
        over_cnt = int(np.sum(h_edge > w_arr + 1e-9))
        g_info["modes"][m] = {
            "h_scale": hs,
            "mean_weight_s": float(np.mean(w_arr)),
            "median_weight_s": float(np.median(w_arr)),
            "p95_weight_s": float(np.quantile(w_arr, 0.95)),
            "max_weight_s": float(np.max(w_arr)),
            "astar_edge_over_count": over_cnt,
            "astar_edge_max_over_s": max_over,
        }

    report["graphs"][g] = g_info

    legacy_edges_path = proc / f"{g}_time_edges.csv"
    if legacy_edges_path.exists():
        new_edges_path = proc / f"{g}_tpeak_edges.csv"
        b_old = legacy_edges_path.read_bytes()
        b_new = new_edges_path.read_bytes()
        old_df = pd.read_csv(legacy_edges_path).set_index(["u", "v"]).sort_index()
        new_df = loaded_edges["tpeak"]
        same_uv = old_df.index.equals(new_df.index)
        max_w_diff = float(np.max(np.abs(old_df["length_m"].to_numpy() - new_df["length_m"].to_numpy()))) if same_uv else -1.0
        report["legacy_comparison"][g] = {
            "legacy_file": legacy_edges_path.as_posix(),
            "new_file": new_edges_path.as_posix(),
            "sha256_legacy": hashlib.sha256(b_old).hexdigest(),
            "sha256_new": hashlib.sha256(b_new).hexdigest(),
            "byte_identical": (b_old == b_new),
            "same_edge_set": bool(same_uv),
            "rows": int(len(new_df)),
            "max_abs_weight_diff_s": max_w_diff,
        }

out_path.write_text(json.dumps(report, indent=2), encoding="utf-8")
print("[S05] Validation OK ->", out_path)
'@ | python - $valPath
        if ($LASTEXITCODE -ne 0) { throw "Graph structural/monotonicity validation failed (BLOCKED)" }
    }

    # Step 3: Compute landmarks (k=16) for <g>_tfree (stale), <g>_tpeak (fresh), <g>_tinc (fresh) and time them.
    New-Item -ItemType Directory -Force -Path "docs/results" | Out-Null
    $lmTimeJson = "docs/results/landmark_recompute_time.json"
    $existingTimes = @{}
    if (Test-Path $lmTimeJson) {
        try {
            $prev = Get-Content -LiteralPath $lmTimeJson -Raw | ConvertFrom-Json
            if ($prev.flat_seconds) {
                foreach ($p in $prev.flat_seconds.PSObject.Properties) {
                    $existingTimes[$p.Name] = [double]$p.Value
                }
            }
        } catch {}
    }

    $flatTimes = @{}
    foreach ($item in $graphs) {
        $g = $item.Slug
        foreach ($m in @("tfree", "tpeak", "tinc")) {
            $cityMode = "${g}_${m}"
            $lmOut = "data/processed/${cityMode}_landmarks.csv"
            if ($Force -or -not (Test-Path $lmOut) -or -not $existingTimes.ContainsKey($cityMode)) {
                Write-Host "[S05] Computing landmarks (k=$LandmarksK) for $cityMode ..."
                $sw = [System.Diagnostics.Stopwatch]::StartNew()
                & $ExeV2 landmarks --graph data/processed --city $cityMode --k $LandmarksK --out $lmOut
                $sw.Stop()
                if ($LASTEXITCODE -ne 0) { throw "landmarks failed for $cityMode" }
                $sec = [math]::Round($sw.Elapsed.TotalSeconds, 4)
                $flatTimes[$cityMode] = $sec
                $anyChanged = $true
                Write-Host ("[S05]   -> {0} ({1:N3} s)" -f $lmOut, $sec)
            } else {
                $flatTimes[$cityMode] = $existingTimes[$cityMode]
                Write-Host ("[S05] Skip landmarks (exists, {0:N3} s): {1}" -f $flatTimes[$cityMode], $lmOut)
            }
        }
    }

    # Step 4: Verify 6 combinations (3 graphs x {tpeak, tinc}), 5 algorithms, first 1000 dev queries.
    $setupMd = "docs/results/time_weights_setup.md"
    if ($Force -or $anyChanged -or -not (Test-Path $lmTimeJson) -or -not (Test-Path $setupMd)) {
        $verifyResults = @{}
        foreach ($item in $graphs) {
            $g = $item.Slug
            $devQ = $item.DevQ
            $lmStale = "data/processed/${g}_tfree_landmarks.csv"
            foreach ($m in @("tpeak", "tinc")) {
                $cityMode = "${g}_${m}"
                $hs = (Get-Content -LiteralPath "data/processed/${cityMode}_hscale.txt" -Raw).Trim()
                $lmFresh = "data/processed/${cityMode}_landmarks.csv"
                Write-Host "[S05] Verifying $cityMode ($VerifyLimit queries, h-scale=$hs) ..."
                $vOut = & $ExeV2 verify --graph data/processed --city $cityMode --queries $devQ --limit $VerifyLimit --algos "dijkstra,astar,bidir,alt_stale,alt_fresh" --h-scale $hs --landmarks-stale $lmStale --landmarks-fresh $lmFresh
                $vExit = $LASTEXITCODE
                $vText = ($vOut -join "`n").Trim()
                Write-Host "      $vText"
                if ($vExit -ne 0 -or $vText -notmatch "mismatches=0\b") {
                    throw "BLOCKED: verify failed on $cityMode (exit=$vExit): $vText"
                }
                $verifyResults[$cityMode] = $vText
            }
        }

        $timesFile = Join-Path $env:TEMP "routepick_s05_times.json"
        $verifyFile = Join-Path $env:TEMP "routepick_s05_verify.json"
        [System.IO.File]::WriteAllText($timesFile, ($flatTimes | ConvertTo-Json -Compress))
        [System.IO.File]::WriteAllText($verifyFile, ($verifyResults | ConvertTo-Json -Compress))

        @'
import json
import subprocess
import sys
import time
from pathlib import Path

val_path = Path(sys.argv[1])
flat_times = json.loads(Path(sys.argv[2]).read_text(encoding="utf-8-sig"))
verify_texts = json.loads(Path(sys.argv[3]).read_text(encoding="utf-8-sig"))
k_lm = int(sys.argv[4])
verify_limit = int(sys.argv[5])

val = json.loads(val_path.read_text(encoding="utf-8"))
try:
    commit = subprocess.check_output(["git", "rev-parse", "--short", "HEAD"], text=True).strip()
except Exception:
    commit = "unknown"

recompute_by_graph = {}
combinations = []
for g in ("da_nang", "ha_noi", "ha_noi_big"):
    recompute_by_graph[g] = {
        m: float(flat_times[f"{g}_{m}"]) for m in ("tfree", "tpeak", "tinc")
    }
    g_val = val["graphs"][g]
    for m, vmax_kmh, vmax_ms, hs_str in (
        ("tpeak", 76.5, 21.25, "0.047059"),
        ("tinc", 90.0, 25.0, "0.04"),
    ):
        key = f"{g}_{m}"
        vtxt = verify_texts[key]
        checked = verify_limit
        mismatches = 0
        unreachable = 0
        for tok in vtxt.split():
            if tok.startswith("checked="):
                checked = int(tok.split("=", 1)[1])
            elif tok.startswith("mismatches="):
                mismatches = int(tok.split("=", 1)[1])
            elif tok.startswith("unreachable="):
                unreachable = int(tok.split("=", 1)[1])
        combinations.append({
            "graph": g,
            "mode": m,
            "slug": key,
            "nodes": g_val["nodes"],
            "edges": g_val["edges"],
            "v_max_kmh": vmax_kmh,
            "v_max_ms": vmax_ms,
            "h_scale": float(hs_str),
            "h_scale_str": hs_str,
            "stale_landmarks": f"data/processed/{g}_tfree_landmarks.csv",
            "fresh_landmarks": f"data/processed/{key}_landmarks.csv",
            "stale_compute_seconds": float(flat_times[f"{g}_tfree"]),
            "fresh_recompute_seconds": float(flat_times[key]),
            "verify_algos": ["dijkstra", "astar", "bidir", "alt_stale", "alt_fresh"],
            "verify_checked": checked,
            "verify_mismatches": mismatches,
            "verify_unreachable": unreachable,
            "verify_output": vtxt,
        })

json_out = {
    "experiment": "S05_time_weights_setup",
    "git_commit": commit,
    "generated_at": time.strftime("%Y-%m-%dT%H:%M:%S"),
    "config": {
        "exe": "benchmark/build/routepick_bench_v2.exe",
        "pbf": "data/raw/vietnam-latest.osm.pbf",
        "landmarks_k": k_lm,
        "verify_limit": verify_limit,
        "verify_tolerance": 1e-6,
        "incident_perturbation": {
            "n_zones": 5,
            "radius_m": 1500.0,
            "factor": 3.0,
            "seed": 11,
        },
        "h_scale_by_mode": {
            "tfree": 0.04,
            "tinc": 0.04,
            "tpeak": 0.047059,
        },
    },
    "recompute_seconds": recompute_by_graph,
    "flat_seconds": {k: float(v) for k, v in sorted(flat_times.items())},
    "graphs": val["graphs"],
    "legacy_comparison": val["legacy_comparison"],
    "combinations": combinations,
}

Path("docs/results/landmark_recompute_time.json").write_text(
    json.dumps(json_out, indent=2, ensure_ascii=False), encoding="utf-8"
)

lines = [
    "# Thi\u1ebft l\u1eadp \u0111\u1ed3 th\u1ecb tr\u1ecdng s\u1ed1 th\u1eddi gian v\u00e0 ki\u1ec3m ch\u1ee9ng ALT (S05)",
    "",
    f"- **Commit:** `{commit}`",
    "- **Binary ki\u1ec3m ch\u1ee9ng:** `benchmark/build/routepick_bench_v2.exe`",
    f"- **S\u1ed1 landmark (`k`):** {k_lm} (hai chi\u1ec1u `out`/`in`, \u0111\u1ecbnh d\u1ea1ng `%.9f`)",
    "- **C\u1ea5u h\u00ecnh s\u1ef1 c\u1ed1 (`tinc`):** 5 v\u00f9ng tr\u00f2n b\u00e1n k\u00ednh 1.500 m quanh 5 \u0111\u1ec9nh ng\u1eabu nhi\u00ean (`seed=11`), nh\u00e2n 3 tr\u1ecdng s\u1ed1 `tfree` cho c\u00e1c c\u1ea1nh c\u00f3 trung \u0111i\u1ec3m n\u1eb1m trong v\u00f9ng.",
    f"- **Ki\u1ec3m ch\u1ee9ng (`verify`):** {verify_limit} truy v\u1ea5n \u0111\u1ea7u c\u1ee7a t\u1eadp `dev_q`, 5 thu\u1eadt to\u00e1n (`dijkstra, astar, bidir, alt_stale, alt_fresh`), dung sai `1e-6`.",
    "",
    "## 1. B\u1ea3ng 6 t\u1ed5 h\u1ee3p (\u0111\u1ed3 th\u1ecb \u00d7 ch\u1ebf \u0111\u1ed9)",
    "",
    "| \u0110\u1ed3 th\u1ecb | Ch\u1ebf \u0111\u1ed9 | Slug | S\u1ed1 \u0111\u1ec9nh | S\u1ed1 c\u1ea1nh c\u00f3 h\u01b0\u1edbng | `v_max` (km/h) | `v_max` (m/s) | `h-scale` | T\u00ednh `stale` `tfree` (s) | T\u00ednh l\u1ea1i `fresh` (s) | K\u1ebft qu\u1ea3 `verify` |",
    "|---|---|---|---:|---:|---:|---:|---:|---:|---:|---|",
]
for c in combinations:
    lines.append(
        f"| `{c['graph']}` | `{c['mode']}` | `{c['slug']}` | {c['nodes']:,} | {c['edges']:,} | "
        f"{c['v_max_kmh']:.1f} | {c['v_max_ms']:.2f} | `{c['h_scale_str']}` | "
        f"{c['stale_compute_seconds']:.3f} | {c['fresh_recompute_seconds']:.3f} | "
        f"`checked={c['verify_checked']} mismatches={c['verify_mismatches']}` |"
    )

lines.extend([
    "",
    "## 2. Ki\u1ec3m tra kh\u1edbp \u0111\u1ec9nh, t\u1eadp c\u1ea1nh v\u00e0 t\u00ednh \u0111\u01a1n \u0111i\u1ec7u tr\u1ecdng s\u1ed1",
    "",
    "| \u0110\u1ed3 th\u1ecb | Kh\u1edbp `nodes.csv` (`id, osm_id, lat, lon`) | S\u1ed1 c\u1ea1nh l\u1ec7ch so v\u1edbi `length` | `min(w_tpeak / w_tfree)` | `max(w_tpeak / w_tfree)` | C\u1ea1nh b\u1ecb \u1ea3nh h\u01b0\u1edfng b\u1edfi `tinc` | `min(w_tinc / w_tfree)` | `max(w_tinc / w_tfree)` |",
    "|---|---|---:|---:|---:|---:|---:|---:|",
])
for g in ("da_nang", "ha_noi", "ha_noi_big"):
    gv = val["graphs"][g]
    lines.append(
        f"| `{g}` | Kh\u1edbp 100% | {gv['edge_set_diff_count']} | "
        f"{gv['tpeak_over_tfree_min']:.6f} | {gv['tpeak_over_tfree_max']:.6f} | "
        f"{gv['tinc_affected_edges']:,} ({100.0 * gv['tinc_affected_share']:.2f}%) | "
        f"{gv['tinc_over_tfree_min']:.6f} | {gv['tinc_over_tfree_max']:.6f} |"
    )

if val["legacy_comparison"]:
    lines.extend([
        "",
        "## 3. \u0110\u1ed1i chi\u1ebfu b\u1ed9 m\u1edbi `<g>_tpeak_edges.csv` v\u1edbi b\u1ed9 c\u0169 `<g>_time_edges.csv`",
        "",
        "| \u0110\u1ed3 th\u1ecb | File c\u0169 | File m\u1edbi | Kh\u1edbp t\u1eadp c\u1ea1nh `(u,v)` | Tr\u00f9ng byte | \u0110\u1ed9 l\u1ec7ch tr\u1ecdng s\u1ed1 tuy\u1ec7t \u0111\u1ed1i l\u1edbn nh\u1ea5t (s) |",
        "|---|---|---|---|---|---:|",
    ])
    for g, lc in val["legacy_comparison"].items():
        lines.append(
            f"| `{g}` | `{lc['legacy_file']}` | `{lc['new_file']}` | "
            f"{'C\u00f3' if lc['same_edge_set'] else 'Kh\u00f4ng'} | "
            f"{'C\u00f3' if lc['byte_identical'] else 'Kh\u00f4ng'} | "
            f"{lc['max_abs_weight_diff_s']:.3e} |"
        )

lines.append("")
Path("docs/results/time_weights_setup.md").write_text("\n".join(lines), encoding="utf-8")
print("[S05] Wrote docs/results/landmark_recompute_time.json and docs/results/time_weights_setup.md")
'@ | python - $valPath $timesFile $verifyFile $LandmarksK $VerifyLimit
        if ($LASTEXITCODE -ne 0) { throw "Failed to write JSON/Markdown results" }
    } else {
        Write-Host "[S05] Skip verify & report write (all outputs up-to-date; pass -Force to re-run)"
    }
} finally {
    Pop-Location
    & powershell -NoProfile -ExecutionPolicy Bypass -File $lockScript heavy-end $Session
}
