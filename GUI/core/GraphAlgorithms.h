#ifndef STUDYPILOT_GRAPH_ALGORITHMS_H
#define STUDYPILOT_GRAPH_ALGORITHMS_H

#include <algorithm>
#include <cstddef>
#include <limits>
#include <map>
#include <queue>
#include <string>
#include <utility>
#include <vector>

namespace sp {

// ============================================================================
// 1. Disjoint Set Union (Union-Find) with Path Compression + Union by Rank
//    Best for: Study Group clustering, connected course tracks, peer matching.
//    Complexity: Amortized O(alpha(n)) ~ O(1) per find/unite, Space O(n).
// ============================================================================
class DisjointSet {
    std::vector<int> parent_;
    std::vector<int> rank_;
    int components_;

public:
    explicit DisjointSet(int n = 0)
        : parent_(n > 0 ? static_cast<size_t>(n) : 0),
          rank_(n > 0 ? static_cast<size_t>(n) : 0, 0),
          components_(n > 0 ? n : 0) {
        for (int i = 0; i < components_; ++i) parent_[static_cast<size_t>(i)] = i;
    }

    int find(int x) {
        if (x < 0 || static_cast<size_t>(x) >= parent_.size()) return -1;
        if (parent_[static_cast<size_t>(x)] != x) {
            parent_[static_cast<size_t>(x)] = find(parent_[static_cast<size_t>(x)]);
        }
        return parent_[static_cast<size_t>(x)];
    }

    bool unite(int a, int b) {
        int ra = find(a);
        int rb = find(b);
        if (ra < 0 || rb < 0 || ra == rb) return false;
        if (rank_[static_cast<size_t>(ra)] < rank_[static_cast<size_t>(rb)]) {
            parent_[static_cast<size_t>(ra)] = rb;
        } else if (rank_[static_cast<size_t>(ra)] > rank_[static_cast<size_t>(rb)]) {
            parent_[static_cast<size_t>(rb)] = ra;
        } else {
            parent_[static_cast<size_t>(rb)] = ra;
            ++rank_[static_cast<size_t>(ra)];
        }
        --components_;
        return true;
    }

    bool connected(int a, int b) {
        int ra = find(a);
        int rb = find(b);
        return ra >= 0 && ra == rb;
    }

    int components() const { return components_; }
    size_t size() const { return parent_.size(); }
};

// ============================================================================
// 2. Dijkstra's Shortest Study Path (min-heap priority queue)
//    Best for: computing minimum total study hours path from start course
//              to target course over a weighted prerequisite graph.
//    Complexity: O((V + E) log V), Space O(V + E).
// ============================================================================
struct WeightedEdge {
    std::string to;
    double hours;
    WeightedEdge(const std::string& t, double h) : to(t), hours(h < 0.0 ? 0.0 : h) {}
};

struct ShortestPathResult {
    bool reachable;
    double totalHours;
    std::vector<std::string> path;
    ShortestPathResult() : reachable(false), totalHours(0.0) {}
};

inline ShortestPathResult shortestStudyPath(
    const std::map<std::string, std::vector<WeightedEdge> >& adj,
    const std::string& start,
    const std::string& target
) {
    ShortestPathResult res;
    if (start.empty() || target.empty()) return res;
    if (start == target) {
        res.reachable = true;
        res.totalHours = 0.0;
        res.path.push_back(start);
        return res;
    }

    typedef std::pair<double, std::string> State;
    std::priority_queue<State, std::vector<State>, std::greater<State> > pq;
    std::map<std::string, double> dist;
    std::map<std::string, std::string> prev;

    dist[start] = 0.0;
    pq.push(std::make_pair(0.0, start));

    while (!pq.empty()) {
        State cur = pq.top();
        pq.pop();
        double d = cur.first;
        const std::string& u = cur.second;

        if (d > dist[u]) continue;
        if (u == target) {
            res.reachable = true;
            res.totalHours = d;
            std::string node = target;
            while (true) {
                res.path.push_back(node);
                if (node == start) break;
                node = prev[node];
            }
            std::reverse(res.path.begin(), res.path.end());
            return res;
        }

        std::map<std::string, std::vector<WeightedEdge> >::const_iterator it = adj.find(u);
        if (it == adj.end()) continue;
        const std::vector<WeightedEdge>& edges = it->second;
        for (size_t i = 0; i < edges.size(); ++i) {
            double nd = d + edges[i].hours;
            std::map<std::string, double>::const_iterator dit = dist.find(edges[i].to);
            if (dit == dist.end() || nd < dit->second) {
                dist[edges[i].to] = nd;
                prev[edges[i].to] = u;
                pq.push(std::make_pair(nd, edges[i].to));
            }
        }
    }
    return res;
}

} // namespace sp

#endif // STUDYPILOT_GRAPH_ALGORITHMS_H
