#include "graph.h"

#include <cmath>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace routepick {
namespace {

constexpr double kEarthRadiusM = 6371000.0;
constexpr double kPi = 3.14159265358979323846;

double to_rad(double deg) { return deg * kPi / 180.0; }

// Splits a CSV line in place-free fashion; returns fields as strings.
std::vector<std::string> split_csv(const std::string& line) {
    std::vector<std::string> out;
    std::string cur;
    for (char c : line) {
        if (c == ',') {
            out.push_back(cur);
            cur.clear();
        } else if (c != '\r') {
            cur.push_back(c);
        }
    }
    out.push_back(cur);
    return out;
}

void skip_header(std::ifstream& f) {
    std::string line;
    std::getline(f, line);
}

}  // namespace

double haversine_m(double lat1, double lon1, double lat2, double lon2) {
    const double p1 = to_rad(lat1);
    const double p2 = to_rad(lat2);
    const double dp = to_rad(lat2 - lat1);
    const double dl = to_rad(lon2 - lon1);
    const double sa = std::sin(dp / 2.0);
    const double sb = std::sin(dl / 2.0);
    const double h = sa * sa + std::cos(p1) * std::cos(p2) * sb * sb;
    return 2.0 * kEarthRadiusM * std::asin(std::sqrt(h));
}

double Graph::haversine(int a, int b) const { return haversine_m(lat[a], lon[a], lat[b], lon[b]); }

Graph load_graph(const std::string& dir, const std::string& city) {
    Graph g;

    const std::string nodes_path = dir + "/" + city + "_nodes.csv";
    const std::string edges_path = dir + "/" + city + "_edges.csv";

    {
        std::ifstream f(std::filesystem::u8path(nodes_path));
        if (!f) throw std::runtime_error("cannot open " + nodes_path);
        skip_header(f);
        std::string line;
        while (std::getline(f, line)) {
            if (line.empty()) continue;
            const auto fields = split_csv(line);
            if (fields.size() < 4) throw std::runtime_error("bad nodes row: " + line);
            const int id = std::stoi(fields[0]);
            if (id != static_cast<int>(g.lat.size())) {
                throw std::runtime_error("nodes must be 0..n-1 dense, got " + fields[0]);
            }
            g.osm_id.push_back(std::stoll(fields[1]));
            g.lat.push_back(std::stod(fields[2]));
            g.lon.push_back(std::stod(fields[3]));
        }
        g.n = static_cast<int>(g.lat.size());
    }

    std::vector<int> eu;
    std::vector<int> ev;
    std::vector<double> ew;
    {
        std::ifstream f(std::filesystem::u8path(edges_path));
        if (!f) throw std::runtime_error("cannot open " + edges_path);
        skip_header(f);
        std::string line;
        while (std::getline(f, line)) {
            if (line.empty()) continue;
            const auto fields = split_csv(line);
            if (fields.size() < 3) throw std::runtime_error("bad edges row: " + line);
            const int u = std::stoi(fields[0]);
            const int v = std::stoi(fields[1]);
            const double w = std::stod(fields[2]);
            if (u < 0 || v < 0 || u >= g.n || v >= g.n) throw std::runtime_error("edge out of range");
            eu.push_back(u);
            ev.push_back(v);
            ew.push_back(w);
        }
    }

    const size_t m = eu.size();
    g.offset.assign(g.n + 1, 0);
    g.roffset.assign(g.n + 1, 0);
    for (size_t i = 0; i < m; ++i) {
        g.offset[eu[i] + 1] += 1;
        g.roffset[ev[i] + 1] += 1;
    }
    for (int i = 0; i < g.n; ++i) {
        g.offset[i + 1] += g.offset[i];
        g.roffset[i + 1] += g.roffset[i];
    }
    g.edges.resize(m);
    g.redges.resize(m);
    std::vector<int> pos_f(g.offset.begin(), g.offset.end() - 1);
    std::vector<int> pos_b(g.roffset.begin(), g.roffset.end() - 1);
    for (size_t i = 0; i < m; ++i) {
        g.edges[pos_f[eu[i]]++] = Edge{ev[i], ew[i]};
        g.redges[pos_b[ev[i]]++] = Edge{eu[i], ew[i]};
    }
    return g;
}

int nearest_node(const Graph& g, double lat_q, double lon_q) {
    int best = -1;
    double best_d = 1e300;
    for (int i = 0; i < g.n; ++i) {
        const double p1 = to_rad(g.lat[i]);
        const double p2 = to_rad(lat_q);
        const double dp = p2 - p1;
        const double dl = to_rad(g.lon[i] - lon_q);
        const double sa = std::sin(dp / 2.0);
        const double sb = std::sin(dl / 2.0);
        const double h = sa * sa + std::cos(p1) * std::cos(p2) * sb * sb;
        const double d = h;
        if (d < best_d) {
            best_d = d;
            best = i;
        }
    }
    return best;
}


Landmarks load_landmarks(const std::string& path, int n) {
    Landmarks lm;
    std::ifstream f(std::filesystem::u8path(path));
    if (!f) throw std::runtime_error("cannot open " + path);

    std::string line;
    std::getline(f, line);  // header
    std::stringstream hs(line);
    std::string col;
    int n_out = 0, n_in = 0;
    while (std::getline(hs, col, ',')) {
        if (col.size() > 4 && col.compare(col.size() - 4, 4, "_out") == 0) ++n_out;
        if (col.size() > 3 && col.compare(col.size() - 3, 3, "_in") == 0) ++n_in;
    }
    if (n_out == 0 || n_out != n_in) throw std::runtime_error("bad landmark header in " + path);
    lm.k = n_out;
    lm.out.assign(lm.k, std::vector<double>(n, -1.0));
    lm.in.assign(lm.k, std::vector<double>(n, -1.0));

    while (std::getline(f, line)) {
        if (line.empty()) continue;
        const auto fields = split_csv(line);
        if (static_cast<int>(fields.size()) < 1 + 2 * lm.k) throw std::runtime_error("bad landmark row");
        const int v = std::stoi(fields[0]);
        if (v < 0 || v >= n) continue;
        for (int k = 0; k < lm.k; ++k) {
            const std::string& a = fields[1 + k];
            const std::string& b = fields[1 + lm.k + k];
            lm.out[k][v] = a.empty() ? -1.0 : std::stod(a);
            lm.in[k][v] = b.empty() ? -1.0 : std::stod(b);
        }
    }
    return lm;
}

}  // namespace routepick
