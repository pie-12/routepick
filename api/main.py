"""RoutePick API.

Serves the demo: pick two points, run the three algorithms for real, ask the
selector which one to trust, and return the evidence (timings, node counts,
route geometry, model confidence).

Run from the repository root:
    uvicorn api.main:app --reload --port 8000

The C++ benchmark binary (v1 exe, `solve` unchanged) is reused for the live
runs, so the numbers shown in the browser come from the same implementation that
produced the training data.

v2 serving follows `ml/freeze_v2.json` through `ml/models/<graph>_deploy_v2/
deploy.json` (written by scripts/deploy_models_v2.py): V2 features
(`ctx.features` + `pipeline.features_v2.add_v2_columns`), a pure-NumPy G2/G3
cost gate and the measured decision cost. Cities are discovered from the
registry `ml.graphs`; graphs and models are loaded lazily.
"""
from __future__ import annotations

import json
import sqlite3
import subprocess
import sys
from functools import lru_cache
from pathlib import Path

import joblib
import numpy as np
import pandas as pd
from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "pipeline"))
from features import CityContext  # noqa: E402
from ml.graphs import ALL, GRAPHS  # noqa: E402
from ml.graphs import path as graph_path  # noqa: E402
from pipeline.features_v2 import add_v2_columns  # noqa: E402

from .schemas import (  # noqa: E402
    AlgorithmResult,
    BenchmarkSummary,
    CityInfo,
    ModelChoice,
    PointInPath,
    QueryRequest,
    QueryResponse,
    SampleQuery,
)

PROCESSED = ROOT / "data" / "processed"
MODELS = ROOT / "ml" / "models"
WEB_PUBLIC = ROOT / "web" / "public"
RESULTS = ROOT / "docs" / "results"
BENCH_EXE = ROOT / "benchmark" / "build" / "routepick_bench.exe"
DB_PATH = ROOT / "data" / "routepick.db"

DEPLOY_SUFFIX = "_deploy_v2"
DEFAULT_CITY = "da_nang"
CACHE_SIZE = 8  # >= number of deployable graphs; large graphs are loaded lazily
ALGOS = ("dijkstra", "astar", "bidir")
DEFAULT_TAU = 0.40
V2_VARIANTS = {"V1", "V1a", "V2"}

app = FastAPI(title="RoutePick API", version="2.0.0",
              description="Query-level algorithm selection for shortest paths on Vietnamese road networks.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:4173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------------------------------
# city registry (dynamic)
# --------------------------------------------------------------------------
def model_dir(city: str) -> Path:
    return MODELS / f"{city}{DEPLOY_SUFFIX}"


def is_deployed(city: str) -> bool:
    """A graph is served only if its graph files and its v2 deployment exist."""
    d = model_dir(city)
    return (
        city in GRAPHS
        and not GRAPHS[city].get("excluded")
        and (PROCESSED / f"{city}_nodes.csv").exists()
        and (PROCESSED / f"{city}_edges.csv").exists()
        and (d / "deploy.json").exists()
        and (d / "model.onnx").exists()
    )


def deployed_cities() -> list[str]:
    return [g for g in ALL if is_deployed(g)]


def require_city(city: str) -> None:
    if city not in GRAPHS:
        raise HTTPException(status_code=404, detail=f"unknown city '{city}'")
    if not is_deployed(city):
        raise HTTPException(status_code=503, detail=f"city '{city}' is not deployed (graph or v2 model missing)")


# --------------------------------------------------------------------------
# cached resources
# --------------------------------------------------------------------------
@lru_cache(maxsize=CACHE_SIZE)
def _context(city: str) -> CityContext:
    return CityContext(PROCESSED, city)


def context(city: str) -> CityContext:
    require_city(city)
    return _context(city)


class OnnxSelector:
    """Serving wrapper: ONNX runtime keeps single-query latency in the tens of
    microseconds, while sklearn's per-call overhead for one row is tens of ms."""

    def __init__(self, session, features: list[str], classes: list[str]):
        self.session = session
        self.input_name = session.get_inputs()[0].name
        self.features = features
        self.classes_ = np.asarray(classes)

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        arr = X[self.features].astype(np.float32).fillna(0.0).to_numpy()
        return np.asarray(self.session.run(None, {self.input_name: arr})[1], dtype=float)


class SklearnSelector:
    def __init__(self, model, features: list[str]):
        self.model = model
        self.features = features
        self.classes_ = np.asarray(model.classes_)

    def predict_proba(self, X: pd.DataFrame) -> np.ndarray:
        return np.asarray(self.model.predict_proba(X[self.features].astype(float).fillna(0.0)), dtype=float)


@lru_cache(maxsize=CACHE_SIZE)
def _selector(city: str):
    d = model_dir(city)
    feats = json.loads((d / "features.json").read_text(encoding="utf-8"))
    onnx_path = d / "model.onnx"
    classes_path = d / "classes.json"
    if onnx_path.exists() and classes_path.exists():
        try:
            import onnxruntime as ort

            session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
            return OnnxSelector(session, feats, json.loads(classes_path.read_text(encoding="utf-8")))
        except Exception:  # fall back to sklearn if onnxruntime is unavailable
            pass
    model_path = d / "model.joblib"
    if not model_path.exists():
        raise HTTPException(status_code=503, detail=f"model for '{city}' is not trained yet")
    return SklearnSelector(joblib.load(model_path), feats)


def selector(city: str):
    require_city(city)
    return _selector(city)


@lru_cache(maxsize=32)
def _deploy_config(city: str) -> dict:
    return json.loads((model_dir(city) / "deploy.json").read_text(encoding="utf-8"))


def deploy_config(city: str) -> dict:
    require_city(city)
    return _deploy_config(city)


@lru_cache(maxsize=32)
def graphfeat(city: str) -> dict:
    p = graph_path(city, "graphfeat")
    return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}


@lru_cache(maxsize=32)
def sample_queries(city: str) -> pd.DataFrame:
    path = graph_path(city, "dev_q")
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


def map_meta(city: str) -> dict:
    p = WEB_PUBLIC / f"{city}.meta.json"
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}


# --------------------------------------------------------------------------
# decision logic
# --------------------------------------------------------------------------
def query_features(city: str, ctx: CityContext, cfg: dict, source: int, target: int) -> pd.DataFrame:
    """Same features as training: v1 extraction, then the V2 transformation."""
    row = ctx.features([source], [target])
    if cfg.get("variant") in V2_VARIANTS:
        row = add_v2_columns(row, graphfeat(city))
    return row


def gate_decision(cfg: dict, row: pd.DataFrame) -> dict:
    """Should the selector be called? Pure NumPy, formula read from deploy.json.

    G0: always. G1: euclidean >= gate_km. G2: T_hat_base > theta (log-linear).
    G3: predicted saving > c. Returns the decision and the quantities shown in the UI.
    """
    gate = cfg.get("gate") or {"type": "G1", "gate_km": cfg.get("gate_km", 10.0)}
    gtype = str(gate.get("type", gate.get("gate", "G1")))
    out = {"type": gtype, "call_model": True, "t_base_hat_ms": None, "theta_ms": None}
    if gtype == "G0":
        return out
    if gtype == "G1":
        km = float(gate.get("gate_km", cfg.get("gate_km", 10.0)))
        out["call_model"] = float(row["euclidean_m"].iloc[0]) / 1000.0 >= km
        out["theta_ms"] = km  # kilometres for G1
        return out
    cols = list(gate["columns"])
    x = row[cols].to_numpy(dtype=np.float64)[0]
    z = (x - np.asarray(gate["mean"], dtype=np.float64)) / np.asarray(gate["scale"], dtype=np.float64)
    val = float(np.dot(z, np.asarray(gate["coef"], dtype=np.float64)) + float(gate["intercept"]))
    rule = gate.get("theta_rule", {})
    if gtype == "G2":
        theta = rule.get("theta_ms", rule.get("pooled_theta_ms"))
        theta = float("inf") if theta is None else float(theta)
        t_hat = float(np.exp(np.clip(val, -50.0, 50.0)))
        out.update(t_base_hat_ms=t_hat, theta_ms=None if not np.isfinite(theta) else theta,
                   call_model=bool(np.isfinite(theta) and t_hat > theta))
    elif gtype == "G3":
        c_ms = float(rule.get("c_ms", 0.051))
        out.update(t_base_hat_ms=val, theta_ms=c_ms, call_model=bool(val > c_ms))
    else:
        raise HTTPException(status_code=500, detail=f"unsupported gate type '{gtype}'")
    return out


def log_prediction(city: str, source: int, target: int, pick: str, confidence: float, tau: float,
                   fallback: bool, applied: str, live_best: str, live_best_ms: float, applied_ms: float) -> None:
    """Best-effort audit trail; the demo must keep working if the DB is absent."""
    if not DB_PATH.exists():
        return
    try:
        with sqlite3.connect(DB_PATH) as con:
            con.execute(
                "INSERT INTO prediction (city, source, target, predicted, confidence, threshold, fallback, "
                "applied, live_best, live_best_ms, applied_ms) VALUES (?,?,?,?,?,?,?,?,?,?,?)",
                (city, source, target, pick, confidence, tau, int(fallback), applied, live_best, live_best_ms, applied_ms),
            )
    except sqlite3.Error:
        pass


def run_solver(city: str, source: int, target: int, repeat: int = 3) -> dict:
    if not BENCH_EXE.exists():
        raise HTTPException(status_code=503, detail="benchmark binary missing: run scripts/build_bench.ps1")
    # Relative paths + cwd: Windows passes the command line through the ANSI
    # code page, so an absolute path containing "Đồ án" would arrive mangled.
    cmd = [
        str(BENCH_EXE), "solve",
        "--graph", "data/processed",
        "--city", city,
        "--source", str(source),
        "--target", str(target),
        "--repeat", str(repeat),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=120, check=True, cwd=str(ROOT))
    except subprocess.CalledProcessError as exc:
        raise HTTPException(status_code=500, detail=f"solver failed: {exc.stderr[-400:]}") from exc
    except subprocess.TimeoutExpired as exc:
        raise HTTPException(status_code=504, detail="solver timed out") from exc
    return json.loads(proc.stdout)


@app.on_event("startup")
def warm_cache() -> None:
    """Load only the default graph up front; the others load on first use (RAM)."""
    if is_deployed(DEFAULT_CITY):
        try:
            context(DEFAULT_CITY)
            selector(DEFAULT_CITY)
        except Exception:
            pass


# --------------------------------------------------------------------------
# endpoints
# --------------------------------------------------------------------------
@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "routepick-api", "version": app.version}


@app.get("/cities", response_model=list[CityInfo])
def cities() -> list[CityInfo]:
    out = []
    for city in deployed_cities():
        stats_path = PROCESSED / f"{city}_graph.json"
        if not stats_path.exists():
            continue
        stats = json.loads(stats_path.read_text(encoding="utf-8"))
        cfg = _deploy_config(city)
        out.append(
            CityInfo(
                city=city,
                label=GRAPHS[city]["label"],
                nodes=int(stats["nodes"]),
                edges=int(stats["edges_directed"]),
                bbox=stats.get("bbox_lonlat", []),
                has_model=True,
                gate_type=cfg.get("gate_type"),
                best_fixed=cfg.get("best_fixed"),
                variant=cfg.get("variant"),
                simplified_map=float(map_meta(city).get("min_edge_m", 0) or 0) > 0,
            )
        )
    return out


@app.get("/graph/{city}")
def graph_stats(city: str) -> dict:
    ctx = context(city)
    return ctx.stats or {"city": city, "nodes": ctx.n_nodes, "edges": ctx.n_edges}


@app.get("/nearest/{city}", response_model=SampleQuery)
def nearest(city: str, lat: float = Query(...), lon: float = Query(...)) -> SampleQuery:
    ctx = context(city)
    node = ctx.nearest_node(lat, lon)
    node_lat, node_lon = ctx.coord([node])
    return SampleQuery(
        query_id=-1,
        source=int(node),
        target=int(node),
        source_lat=float(node_lat[0]),
        source_lon=float(node_lon[0]),
        target_lat=float(node_lat[0]),
        target_lon=float(node_lon[0]),
        euclidean_m=0.0,
        bucket="",
    )


@app.get("/queries/sample/{city}", response_model=list[SampleQuery])
def queries_sample(city: str, n: int = 20, seed: int = 7, bucket: str | None = None) -> list[SampleQuery]:
    ctx = context(city)
    df = sample_queries(city)
    if df.empty:
        raise HTTPException(status_code=404, detail=f"no queries for '{city}'")
    if bucket:
        df = df[df["bucket"] == bucket]
        if df.empty:
            raise HTTPException(status_code=404, detail=f"no '{bucket}' queries for '{city}'")
    take = df.sample(n=min(n, len(df)), random_state=seed)
    s_lat, s_lon = ctx.coord(take["source"])
    t_lat, t_lon = ctx.coord(take["target"])
    return [
        SampleQuery(
            query_id=int(row.query_id),
            source=int(row.source),
            target=int(row.target),
            source_lat=float(s_lat[i]),
            source_lon=float(s_lon[i]),
            target_lat=float(t_lat[i]),
            target_lon=float(t_lon[i]),
            euclidean_m=float(row.euclidean_m),
            bucket=str(row.bucket),
        )
        for i, row in enumerate(take.itertuples())
    ]


@app.get("/queries/{city}/{query_id}", response_model=SampleQuery)
def query_by_id(city: str, query_id: int) -> SampleQuery:
    """One specific benchmark query, for reproducible demos (?q=<id> in the web UI)."""
    ctx = context(city)
    df = sample_queries(city)
    if df.empty or query_id not in set(df["query_id"]):
        raise HTTPException(status_code=404, detail=f"query {query_id} not found for '{city}'")
    row = df[df["query_id"] == query_id].iloc[0]
    s_lat, s_lon = ctx.coord([int(row.source)])
    t_lat, t_lon = ctx.coord([int(row.target)])
    return SampleQuery(
        query_id=int(row.query_id),
        source=int(row.source),
        target=int(row.target),
        source_lat=float(s_lat[0]),
        source_lon=float(s_lon[0]),
        target_lat=float(t_lat[0]),
        target_lon=float(t_lon[0]),
        euclidean_m=float(row.euclidean_m),
        bucket=str(row.bucket),
    )


@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest) -> QueryResponse:
    ctx = context(req.city)
    sel = selector(req.city)
    cfg = deploy_config(req.city)
    feats = sel.features
    tau = DEFAULT_TAU if req.tau is None else float(req.tau)

    if not (0 <= req.source < ctx.n_nodes and 0 <= req.target < ctx.n_nodes):
        raise HTTPException(status_code=400, detail="source/target node id out of range")
    if req.source == req.target:
        raise HTTPException(status_code=400, detail="source and target must differ")

    live = run_solver(req.city, req.source, req.target, repeat=req.repeat)
    results = live["results"]
    by_name = {r["algorithm"]: r for r in results}

    # Features exactly as in training (v1 extraction + V2 transformation).
    row = query_features(req.city, ctx, cfg, req.source, req.target)
    missing = [f for f in feats if f not in row.columns]
    if missing:
        raise HTTPException(status_code=500, detail=f"feature mismatch: missing {missing}")

    euclidean_m = float(row["euclidean_m"].iloc[0])
    gate = gate_decision(cfg, row)
    gated = not gate["call_model"]
    gate_cost_us = float(cfg.get("gate_cost_us", 0.0))
    model_cost_us = float(cfg.get("overhead_us", 108.8347))
    baseline = cfg.get("best_fixed", "bidir")

    if gated:
        # Below the gate run B_dev and never pay for the model.
        proba = np.zeros(len(ALGOS))
        classes = list(ALGOS)
        pick = baseline
        confidence = 1.0
        decision_us = gate_cost_us
    else:
        X = row[feats].astype(float).fillna(0.0)
        proba = sel.predict_proba(X)[0]
        classes = list(sel.classes_)
        pick = classes[int(np.argmax(proba))]
        confidence = float(np.max(proba))
        decision_us = gate_cost_us + model_cost_us
    chosen = pick

    chosen_res = by_name.get(chosen) or results[0]
    live_best = min(results, key=lambda r: r["runtime_ms"])
    speedup_vs_live_best = float(live_best["runtime_ms"] / chosen_res["runtime_ms"]) if chosen_res["runtime_ms"] else None

    log_prediction(
        city=req.city, source=req.source, target=req.target, pick=pick, confidence=confidence, tau=tau,
        fallback=False, applied=chosen, live_best=live_best["algorithm"],
        live_best_ms=float(live_best["runtime_ms"]), applied_ms=float(chosen_res["runtime_ms"]),
    )

    gtype = gate["type"]
    km = euclidean_m / 1000.0
    if gtype in ("G2", "G3"):
        what = (f"T̂_base = {gate['t_base_hat_ms']:.2f} ms" if gtype == "G2"
                else f"tiết kiệm dự đoán = {gate['t_base_hat_ms']:.3f} ms")
        thr = (f"ngưỡng θ = {gate['theta_ms']:.2f} ms" if gtype == "G2"
               else f"ngưỡng c = {gate['theta_ms']:.3f} ms")
        head = f"Cổng {gtype} ({gate_cost_us:.1f} µs): {what} {'≤' if gated else '>'} {thr}"
    else:
        head = f"Cổng {gtype}: truy vấn {km:.2f} km"
    note = (
        f"{head}: không gọi model, dùng thuật toán cố định tốt nhất trên dev ({chosen}); "
        f"chi phí quyết định ~{decision_us:.1f} µs."
        if gated
        else f"{head}: gọi model ({pick}, {confidence:.2f}); chi phí quyết định ~{decision_us:.0f} µs "
             f"(cổng {gate_cost_us:.1f} + model và đặc trưng {model_cost_us:.0f})."
    )

    return QueryResponse(
        status="ok",
        city=req.city,
        source=req.source,
        target=req.target,
        euclidean_m=euclidean_m,
        results=[
            AlgorithmResult(
                name=r["algorithm"],
                runtime_ms=float(r["runtime_ms"]),
                path_length_m=float(r["path_length_m"]),
                nodes_expanded=int(r["nodes_expanded"]),
                is_model_choice=(r["algorithm"] == chosen),
                is_live_best=(r["algorithm"] == live_best["algorithm"]),
            )
            for r in results
        ],
        model=ModelChoice(
            algorithm=pick,
            confidence=confidence,
            probabilities={c: float(p) for c, p in zip(classes, proba)},
            threshold=gate["theta_ms"],
            fallback=False,
            applied_algorithm=chosen,
            gated=gated,
            decision_us=decision_us,
            gate_type=gtype,
            gate_cost_us=gate_cost_us,
            model_cost_us=model_cost_us,
            t_base_hat_ms=gate["t_base_hat_ms"],
            theta_ms=gate["theta_ms"],
            baseline=baseline,
            variant=cfg.get("variant"),
        ),
        path=[PointInPath(lat=p["lat"], lon=p["lon"], node=int(p["node"])) for p in chosen_res.get("path", [])],
        speedup_vs_live_best=speedup_vs_live_best,
        note=note,
    )


@app.get("/history")
def history(limit: int = 20) -> list[dict]:
    """Recent live predictions, newest first (audit trail for the demo)."""
    if not DB_PATH.exists():
        return []
    try:
        with sqlite3.connect(DB_PATH) as con:
            con.row_factory = sqlite3.Row
            rows = con.execute(
                "SELECT created_at, city, source, target, predicted, confidence, fallback, applied, "
                "live_best, live_best_ms, applied_ms FROM prediction ORDER BY id DESC LIMIT ?",
                (max(1, min(limit, 200)),),
            ).fetchall()
        return [dict(r) for r in rows]
    except sqlite3.Error:
        return []


def _v1_rows() -> list[dict]:
    """Frozen v1 holdout numbers (read as they are; nothing recomputed here)."""
    holdout_path = RESULTS / "holdout_results.json"
    rows_by_name: dict = {}
    if holdout_path.exists():
        payload = json.loads(holdout_path.read_text(encoding="utf-8"))
        rows_by_name = {r["dataset"]: r for r in payload.get("rows", [])}
    out = []
    for city in deployed_cities():
        stats_path = PROCESSED / f"{city}_graph.json"
        r = rows_by_name.get(GRAPHS[city]["label"])
        if r is None or not stats_path.exists():
            continue
        stats = json.loads(stats_path.read_text(encoding="utf-8"))
        g = r.get("gated", {})
        out.append({
            "city": city,
            "label": GRAPHS[city]["label"],
            "nodes": stats.get("nodes"),
            "edges": stats.get("edges_directed"),
            "best_model": "MLP + cổng 10 km",
            "gate_km": r.get("gate_km", 10.0),
            "coverage_pct": r.get("coverage_pct"),
            "net_speedup": g.get("net_speedup"),
            "ci": g.get("ci"),
            "time_reduction_pct": g.get("time_reduction_pct"),
            "median_delta_pct": g.get("median_delta_pct"),
            "p95_delta_pct": g.get("p95_delta_pct"),
            "oracle": r.get("oracle"),
            "baseline": r.get("baseline"),
            "source": "v1: holdout 2,000 queries",
            "version": "v1",
        })
    return out


@app.get("/benchmark/summary", response_model=BenchmarkSummary)
def benchmark_summary() -> BenchmarkSummary:
    """Both result sources, labelled. v2 (docs/results/RESULTS_FINAL_V2.json) is
    passed through untouched once S10 has produced it; v1 is the fallback."""
    v1 = _v1_rows()
    v2_path = RESULTS / "RESULTS_FINAL_V2.json"
    v2 = None
    if v2_path.exists():
        try:
            v2 = {"version": "v2", "source": "docs/results/RESULTS_FINAL_V2.json",
                  "data": json.loads(v2_path.read_text(encoding="utf-8"))}
        except (OSError, ValueError):
            v2 = None
    return BenchmarkSummary(status="ok", cities=v1, primary="v2" if v2 else "v1", v1=v1, v2=v2)
