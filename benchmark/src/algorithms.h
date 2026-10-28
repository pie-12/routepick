#pragma once

#include <vector>

#include "graph.h"

namespace routepick {

struct PathResult {
    double distance = -1.0;
    long long nodes_expanded = 0;
    std::vector<int> path;
};

// TODO: implement in algorithms.cpp
PathResult dijkstra(const Graph& g, int source, int target);
PathResult astar(const Graph& g, int source, int target, const std::vector<double>& heuristic);
PathResult bidirectional_dijkstra(const Graph& g, int source, int target);

}  // namespace routepick
