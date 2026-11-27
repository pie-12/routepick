#pragma once

#include <string>
#include <vector>

namespace routepick {

// Directed weighted edge in CSR layout.
struct Edge {
    int to = -1;
    double w = 0.0;
};

// Static road graph loaded from data/processed/<city>_{nodes,edges}.csv.
// Nodes are re-indexed 0..n-1 by the Python pipeline, so ids are dense.
struct Graph {
    int n = 0;
    std::vector<double> lat;
    std::vector<double> lon;
    std::vector<long long> osm_id;

    // Forward CSR: neighbours of v are edges[offset[v] .. offset[v+1]).
    std::vector<int> offset;
    std::vector<Edge> edges;

    // Reverse CSR (used by bidirectional Dijkstra).
    // Scale applied to the great-circle heuristic: metres -> weight units.
    // 1.0 for length weights, 1/max_speed for travel-time weights.
    double h_scale = 1.0;

    std::vector<int> roffset;
    std::vector<Edge> redges;

    // Great-circle distance in metres between two nodes.
    double haversine(int a, int b) const;

    // Undirected node count / edge count are derived in the pipeline, not here.
};

// Loads <dir>/<city>_nodes.csv and <dir>/<city>_edges.csv.
// nodes.csv: id,osm_id,lat,lon   edges.csv: u,v,length_m
Graph load_graph(const std::string& dir, const std::string& city);

// Precomputed distances to/from K landmarks, used by the ALT heuristic.
// out[k][v] = d(L_k, v)   in[k][v] = d(v, L_k)
struct Landmarks {
    int k = 0;
    std::vector<std::vector<double>> out;
    std::vector<std::vector<double>> in;
};

Landmarks load_landmarks(const std::string& path, int n);

// Great-circle distance in metres between two coordinate pairs.
double haversine_m(double lat1, double lon1, double lat2, double lon2);

// Nearest node to (lat, lon) by great-circle distance. O(n), fine for demo use.
int nearest_node(const Graph& g, double lat, double lon);

}  // namespace routepick
