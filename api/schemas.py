from __future__ import annotations

from pydantic import BaseModel, Field


class QueryRequest(BaseModel):
    city: str = Field(default="da_nang", examples=["da_nang", "ha_noi", "ho_chi_minh"])
    source: int = Field(..., description="dense node id (0..n-1) in the processed graph")
    target: int = Field(..., description="dense node id (0..n-1) in the processed graph")
    tau: float | None = Field(
        default=None,
        description="Không còn tác dụng: cổng 10 km thay thế selective prediction. Giữ lại để tương thích.",
    )
    repeat: int = Field(default=5, ge=1, le=15, description="timed repetitions per algorithm")


class AlgorithmResult(BaseModel):
    name: str
    runtime_ms: float | None = None
    path_length_m: float | None = None
    nodes_expanded: int | None = None
    is_model_choice: bool = False
    is_live_best: bool = False


class ModelChoice(BaseModel):
    algorithm: str | None = None
    confidence: float | None = None
    probabilities: dict[str, float] = {}
    threshold: float | None = None
    fallback: bool = False
    applied_algorithm: str | None = None
    gated: bool = False
    decision_us: float | None = None
    gate_type: str | None = None
    gate_cost_us: float | None = None
    model_cost_us: float | None = None
    t_base_hat_ms: float | None = None
    theta_ms: float | None = None
    baseline: str | None = None
    variant: str | None = None


class PointInPath(BaseModel):
    lat: float
    lon: float
    node: int


class QueryResponse(BaseModel):
    status: str
    city: str
    source: int
    target: int
    euclidean_m: float | None = None
    results: list[AlgorithmResult] = []
    model: ModelChoice | None = None
    path: list[PointInPath] = []
    speedup_vs_live_best: float | None = None
    note: str | None = None


class CityInfo(BaseModel):
    city: str
    label: str
    nodes: int
    edges: int
    bbox: list[float] = []
    has_model: bool = False
    gate_type: str | None = None
    best_fixed: str | None = None
    variant: str | None = None
    simplified_map: bool = False


class SampleQuery(BaseModel):
    query_id: int
    source: int
    target: int
    source_lat: float
    source_lon: float
    target_lat: float
    target_lon: float
    euclidean_m: float
    bucket: str


class BenchmarkSummary(BaseModel):
    status: str
    cities: list[dict] = []
    primary: str = "v1"
    v1: list[dict] = []
    v2: dict | None = None
