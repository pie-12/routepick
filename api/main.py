"""RoutePick API – scaffold.

Run:
    uvicorn api.main:app --reload
"""
from __future__ import annotations

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from .schemas import BenchmarkSummary, ModelChoice, QueryRequest, QueryResponse

app = FastAPI(
    title="RoutePick API",
    version="0.1.0",
    description="Query-level algorithm selection for shortest paths (scaffold).",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "routepick-api", "version": "0.1.0"}


@app.post("/query", response_model=QueryResponse)
def query(req: QueryRequest) -> QueryResponse:
    # TODO: load graph, run 3 algorithms, extract features, call model.
    return QueryResponse(
        status="scaffold",
        city=req.city,
        source=req.source,
        target=req.target,
        results=[],
        model=ModelChoice(algorithm=None, confidence=None, fallback=True),
        message="API scaffold. Implement graph loading + algorithms + model inference.",
    )


@app.get("/benchmark/summary", response_model=BenchmarkSummary)
def benchmark_summary() -> BenchmarkSummary:
    return BenchmarkSummary(
        status="scaffold",
        cities=["da_nang", "ha_noi"],
        models=["logreg", "rf", "histgb", "mlp"],
        note="Read data/benchmarks/ and ml/models/metrics.json when available.",
    )
