#pragma once

#include <string>
#include <vector>

namespace routepick {

struct Edge {
    int to = -1;
    double weight = 0.0;
};

struct Graph {
    int n = 0;
    std::vector<std::vector<Edge>> adj;

    void resize(int nodes) {
        n = nodes;
        adj.assign(n, {});
    }

    void add_edge(int u, int v, double w) {
        adj[u].push_back({v, w});
    }
};

// TODO: implement CSV loader.
// Format: u,v,weight (one edge per line)
Graph load_graph_csv(const std::string& path);

}  // namespace routepick
