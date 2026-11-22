"""Load the benchmark artefacts into a single SQLite database.

The report claims a real database layer, so the demo and the analysis read from
one place instead of ad-hoc CSVs. The API also writes its live predictions into
the `prediction` table, which is what makes the demo auditable.

Usage:
    python pipeline/build_db.py --graph-dir data/processed --bench-dir data/benchmarks \
        --db data/routepick.db
"""
from __future__ import annotations

import argparse
import json
import sqlite3
from pathlib import Path

import pandas as pd

ALGOS = ("dijkstra", "astar", "bidir")
CITIES = ("da_nang", "ha_noi")


def parse_args() -> argparse.Namespace:
    p = argparse.ArgumentParser()
    p.add_argument("--graph-dir", default="data/processed")
    p.add_argument("--bench-dir", default="data/benchmarks")
    p.add_argument("--db", default="data/routepick.db")
    return p.parse_args()


SCHEMA = """
DROP TABLE IF EXISTS graph;
DROP TABLE IF EXISTS query;
DROP TABLE IF EXISTS run;
DROP TABLE IF EXISTS feature;

CREATE TABLE graph (
    city TEXT PRIMARY KEY,
    nodes INTEGER, edges INTEGER,
    density REAL, avg_out_degree REAL,
    bbox TEXT, built_at TEXT
);

CREATE TABLE query (
    city TEXT, query_id INTEGER,
    source INTEGER, target INTEGER,
    euclidean_m REAL, bucket TEXT,
    PRIMARY KEY (city, query_id)
);

CREATE TABLE run (
    city TEXT, query_id INTEGER, algorithm TEXT,
    runtime_median_ms REAL, nodes_expanded REAL, path_length_m REAL,
    PRIMARY KEY (city, query_id, algorithm)
);

CREATE TABLE feature (
    city TEXT, query_id INTEGER,
    label TEXT, payload TEXT,
    PRIMARY KEY (city, query_id)
);

CREATE TABLE IF NOT EXISTS prediction (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT DEFAULT CURRENT_TIMESTAMP,
    city TEXT, source INTEGER, target INTEGER,
    predicted TEXT, confidence REAL, threshold REAL,
    fallback INTEGER, applied TEXT,
    live_best TEXT, live_best_ms REAL, applied_ms REAL
);
"""


def main() -> None:
    args = parse_args()
    graph_dir = Path(args.graph_dir)
    bench_dir = Path(args.bench_dir)
    db_path = Path(args.db)
    db_path.parent.mkdir(parents=True, exist_ok=True)

    con = sqlite3.connect(db_path)
    con.executescript(SCHEMA)

    for city in CITIES:
        stats_path = graph_dir / f"{city}_graph.json"
        queries_path = graph_dir / f"{city}_queries.csv"
        features_path = graph_dir / f"{city}_features.csv"
        runs_path = bench_dir / f"{city}_runs.csv"
        if not all(p.exists() for p in (stats_path, queries_path, runs_path)):
            print(f"skip {city}: missing artefacts")
            continue

        stats = json.loads(stats_path.read_text(encoding="utf-8"))
        queries = pd.read_csv(queries_path)
        runs = pd.read_csv(runs_path)
        n = stats["nodes"]
        m = stats["edges_directed"]
        con.execute(
            "INSERT INTO graph VALUES (?,?,?,?,?,?,?)",
            (city, n, m, 2.0 * m / (n * (n - 1)), stats.get("avg_out_degree"), json.dumps(stats.get("bbox_lonlat")), stats.get("built_at")),
        )
        con.executemany(
            "INSERT INTO query VALUES (?,?,?,?,?,?)",
            [(city, int(r.query_id), int(r.source), int(r.target), float(r.euclidean_m), str(r.bucket)) for r in queries.itertuples()],
        )

        agg = runs.groupby(["query_id", "algorithm"]).agg(
            runtime_median_ms=("runtime_ms", "median"),
            nodes_expanded=("nodes_expanded", "median"),
            path_length_m=("path_length_m", "median"),
        ).reset_index()
        con.executemany(
            "INSERT INTO run VALUES (?,?,?,?,?,?)",
            [(city, int(r.query_id), r.algorithm, float(r.runtime_median_ms), float(r.nodes_expanded), float(r.path_length_m)) for r in agg.itertuples()],
        )

        if features_path.exists():
            feats = pd.read_csv(features_path)
            rows = []
            for r in feats.to_dict("records"):
                label = r.pop("label", None)
                rows.append((city, int(r.pop("query_id")), label, json.dumps(r)))
            con.executemany("INSERT INTO feature VALUES (?,?,?,?)", rows)

        print(f"{city}: {len(queries):,} queries, {len(agg):,} run rows")

    con.commit()
    counts = {t: con.execute(f"SELECT COUNT(*) FROM {t}").fetchone()[0]
              for t in ("graph", "query", "run", "feature", "prediction")}
    con.close()
    print("row counts:", counts)
    print(f"OK -> {db_path}")


if __name__ == "__main__":
    main()
