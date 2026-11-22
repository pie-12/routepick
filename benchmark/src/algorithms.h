#pragma once

#include <vector>

#include "graph.h"

namespace routepick {

struct PathResult {
    double distance = -1.0;      // metres, -1 when unreachable
    long long nodes_expanded = 0;  // settled (finalised) nodes
    std::vector<int> path;        // source..target when want_path, else empty
};

// All three algorithms solve the same one-to-one problem on a non-negative
// weighted graph; `want_path` only controls reconstruction, which is left out
// of the timing benchmarks so the comparison measures the search itself.
PathResult dijkstra(const Graph& g, int source, int target, bool want_path = false);

// A* with the great-circle distance to the target as admissible heuristic
// (edge weights are metres, so the straight line never overestimates).
PathResult astar(const Graph& g, int source, int target, bool want_path = false);

PathResult bidirectional_dijkstra(const Graph& g, int source, int target, bool want_path = false);

// Full single-source shortest paths, used offline to build landmark features.
std::vector<double> sssp(const Graph& g, int source);

}  // namespace routepick
