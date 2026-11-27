#include "algorithms.h"

#include <algorithm>
#include <cmath>
#include <functional>
#include <limits>
#include <queue>
#include <utility>
#include <vector>

namespace routepick {
namespace {

constexpr double kInf = std::numeric_limits<double>::infinity();

using QueueItem = std::pair<double, int>;  // (distance, node)
using MinHeap = std::priority_queue<QueueItem, std::vector<QueueItem>, std::greater<QueueItem>>;

void build_path(const std::vector<int>& parent, int source, int target, std::vector<int>& out) {
    out.clear();
    int v = target;
    while (v != -1) {
        out.push_back(v);
        if (v == source) break;
        v = parent[v];
    }
    std::reverse(out.begin(), out.end());
}

}  // namespace

PathResult dijkstra(const Graph& g, int source, int target, bool want_path) {
    PathResult res;
    if (source < 0 || target < 0 || source >= g.n || target >= g.n) return res;
    if (source == target) {
        res.distance = 0.0;
        if (want_path) res.path = {source};
        return res;
    }

    std::vector<double> dist(g.n, kInf);
    std::vector<int> parent(want_path ? g.n : 0, -1);
    std::vector<char> settled(g.n, 0);

    MinHeap heap;
    dist[source] = 0.0;
    heap.push({0.0, source});

    while (!heap.empty()) {
        const auto [d, u] = heap.top();
        heap.pop();
        if (settled[u] || d > dist[u]) continue;
        settled[u] = 1;
        ++res.nodes_expanded;
        if (u == target) {
            res.distance = d;
            break;
        }
        for (int i = g.offset[u]; i < g.offset[u + 1]; ++i) {
            const Edge& e = g.edges[i];
            const double nd = d + e.w;
            if (nd < dist[e.to]) {
                dist[e.to] = nd;
                if (want_path) parent[e.to] = u;
                heap.push({nd, e.to});
            }
        }
    }

    if (want_path && res.distance >= 0.0) build_path(parent, source, target, res.path);
    return res;
}

PathResult astar(const Graph& g, int source, int target, bool want_path) {
    PathResult res;
    if (source < 0 || target < 0 || source >= g.n || target >= g.n) return res;
    if (source == target) {
        res.distance = 0.0;
        if (want_path) res.path = {source};
        return res;
    }

    std::vector<double> gscore(g.n, kInf);
    std::vector<int> parent(want_path ? g.n : 0, -1);
    std::vector<char> settled(g.n, 0);

    MinHeap heap;
    gscore[source] = 0.0;
    heap.push({g.haversine(source, target) * g.h_scale, source});

    while (!heap.empty()) {
        const auto [f, u] = heap.top();
        heap.pop();
        (void)f;
        if (settled[u]) continue;
        settled[u] = 1;
        ++res.nodes_expanded;
        if (u == target) {
            res.distance = gscore[u];
            break;
        }
        for (int i = g.offset[u]; i < g.offset[u + 1]; ++i) {
            const Edge& e = g.edges[i];
            const double ng = gscore[u] + e.w;
            if (ng < gscore[e.to]) {
                gscore[e.to] = ng;
                if (want_path) parent[e.to] = u;
                heap.push({ng + g.haversine(e.to, target) * g.h_scale, e.to});
            }
        }
    }

    if (want_path && res.distance >= 0.0) build_path(parent, source, target, res.path);
    return res;
}

PathResult bidirectional_dijkstra(const Graph& g, int source, int target, bool want_path) {
    PathResult res;
    if (source < 0 || target < 0 || source >= g.n || target >= g.n) return res;
    if (source == target) {
        res.distance = 0.0;
        if (want_path) res.path = {source};
        return res;
    }

    std::vector<double> df(g.n, kInf), db(g.n, kInf);
    std::vector<char> settled_f(g.n, 0), settled_b(g.n, 0);
    std::vector<int> pf(want_path ? g.n : 0, -1);  // forward parent
    std::vector<int> pb(want_path ? g.n : 0, -1);  // backward parent (next node towards target)

    MinHeap qf, qb;
    df[source] = 0.0;
    db[target] = 0.0;
    qf.push({0.0, source});
    qb.push({0.0, target});

    double best = kInf;
    int meet_f = -1;  // node where the forward half of the best path ends
    int meet_b = -1;  // node where the backward half of the best path starts

    auto relax_candidate = [&](int f, int b, double cand) {
        if (cand < best) {
            best = cand;
            meet_f = f;
            meet_b = b;
        }
    };

    // A tentative distance on either side already corresponds to a real path,
    // so a crossing edge (u -> v) yields the valid candidate df[u] + w + db[v].
    // Checking only nodes settled by both sides is not enough: the search can
    // stop while the optimal path crosses an edge between the two frontiers.
    while (!qf.empty() && !qb.empty()) {
        const double tf = qf.top().first;
        const double tb = qb.top().first;
        if (tf + tb >= best) break;

        if (tf <= tb) {
            const auto [d, u] = qf.top();
            qf.pop();
            if (settled_f[u] || d > df[u]) continue;
            settled_f[u] = 1;
            ++res.nodes_expanded;
            if (db[u] < kInf) relax_candidate(u, u, df[u] + db[u]);
            for (int i = g.offset[u]; i < g.offset[u + 1]; ++i) {
                const Edge& e = g.edges[i];
                const double nd = d + e.w;
                if (nd < df[e.to]) {
                    df[e.to] = nd;
                    if (want_path) pf[e.to] = u;
                    qf.push({nd, e.to});
                }
                // Crossing edge: forward prefix to u, edge u->v, backward suffix from v.
                if (db[e.to] < kInf) relax_candidate(u, e.to, df[u] + e.w + db[e.to]);
            }
        } else {
            const auto [d, u] = qb.top();
            qb.pop();
            if (settled_b[u] || d > db[u]) continue;
            settled_b[u] = 1;
            ++res.nodes_expanded;
            if (df[u] < kInf) relax_candidate(u, u, df[u] + db[u]);
            for (int i = g.roffset[u]; i < g.roffset[u + 1]; ++i) {
                const Edge& e = g.redges[i];
                const double nd = d + e.w;
                if (nd < db[e.to]) {
                    db[e.to] = nd;
                    if (want_path) pb[e.to] = u;
                    qb.push({nd, e.to});
                }
                // Crossing edge: forward prefix to v, edge v->u, backward suffix from u.
                if (df[e.to] < kInf) relax_candidate(e.to, u, df[e.to] + e.w + db[u]);
            }
        }
    }

    res.distance = (best < kInf) ? best : -1.0;
    if (want_path && meet_f != -1) {
        std::vector<int> left;
        for (int v = meet_f; v != -1; v = pf[v]) {
            left.push_back(v);
            if (v == source) break;
        }
        std::reverse(left.begin(), left.end());
        res.path = left;
        if (meet_b != meet_f) res.path.push_back(meet_b);
        for (int v = pb[meet_b]; v != -1; v = pb[v]) res.path.push_back(v);
    }
    return res;
}

std::vector<double> sssp(const Graph& g, int source) {
    std::vector<double> dist(g.n, kInf);
    if (source < 0 || source >= g.n) return dist;
    MinHeap heap;
    std::vector<char> settled(g.n, 0);
    dist[source] = 0.0;
    heap.push({0.0, source});
    while (!heap.empty()) {
        const auto [d, u] = heap.top();
        heap.pop();
        if (settled[u] || d > dist[u]) continue;
        settled[u] = 1;
        for (int i = g.offset[u]; i < g.offset[u + 1]; ++i) {
            const Edge& e = g.edges[i];
            const double nd = d + e.w;
            if (nd < dist[e.to]) {
                dist[e.to] = nd;
                heap.push({nd, e.to});
            }
        }
    }
    return dist;
}

std::vector<double> sssp_reverse(const Graph& g, int target) {
    std::vector<double> dist(g.n, kInf);
    if (target < 0 || target >= g.n) return dist;
    MinHeap heap;
    std::vector<char> settled(g.n, 0);
    dist[target] = 0.0;
    heap.push({0.0, target});
    while (!heap.empty()) {
        const auto [d, u] = heap.top();
        heap.pop();
        if (settled[u] || d > dist[u]) continue;
        settled[u] = 1;
        for (int i = g.roffset[u]; i < g.roffset[u + 1]; ++i) {
            const Edge& e = g.redges[i];
            const double nd = d + e.w;
            if (nd < dist[e.to]) {
                dist[e.to] = nd;
                heap.push({nd, e.to});
            }
        }
    }
    return dist;
}


PathResult alt(const Graph& g, int source, int target, const Landmarks& lm, bool want_path) {
    PathResult res;
    if (source < 0 || target < 0 || source >= g.n || target >= g.n) return res;
    if (source == target) {
        res.distance = 0.0;
        if (want_path) res.path = {source};
        return res;
    }
    if (lm.k == 0) return dijkstra(g, source, target, want_path);

    // Per-query constants: d(L_k, t) and d(t, L_k).
    std::vector<double> out_t(lm.k), in_t(lm.k);
    for (int k = 0; k < lm.k; ++k) {
        out_t[k] = lm.out[k][target];
        in_t[k] = lm.in[k][target];
    }
    auto heuristic = [&](int v) {
        double best = 0.0;
        for (int k = 0; k < lm.k; ++k) {
            const double a = out_t[k] - lm.out[k][v];
            const double b = lm.in[k][v] - in_t[k];
            if (a > best) best = a;
            if (b > best) best = b;
        }
        return best < 0.0 ? 0.0 : best;
    };

    std::vector<double> gscore(g.n, kInf);
    std::vector<int> parent(want_path ? g.n : 0, -1);
    MinHeap heap;
    gscore[source] = 0.0;
    heap.push({heuristic(source), source});

    while (!heap.empty()) {
        const auto [f, u] = heap.top();
        heap.pop();
        const double hu = heuristic(u);
        if (f > gscore[u] + hu + 1e-9) continue;  // stale entry
        ++res.nodes_expanded;
        if (u == target) {
            res.distance = gscore[u];
            break;
        }
        for (int i = g.offset[u]; i < g.offset[u + 1]; ++i) {
            const Edge& e = g.edges[i];
            const double ng = gscore[u] + e.w;
            if (ng < gscore[e.to]) {
                gscore[e.to] = ng;
                if (want_path) parent[e.to] = u;
                heap.push({ng + heuristic(e.to), e.to});
            }
        }
    }

    if (want_path && res.distance >= 0.0) build_path(parent, source, target, res.path);
    return res;
}

}  // namespace routepick
