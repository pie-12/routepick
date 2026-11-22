"""RoutePick API.

Serves the demo: pick two points, run the three algorithms for real, ask the
selector which one to trust, and return the evidence (timings, node counts,
route geometry, model confidence).

Run from the repository root:
    uvicorn api.main:app --reload --port 8000

The C++ benchmark binary is reused for the live runs, so the numbers shown in
the browser come from the same implementation that produced the training data.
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
sys.path.insert(0, str(ROOT / "pipeline"))
from features import CityContext  # noqa: E402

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
BENCH_DIR = ROOT / "data" / "benchmarks"
MODELS = ROOT / "ml" / "models"
BENCH_EXE = ROOT / "benchmark" / "build" / "routepick_bench.exe"
DB_PATH = ROOT / "data" / "routepick.db"

CITY_LABELS = {"da_nang": "Đà Nẵng", "ha_noi": "Hà Nội"}
ALGOS = ("dijkstra", "astar", "bidir")
DEFAULT_TAU = 0.40

app = FastAPI(title="RoutePick API", version="1.0.0",
              description="Query-level algorithm selection for shortest paths on Vietnamese road networks.")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173", "http://localhost:4173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# --------------------------------------------------------------------------
# cached resources
# --------------------------------------------------------------------------
@lru_cache(maxsize=4)
def context(city: str) -> CityContext:
    if city not in CITY_LABELS:
        raise HTTPException(status_code=404, detail=f"unknown city '{city}'")
    if not (PROCESSED / f"{city}_nodes.csv").exists():
        raise HTTPException(status_code=503, detail=f"graph for '{city}' is not built yet")
    return CityContext(PROCESSED, city)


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


@lru_cache(maxsize=4)
def selector(city: str):
    model_dir = MODELS / city
    model_path = model_dir / "model.joblib"
    if not model_path.exists():
        raise HTTPException(status_code=503, detail=f"model for '{city}' is not trained yet")
    feats = json.loads((model_dir / "features.json").read_text(encoding="utf-8"))

    onnx_path = model_dir / "model.onnx"
    classes_path = model_dir / "classes.json"
    if onnx_path.exists() and classes_path.exists():
        try:
            import onnxruntime as ort

            session = ort.InferenceSession(str(onnx_path), providers=["CPUExecutionProvider"])
            return OnnxSelector(session, feats, json.loads(classes_path.read_text(encoding="utf-8")))
        except Exception:  # fall back to sklearn if onnxruntime is unavailable
            pass

    return SklearnSelector(joblib.load(model_path), feats)


@lru_cache(maxsize=4)
def deploy_config(city: str) -> dict:
    path = MODELS / city / "deploy.json"
    if path.exists():
        return json.loads(path.read_text(encoding="utf-8"))
    return {"gate_km": 10.0, "overhead_us": 51.0, "best_fixed": "bidir", "model": "mlp"}


@lru_cache(maxsize=4)
def sample_queries(city: str) -> pd.DataFrame:
    path = PROCESSED / f"{city}_queries.csv"
    if not path.exists():
        return pd.DataFrame()
    return pd.read_csv(path)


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
    """Load graphs and models up front so the first demo click is not slow."""
    for city in CITY_LABELS:
        try:
            context(city)
            selector(city)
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
    for city, label in CITY_LABELS.items():
        stats_path = PROCESSED / f"{city}_graph.json"
        if not stats_path.exists():
            continue
        stats = json.loads(stats_path.read_text(encoding="utf-8"))
        ctx = context(city)
        out.append(
            CityInfo(
                city=city,
                label=label,
                nodes=int(stats.get("nodes", ctx.n_nodes)),
                edges=int(stats.get("edges_directed", ctx.n_edges)),
                bbox=stats.get("bbox_lonlat", []),
                has_model=(MODELS / city / "model.joblib").exists(),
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
def queries_sample(city: str, n: int = 20, seed: int = 7) -> list[SampleQuery]:
    ctx = context(city)
    df = sample_queries(city)
    if df.empty:
        raise HTTPException(status_code=404, detail=f"no queries for '{city}'")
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
    feats = sel.features
    tau = DEFAULT_TAU if req.tau is None else float(req.tau)

    if not (0 <= req.source < ctx.n_nodes and 0 <= req.target < ctx.n_nodes):
        raise HTTPException(status_code=400, detail="source/target node id out of range")
    if req.source == req.target:
        raise HTTPException(status_code=400, detail="source and target must differ")

    live = run_solver(req.city, req.source, req.target, repeat=req.repeat)
    results = live["results"]
    by_name = {r["algorithm"]: r for r in results}

    # Model decision on exactly the features used in training.
    row = ctx.features([req.source], [req.target])
    missing = [f for f in feats if f not in row.columns]
    if missing:
        raise HTTPException(status_code=500, detail=f"feature mismatch: missing {missing}")

    cfg = deploy_config(req.city)
    gate_km = float(cfg.get("gate_km", 10.0))
    euclidean_m = float(row["euclidean_m"].iloc[0])
    gated = euclidean_m / 1000.0 < gate_km

    if gated:
        # Frozen policy: below the gate run the best fixed algorithm and do not
        # pay the 51 us decision cost at all.
        proba = np.zeros(len(ALGOS))
        classes = list(ALGOS)
        pick = cfg.get("best_fixed", "bidir")
        confidence = 1.0
        chosen = pick
        decision_us = 3.0  # feature extraction only
    else:
        X = row[feats].astype(float).fillna(0.0)
        proba = sel.predict_proba(X)[0]
        classes = list(sel.classes_)
        pick = classes[int(np.argmax(proba))]
        confidence = float(np.max(proba))
        chosen = pick
        decision_us = float(cfg.get("overhead_us", 51.0))

    fallback = False
    chosen_res = by_name.get(chosen) or results[0]

    live_best = min(results, key=lambda r: r["runtime_ms"])
    speedup_vs_live_best = float(live_best["runtime_ms"] / chosen_res["runtime_ms"]) if chosen_res["runtime_ms"] else None

    log_prediction(
        city=req.city, source=req.source, target=req.target, pick=pick, confidence=confidence, tau=tau,
        fallback=fallback, applied=chosen, live_best=live_best["algorithm"],
        live_best_ms=float(live_best["runtime_ms"]), applied_ms=float(chosen_res["runtime_ms"]),
    )

    return QueryResponse(
        status="ok",
        city=req.city,
        source=req.source,
        target=req.target,
        euclidean_m=float(row["euclidean_m"].iloc[0]),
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
            threshold=gate_km,
            fallback=False,
            applied_algorithm=chosen,
            gated=gated,
            decision_us=decision_us,
        ),
        path=[PointInPath(lat=p["lat"], lon=p["lon"], node=int(p["node"])) for p in chosen_res.get("path", [])],
        speedup_vs_live_best=speedup_vs_live_best,
        note=(
            f"Truy vấn {euclidean_m/1000:.2f} km < cổng {gate_km:.0f} km: không gọi model, "
            f"dùng thuật toán cố định tốt nhất ({chosen}), chi phí quyết định ~3 µs."
            if gated
            else f"Truy vấn {euclidean_m/1000:.2f} km ≥ cổng {gate_km:.0f} km: gọi model "
                 f"({pick}, {confidence:.2f}), chi phí quyết định ~{decision_us:.0f} µs."
        ),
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


@app.get("/benchmark/summary", response_model=BenchmarkSummary)
def benchmark_summary() -> BenchmarkSummary:
    """Holdout numbers of the frozen pipeline (single source: docs/results)."""
    holdout_path = ROOT / "docs" / "results" / "holdout_results.json"
    rows_by_name = {}
    if holdout_path.exists():
        payload = json.loads(holdout_path.read_text(encoding="utf-8"))
        rows_by_name = {r["dataset"]: r for r in payload.get("rows", [])}

    name_map = {"da_nang": "Da Nang", "ha_noi": "Ha Noi"}
    out = []
    for city, label in CITY_LABELS.items():
        stats_path = PROCESSED / f"{city}_graph.json"
        if not stats_path.exists():
            continue
        stats = json.loads(stats_path.read_text(encoding="utf-8"))
        r = rows_by_name.get(name_map[city], {})
        g = r.get("gated", {})
        out.append({
            "city": city,
            "label": label,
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
            "source": "holdout 2,000 queries",
        })
    return BenchmarkSummary(status="ok", cities=out)
