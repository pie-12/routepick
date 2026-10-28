# Data layout

```text
data/
├─ raw/           # GraphML / .osm.pbf tải từ OSM (không commit)
├─ processed/     # graph đã clean, queries CSV
└─ benchmarks/    # runtime CSV/Parquet
```

## Quy ước tên

- `da_nang.graphml`, `ha_noi.graphml`
- `da_nang_queries.csv`, `ha_noi_queries.csv`
- `da_nang_runs.csv`, `ha_noi_runs.csv`
- `features_train.csv`, `features_test.csv`

## Benchmark schema

`query_id, city, algorithm, runtime_ms, nodes_expanded, path_length_m, run, timestamp`

- `runtime_ms`: median của 3–5 lần đo (hoặc raw nếu lưu từng run).
- `nodes_expanded`: số node pop khỏi heap (nếu instrument).
- `path_length_m`: tổng trọng số đường đi.

## Lưu ý

- Không commit file lớn.
- Ghi attribution OSM (ODbL) trong báo cáo.
