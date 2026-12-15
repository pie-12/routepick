// RoutePick benchmark CLI.
//
// Modes:
//   bench     run all algorithms over a query CSV and write per-run timings
//   verify    check that the three algorithms agree on distance
//   landmarks compute full SSSP from k landmarks (offline feature support)
//   solve     run one query, print JSON (used by the FastAPI demo)
//   nearest   map a lat/lon to the closest graph node (used by the demo map)
//
// The graph is loaded once per process, so the timings below measure the
// search itself and not file I/O.

#include <algorithm>
#include <chrono>
#include <cmath>
#include <cstdio>
#include <functional>
#include <cstdlib>
#include <fstream>
#include <iostream>
#include <map>
#include <set>
#include <sstream>
#include <string>
#include <vector>

#include "algorithms.h"
#include "graph.h"

using namespace routepick;

namespace {

struct Args {
    std::map<std::string, std::string> kv;
    bool has(const std::string& k) const { return kv.count(k) > 0; }
    std::string get(const std::string& k, const std::string& def = "") const {
        auto it = kv.find(k);
        return it == kv.end() ? def : it->second;
    }
    int get_int(const std::string& k, int def) const {
        return has(k) ? std::atoi(kv.at(k).c_str()) : def;
    }
    double get_double(const std::string& k, double def) const {
        return has(k) ? std::atof(kv.at(k).c_str()) : def;
    }
};

Args parse_args(int argc, char** argv) {
    Args a;
    for (int i = 2; i + 1 < argc; i += 2) {
        std::string key = argv[i];
        if (key.rfind("--", 0) == 0) key = key.substr(2);
        a.kv[key] = argv[i + 1];
    }
    if (argc >= 2) a.kv["__mode"] = argv[1];
    return a;
}

struct Query {
    int id = -1;
    int source = -1;
    int target = -1;
    double euclidean_m = 0.0;
    std::string bucket;
};

std::vector<Query> load_queries(const std::string& path) {
    std::vector<Query> out;
    std::ifstream f(path);
    if (!f) throw std::runtime_error("cannot open " + path);
    std::string line;
    std::getline(f, line);  // header
    while (std::getline(f, line)) {
        if (line.empty()) continue;
        std::stringstream ss(line);
        std::string tok;
        std::vector<std::string> cols;
        while (std::getline(ss, tok, ',')) cols.push_back(tok);
        if (cols.size() < 4) continue;
        Query q;
        q.id = std::stoi(cols[0]);
        q.source = std::stoi(cols[1]);
        q.target = std::stoi(cols[2]);
        q.euclidean_m = std::stod(cols[3]);
        q.bucket = cols.size() > 4 ? cols[4] : "";
        out.push_back(q);
    }
    return out;
}

double now_ms() {
    using clock = std::chrono::steady_clock;
    static const clock::time_point start = clock::now();
    return std::chrono::duration<double, std::milli>(clock::now() - start).count();
}

struct AlgoSpec {
    std::string name;
    std::function<PathResult(const Graph&, int, int, bool)> fn;
};

std::vector<AlgoSpec> parse_algos(const std::string& csv,
                                  const Landmarks* lm,
                                  const Landmarks* lm_stale = nullptr,
                                  const Landmarks* lm_fresh = nullptr) {
    std::vector<AlgoSpec> all = {
        {"dijkstra", [](const Graph& g, int s, int t, bool p) { return dijkstra(g, s, t, p); }},
        {"astar", [](const Graph& g, int s, int t, bool p) { return astar(g, s, t, p); }},
        {"bidir", [](const Graph& g, int s, int t, bool p) { return bidirectional_dijkstra(g, s, t, p); }},
    };
    if (lm != nullptr) {
        all.push_back({"alt", [lm](const Graph& g, int s, int t, bool p) { return alt(g, s, t, *lm, p); }});
    }
    if (lm_stale != nullptr) {
        all.push_back(
            {"alt_stale", [lm_stale](const Graph& g, int s, int t, bool p) { return alt(g, s, t, *lm_stale, p); }});
    }
    if (lm_fresh != nullptr) {
        all.push_back(
            {"alt_fresh", [lm_fresh](const Graph& g, int s, int t, bool p) { return alt(g, s, t, *lm_fresh, p); }});
    }
    if (csv.empty() || csv == "all") return all;
    std::vector<AlgoSpec> out;
    std::stringstream ss(csv);
    std::string name;
    while (std::getline(ss, name, ',')) {
        if (name.empty()) continue;
        bool found = false;
        for (const auto& a : all) {
            if (a.name == name) {
                out.push_back(a);
                found = true;
                break;
            }
        }
        if (!found) throw std::runtime_error("unknown or unconfigured algorithm in --algos: " + name);
    }
    if (out.empty()) throw std::runtime_error("no valid --algos: " + csv);
    return out;
}

int cmd_bench(const Args& args) {
    const std::string dir = args.get("graph", "data/processed");
    const std::string city = args.get("city", "da_nang");
    const std::string queries_path = args.get("queries");
    const std::string out_path = args.get("out", "data/benchmarks/runs.csv");
    const int repeat = std::max(1, args.get_int("repeat", 5));
    auto t0 = now_ms();
    Graph g = load_graph(dir, city);
    if (args.has("h-scale")) g.h_scale = std::stod(args.get("h-scale"));
    Landmarks lm, lm_stale, lm_fresh;
    const Landmarks* lmp = nullptr;
    const Landmarks* lm_stale_p = nullptr;
    const Landmarks* lm_fresh_p = nullptr;
    if (args.has("landmarks")) {
        lm = load_landmarks(args.get("landmarks"), g.n);
        lmp = &lm;
    }
    if (args.has("landmarks-stale")) {
        lm_stale = load_landmarks(args.get("landmarks-stale"), g.n);
        lm_stale_p = &lm_stale;
    }
    if (args.has("landmarks-fresh")) {
        lm_fresh = load_landmarks(args.get("landmarks-fresh"), g.n);
        lm_fresh_p = &lm_fresh;
    }
    const auto algos = parse_algos(args.get("algos", "all"), lmp, lm_stale_p, lm_fresh_p);
    std::cerr << "[bench] graph " << city << ": n=" << g.n << " load=" << (now_ms() - t0) << " ms\n";

    const auto queries = load_queries(queries_path);
    std::cerr << "[bench] queries=" << queries.size() << " repeat=" << repeat << " algos=" << algos.size() << "\n";

    FILE* out = std::fopen(out_path.c_str(), "w");
    if (!out) throw std::runtime_error("cannot write " + out_path);
    std::fprintf(out, "query_id,algorithm,run,runtime_ms,nodes_expanded,path_length_m\n");

    long long total_runs = 0;
    for (const auto& q : queries) {
        // Warm-up: one run per algorithm, discarded.
        for (const auto& a : algos) a.fn(g, q.source, q.target, false);

        // Rotate the order every repetition: whichever algorithm runs first
        // pays for cache warm-up, so a fixed order would bias the labels.
        for (int r = 0; r < repeat; ++r) {
            for (size_t k = 0; k < algos.size(); ++k) {
                const auto& a = algos[(r + k) % algos.size()];
                const double start = now_ms();
                const PathResult res = a.fn(g, q.source, q.target, false);
                const double elapsed = now_ms() - start;
                std::fprintf(out, "%d,%s,%d,%.4f,%lld,%.3f\n", q.id, a.name.c_str(), r, elapsed,
                             res.nodes_expanded, res.distance);
                ++total_runs;
            }
        }
        if (q.id % 100 == 0) std::cerr << "  query " << q.id << "/" << queries.size() << "\n";
    }
    std::fclose(out);
    std::cerr << "[bench] wrote " << total_runs << " rows -> " << out_path << "\n";
    return 0;
}

int cmd_verify(const Args& args) {
    const std::string dir = args.get("graph", "data/processed");
    const std::string city = args.get("city", "da_nang");
    const auto queries = load_queries(args.get("queries"));
    const int limit = args.get_int("limit", -1);
    Graph g = load_graph(dir, city);
    if (args.has("h-scale")) g.h_scale = std::stod(args.get("h-scale"));
    Landmarks lm, lm_stale, lm_fresh;
    const Landmarks* lmp = nullptr;
    const Landmarks* lm_stale_p = nullptr;
    const Landmarks* lm_fresh_p = nullptr;
    if (args.has("landmarks")) {
        lm = load_landmarks(args.get("landmarks"), g.n);
        lmp = &lm;
    }
    if (args.has("landmarks-stale")) {
        lm_stale = load_landmarks(args.get("landmarks-stale"), g.n);
        lm_stale_p = &lm_stale;
    }
    if (args.has("landmarks-fresh")) {
        lm_fresh = load_landmarks(args.get("landmarks-fresh"), g.n);
        lm_fresh_p = &lm_fresh;
    }
    const auto algos = parse_algos(args.get("algos", "all"), lmp, lm_stale_p, lm_fresh_p);

    int checked = 0;
    int bad = 0;
    int unreachable = 0;
    for (const auto& q : queries) {
        if (limit > 0 && checked >= limit) break;
        const PathResult d = dijkstra(g, q.source, q.target, false);
        ++checked;
        if (d.distance < 0) ++unreachable;
        const double tol = 1e-6;
        bool any_bad = false;
        std::vector<std::pair<std::string, double>> got;
        for (const auto& a : algos) {
            if (a.name == "dijkstra") continue;
            const PathResult r = a.fn(g, q.source, q.target, false);
            got.push_back({a.name, r.distance});
            if (std::fabs(d.distance - r.distance) > tol) any_bad = true;
        }
        if (any_bad) {
            ++bad;
            std::printf("MISMATCH query=%d dist=%.6f", q.id, d.distance);
            for (const auto& kv : got) {
                std::printf(" %s=%.6f", kv.first.c_str(), kv.second);
            }
            std::printf("\n");
        }
    }
    std::printf("verify: checked=%d mismatches=%d unreachable=%d\n", checked, bad, unreachable);
    return bad == 0 ? 0 : 1;
}

int cmd_landmarks(const Args& args) {
    const std::string dir = args.get("graph", "data/processed");
    const std::string city = args.get("city", "da_nang");
    const int k = args.get_int("k", 8);
    const std::string out_path = args.get("out", "data/processed/landmarks.csv");
    const Graph g = load_graph(dir, city);

    // Farthest-point sampling: spread landmarks over the graph.
    std::vector<int> landmarks;
    landmarks.push_back(0);
    std::vector<double> min_dist(g.n, 1e300);
    for (int step = 0; step < k; ++step) {
        const int src = landmarks.back();
        const std::vector<double> dist = sssp(g, src);
        for (int v = 0; v < g.n; ++v) {
            if (dist[v] < min_dist[v]) min_dist[v] = dist[v];
        }
        int best = -1;
        double best_d = -1.0;
        for (int v = 0; v < g.n; ++v) {
            if (min_dist[v] > best_d) {
                best_d = min_dist[v];
                best = v;
            }
        }
        if (step + 1 < k) landmarks.push_back(best);
    }

    // Both directions are needed: on a directed graph only
    // max(d_out(L,t)-d_out(L,s), d_in(s,L)-d_in(t,L), 0) is a valid lower bound.
    std::vector<std::vector<double>> out_cols;
    std::vector<std::vector<double>> in_cols;
    for (int lm : landmarks) {
        out_cols.push_back(sssp(g, lm));
        in_cols.push_back(sssp_reverse(g, lm));
    }

    FILE* out = std::fopen(out_path.c_str(), "w");
    if (!out) throw std::runtime_error("cannot write " + out_path);
    std::fprintf(out, "node");
    for (int i = 0; i < static_cast<int>(landmarks.size()); ++i) std::fprintf(out, ",l%d_out", i);
    for (int i = 0; i < static_cast<int>(landmarks.size()); ++i) std::fprintf(out, ",l%d_in", i);
    std::fprintf(out, "\n");
    for (int v = 0; v < g.n; ++v) {
        std::fprintf(out, "%d", v);
        for (int i = 0; i < static_cast<int>(landmarks.size()); ++i) {
            const double d = out_cols[i][v];
            if (d >= 1e299) std::fprintf(out, ",");
            else std::fprintf(out, ",%.9f", d);
        }
        for (int i = 0; i < static_cast<int>(landmarks.size()); ++i) {
            const double d = in_cols[i][v];
            if (d >= 1e299) std::fprintf(out, ",");
            else std::fprintf(out, ",%.9f", d);
        }
        std::fprintf(out, "\n");
    }
    std::fclose(out);

    std::fprintf(stderr, "[landmarks] k=%d ids:", static_cast<int>(landmarks.size()));
    for (int lm : landmarks) std::fprintf(stderr, " %d", lm);
    std::fprintf(stderr, "\n[landmarks] wrote %s\n", out_path.c_str());
    return 0;
}

int cmd_nearest(const Args& args) {
    const std::string dir = args.get("graph", "data/processed");
    const std::string city = args.get("city", "da_nang");
    const double lat = args.get_double("lat", 0.0);
    const double lon = args.get_double("lon", 0.0);
    const Graph g = load_graph(dir, city);
    const int v = nearest_node(g, lat, lon);
    std::printf("{\"node\": %d, \"osm_id\": %lld, \"lat\": %.7f, \"lon\": %.7f, \"distance_m\": %.2f}\n", v,
                static_cast<long long>(g.osm_id[v]), g.lat[v], g.lon[v], g.haversine(v, v) == 0.0 ? 0.0 : 0.0);
    return 0;
}

std::string json_escape(const std::string& s) { return s; }

int cmd_solve(const Args& args) {
    const std::string dir = args.get("graph", "data/processed");
    const std::string city = args.get("city", "da_nang");
    const int s = args.get_int("source", -1);
    const int t = args.get_int("target", -1);
    const int repeat = std::max(1, args.get_int("repeat", 3));
    const Graph g = load_graph(dir, city);

    const std::vector<AlgoSpec> algos = parse_algos("all", nullptr);
    std::printf("{\"city\": \"%s\", \"source\": %d, \"target\": %d, \"results\": [", json_escape(city).c_str(),
                s, t);
    for (size_t i = 0; i < algos.size(); ++i) {
        const auto& a = algos[i];
        a.fn(g, s, t, false);  // warm-up
        double best_ms = 1e18;
        PathResult best;
        for (int r = 0; r < repeat; ++r) {
            const double start = now_ms();
            const PathResult res = a.fn(g, s, t, true);
            const double elapsed = now_ms() - start;
            if (elapsed < best_ms) {
                best_ms = elapsed;
                best = res;
            }
        }
        std::printf("%s{\"algorithm\": \"%s\", \"runtime_ms\": %.4f, \"path_length_m\": %.2f, "
                    "\"nodes_expanded\": %lld, \"path\": [",
                    i ? ", " : "", a.name.c_str(), best_ms, best.distance,
                    static_cast<long long>(best.nodes_expanded));
        for (size_t j = 0; j < best.path.size(); ++j) {
            const int v = best.path[j];
            std::printf("%s{\"node\": %d, \"lat\": %.7f, \"lon\": %.7f}", j ? ", " : "", v, g.lat[v], g.lon[v]);
        }
        std::printf("]}");
    }
    std::printf("]}\n");
    return 0;
}

void print_usage() {
    std::printf(
        "routepick_bench <mode> [options]\n"
        "  bench     --graph DIR --city NAME --queries CSV --out CSV [--repeat 5] [--algos all]\n"
        "            [--h-scale X] [--landmarks CSV] [--landmarks-stale CSV] [--landmarks-fresh CSV]\n"
        "  verify    --graph DIR --city NAME --queries CSV [--limit N] [--algos all]\n"
        "            [--h-scale X] [--landmarks CSV] [--landmarks-stale CSV] [--landmarks-fresh CSV]\n"
        "  landmarks --graph DIR --city NAME [--k 8] --out CSV\n"
        "  solve     --graph DIR --city NAME --source N --target N [--repeat 3]\n"
        "  nearest   --graph DIR --city NAME --lat X --lon Y\n");
}

}  // namespace

int main(int argc, char** argv) {
    if (argc < 2) {
        print_usage();
        return 2;
    }
    const std::string mode = argv[1];
    try {
        const Args args = parse_args(argc, argv);
        if (mode == "bench") return cmd_bench(args);
        if (mode == "verify") return cmd_verify(args);
        if (mode == "landmarks") return cmd_landmarks(args);
        if (mode == "solve") return cmd_solve(args);
        if (mode == "nearest") return cmd_nearest(args);
        print_usage();
        return 2;
    } catch (const std::exception& e) {
        std::fprintf(stderr, "error: %s\n", e.what());
        return 1;
    }
}
