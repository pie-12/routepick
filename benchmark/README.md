# Benchmark (C++)

CLI đo runtime cho Dijkstra, A*, Bidirectional Dijkstra.

## Build

```powershell
cmake -S . -B build
cmake --build build --config Release
.\build\Release\routepick_bench.exe
```

## Input CSV

`graph.csv`:

```text
u,v,weight
0,1,12.5
1,2,7.0
```

`queries.csv`:

```text
query_id,source,target
0,10,20
```

## Output CSV

```text
query_id,algorithm,runtime_ms,nodes_expanded,path_length_m,run
0,dijkstra,12.4,1532,845.2,1
```

## TODO

- Implement `load_graph_csv`.
- Implement 3 algorithms.
- Benchmark loop: warm-up, 3–5 runs, median.
- Instrument `nodes_expanded`.
