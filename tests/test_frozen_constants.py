"""Tests for frozen v1 constants and deploy metadata."""
from __future__ import annotations

import json
from pathlib import Path

from scripts import holdout_eval

ROOT = Path(__file__).resolve().parent.parent


def test_frozen_constants() -> None:
    assert holdout_eval.GATE_KM == 10.0
    assert holdout_eval.OVERHEAD_MS == 0.051

    deploy_path = ROOT / "ml" / "models" / "da_nang" / "deploy.json"
    if deploy_path.exists():
        deploy = json.loads(deploy_path.read_text(encoding="utf-8"))
        assert deploy["gate_km"] == 10
