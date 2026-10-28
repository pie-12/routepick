from __future__ import annotations

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    city: str = Field(default="da_nang", examples=["da_nang", "ha_noi"])
    source: str = Field(..., description="OSM node id")
    target: str = Field(..., description="OSM node id")


class AlgorithmResult(BaseModel):
    name: str
    runtime_ms: float | None = None
    path_length_m: float | None = None
    nodes_expanded: int | None = None


class ModelChoice(BaseModel):
    algorithm: str | None = None
    confidence: float | None = None
    fallback: bool = False


class QueryResponse(BaseModel):
    status: str
    city: str
    source: str
    target: str
    results: list[AlgorithmResult] = []
    model: ModelChoice | None = None
    message: str | None = None


class BenchmarkSummary(BaseModel):
    status: str
    cities: list[str] = []
    models: list[str] = []
    note: str | None = None
