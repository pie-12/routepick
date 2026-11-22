"""Canonical per-query feature computation.

Both the offline feature pipeline and the FastAPI demo import this module, so a
query scored in the browser is computed exactly like a query in the training
table. Features must be cheap: no shortest-path search is allowed here, only
lookups that a real router could do before deciding which algorithm to run.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd

EARTH_R = 6371000.0


def haversine_m(lat1, lon1, lat2, lon2):
    p1, p2 = np.radians(lat1), np.radians(lat2)
    dp = np.radians(np.asarray(lat2) - np.asarray(lat1))
    dl = np.radians(np.asarray(lon2) - np.asarray(lon1))
    a = np.sin(dp / 2) ** 2 + np.cos(p1) * np.cos(p2) * np.sin(dl / 2) ** 2
    return 2 * EARTH_R * np.arcsin(np.sqrt(a))


class CityContext:
    """Preloaded graph lookups for one city."""

    def __init__(self, graph_dir: str | Path, city: str):
        self.graph_dir = Path(graph_dir)
        self.city = city
        nodes = pd.read_csv(self.graph_dir / f"{city}_nodes.csv")
        edges = pd.read_csv(self.graph_dir / f"{city}_edges.csv")

        self.nodes = nodes.set_index("id")
        self.lat = self.nodes["lat"]
        self.lon = self.nodes["lon"]

        n = len(nodes)
        self.n_nodes = n
        self.n_edges = len(edges)

        deg = edges.groupby("u").size()
        self.degree = deg.reindex(range(n)).fillna(0).astype(float)
        self.edge_len_mean = (edges.groupby("u")["length_m"].sum() / deg).reindex(range(n)).fillna(0.0)
        self.nb_deg = (
            edges[["u", "v"]]
            .assign(deg_v=lambda d: d["v"].map(deg).fillna(0))
            .groupby("u")["deg_v"]
            .mean()
            .reindex(range(n))
            .fillna(0.0)
        )
        self.mean_edge_len = float(edges["length_m"].mean())

        self.landmarks = None
        self.lb_cols: list[str] = []
        lm_path = self.graph_dir / f"{city}_landmarks.csv"
        if lm_path.exists():
            lm = pd.read_csv(lm_path).set_index("node")
            self.landmarks = lm
            self.lb_cols = [c for c in lm.columns if c.endswith("_out")]

        stats_path = self.graph_dir / f"{city}_graph.json"
        self.stats = json.loads(stats_path.read_text(encoding="utf-8")) if stats_path.exists() else {}

    # -- helpers ---------------------------------------------------------
    def coord(self, node_ids):
        node_ids = np.asarray(node_ids, dtype=int)
        return self.lat.to_numpy()[node_ids], self.lon.to_numpy()[node_ids]

    def nearest_node(self, lat: float, lon: float) -> int:
        d = haversine_m(self.lat.to_numpy(), self.lon.to_numpy(), lat, lon)
        return int(np.argmin(d))

    def features(self, sources, targets) -> pd.DataFrame:
        s = np.asarray(sources, dtype=int)
        t = np.asarray(targets, dtype=int)
        s_lat, s_lon = self.coord(s)
        t_lat, t_lon = self.coord(t)

        eucl = haversine_m(s_lat, s_lon, t_lat, t_lon)
        df = pd.DataFrame({"source": s, "target": t, "euclidean_m": eucl})
        df["dx_m"] = haversine_m(s_lat, s_lon, s_lat, t_lon) * np.sign(t_lon - s_lon)
        df["dy_m"] = haversine_m(s_lat, s_lon, t_lat, s_lon) * np.sign(t_lat - s_lat)
        df["abs_dx"] = df["dx_m"].abs()
        df["abs_dy"] = df["dy_m"].abs()
        df["log_euclidean"] = np.log1p(df["euclidean_m"])

        df["degree_src"] = self.degree.to_numpy()[s]
        df["degree_dst"] = self.degree.to_numpy()[t]
        df["deg_min"] = df[["degree_src", "degree_dst"]].min(axis=1)
        df["deg_max"] = df[["degree_src", "degree_dst"]].max(axis=1)
        df["deg_ratio"] = df["deg_min"] / df["deg_max"].replace(0, np.nan)
        df["nb_deg_src"] = self.nb_deg.to_numpy()[s]
        df["nb_deg_dst"] = self.nb_deg.to_numpy()[t]
        df["edge_len_src"] = self.edge_len_mean.to_numpy()[s]
        df["edge_len_dst"] = self.edge_len_mean.to_numpy()[t]
        df["hops_estimate"] = df["euclidean_m"] / self.mean_edge_len

        if self.landmarks is not None and self.lb_cols:
            # Valid directed lower bound: max(d(L,t)-d(L,s), d(s,L)-d(t,L), 0).
            # Using |d(L,s)-d(L,t)| alone is not a bound when one-way streets
            # exist, and it can even exceed the straight-line distance.
            k = len(self.lb_cols)
            lb = np.zeros((len(s), k))
            for i in range(k):
                o_s = self.landmarks[f"l{i}_out"].to_numpy()[s]
                o_t = self.landmarks[f"l{i}_out"].to_numpy()[t]
                i_s = self.landmarks[f"l{i}_in"].to_numpy()[s]
                i_t = self.landmarks[f"l{i}_in"].to_numpy()[t]
                lb[:, i] = np.maximum(np.maximum(o_t - o_s, i_s - i_t), 0.0)

            # Sort per query so the features are invariant to landmark order:
            # landmark k in city A has nothing to do with landmark k in city B.
            lb_sorted = np.sort(lb, axis=1)[:, ::-1]
            for i in range(k):
                df[f"lm_{i + 1}"] = lb_sorted[:, i]
            df["lb_max"] = lb_sorted[:, 0]
            df["lb_mean"] = lb.mean(axis=1)
            df["lb_std"] = lb.std(axis=1)
            df["lb_over_euclid"] = df["lb_max"] / df["euclidean_m"].replace(0, np.nan)
            df["euclid_over_lb"] = df["euclidean_m"] / df["lb_max"].replace(0, np.nan)
            df["lb_hops"] = df["lb_max"] / self.mean_edge_len
        return df
