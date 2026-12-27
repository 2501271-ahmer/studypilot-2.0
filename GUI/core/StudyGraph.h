#ifndef STUDYPILOT_STUDY_GRAPH_H
#define STUDYPILOT_STUDY_GRAPH_H

#include <string>
#include <vector>
#include <map>
#include <set>
#include <queue>
#include <algorithm>

namespace sp {

// Directed Acyclic Graph (DAG) for Course Prerequisites & Task Dependencies.
// Edge u -> v means "u must be completed before v".
class StudyGraph {
    std::set<std::string> nodes_;
    std::map<std::string, std::vector<std::string> > adj_;
    std::map<std::string, std::vector<std::string> > rev_;
    std::map<std::string, double> weight_; // estimated hours / duration

    // Returns true if `target` is reachable from `start` via adj_
    bool canReach(const std::string& start, const std::string& target) const {
        if (start == target) return true;
        std::set<std::string> visited;
        std::queue<std::string> q;
        q.push(start);
        visited.insert(start);
        while (!q.empty()) {
            std::string u = q.front(); q.pop();
            std::map<std::string, std::vector<std::string> >::const_iterator it = adj_.find(u);
            if (it == adj_.end()) continue;
            for (size_t i = 0; i < it->second.size(); ++i) {
                const std::string& v = it->second[i];
                if (v == target) return true;
                if (visited.insert(v).second) q.push(v);
            }
        }
        return false;
    }

public:
    struct CriticalPathResult {
        std::vector<std::string> order;
        std::vector<std::string> criticalPath;
        std::map<std::string, double> earliestStart;
        std::map<std::string, double> earliestFinish;
        std::map<std::string, double> slack;
        double totalDuration;
        CriticalPathResult() : totalDuration(0.0) {}
    };

    void clear() {
        nodes_.clear();
        adj_.clear();
        rev_.clear();
        weight_.clear();
    }

    void addNode(const std::string& id, double durationHours = 1.0) {
        nodes_.insert(id);
        weight_[id] = durationHours > 0.0 ? durationHours : 0.0;
    }

    // Adds prerequisite edge (prereq -> dependent). Rejects self-loops and cycles.
    bool addDependency(const std::string& prereq, const std::string& dependent) {
        if (prereq.empty() || dependent.empty() || prereq == dependent) return false;
        nodes_.insert(prereq);
        nodes_.insert(dependent);
        // Adding prereq -> dependent creates a cycle iff dependent can already reach prereq.
        if (canReach(dependent, prereq)) return false;

        std::vector<std::string>& outList = adj_[prereq];
        for (size_t i = 0; i < outList.size(); ++i) {
            if (outList[i] == dependent) return true; // already exists
        }
        outList.push_back(dependent);
        rev_[dependent].push_back(prereq);
        return true;
    }

    bool removeDependency(const std::string& prereq, const std::string& dependent) {
        std::map<std::string, std::vector<std::string> >::iterator it = adj_.find(prereq);
        if (it == adj_.end()) return false;
        std::vector<std::string>& out = it->second;
        size_t before = out.size();
        out.erase(std::remove(out.begin(), out.end(), dependent), out.end());
        std::map<std::string, std::vector<std::string> >::iterator rit = rev_.find(dependent);
        if (rit != rev_.end()) {
            rit->second.erase(std::remove(rit->second.begin(), rit->second.end(), prereq), rit->second.end());
        }
        return out.size() != before;
    }

    // Kahn's Topological Sort: optimal order respecting all prerequisites.
    std::vector<std::string> topologicalSort(bool& hasCycle) const {
        std::map<std::string, int> indeg;
        for (std::set<std::string>::const_iterator it = nodes_.begin(); it != nodes_.end(); ++it) {
            indeg[*it] = 0;
        }
        for (std::map<std::string, std::vector<std::string> >::const_iterator it = adj_.begin(); it != adj_.end(); ++it) {
            for (size_t i = 0; i < it->second.size(); ++i) {
                indeg[it->second[i]] += 1;
            }
        }
        // Min-heap for deterministic lexicographical order
        std::priority_queue<std::string, std::vector<std::string>, std::greater<std::string> > q;
        for (std::map<std::string, int>::const_iterator it = indeg.begin(); it != indeg.end(); ++it) {
            if (it->second == 0) q.push(it->first);
        }
        std::vector<std::string> order;
        while (!q.empty()) {
            std::string u = q.top(); q.pop();
            order.push_back(u);
            std::map<std::string, std::vector<std::string> >::const_iterator it = adj_.find(u);
            if (it == adj_.end()) continue;
            for (size_t i = 0; i < it->second.size(); ++i) {
                const std::string& v = it->second[i];
                if (--indeg[v] == 0) q.push(v);
            }
        }
        hasCycle = (order.size() != nodes_.size());
        return order;
    }

    // BFS closure of all prerequisites needed before starting `nodeId`.
    std::vector<std::string> prerequisitesOf(const std::string& nodeId) const {
        std::vector<std::string> result;
        std::set<std::string> visited;
        std::queue<std::string> q;
        q.push(nodeId);
        visited.insert(nodeId);
        while (!q.empty()) {
            std::string u = q.front(); q.pop();
            std::map<std::string, std::vector<std::string> >::const_iterator it = rev_.find(u);
            if (it == rev_.end()) continue;
            for (size_t i = 0; i < it->second.size(); ++i) {
                const std::string& p = it->second[i];
                if (visited.insert(p).second) {
                    result.push_back(p);
                    q.push(p);
                }
            }
        }
        return result;
    }

    // Critical Path Method (CPM) on the DAG.
    CriticalPathResult computeCriticalPath() const {
        CriticalPathResult res;
        bool hasCycle = false;
        res.order = topologicalSort(hasCycle);
        if (hasCycle || res.order.empty()) return res;

        for (size_t i = 0; i < res.order.size(); ++i) {
            const std::string& u = res.order[i];
            double es = 0.0;
            std::map<std::string, std::vector<std::string> >::const_iterator rit = rev_.find(u);
            if (rit != rev_.end()) {
                for (size_t j = 0; j < rit->second.size(); ++j) {
                    es = std::max(es, res.earliestFinish[rit->second[j]]);
                }
            }
            double w = 0.0;
            std::map<std::string, double>::const_iterator wit = weight_.find(u);
            if (wit != weight_.end()) w = wit->second;
            res.earliestStart[u] = es;
            res.earliestFinish[u] = es + w;
            res.totalDuration = std::max(res.totalDuration, es + w);
        }

        std::map<std::string, double> lf;
        for (int i = static_cast<int>(res.order.size()) - 1; i >= 0; --i) {
            const std::string& u = res.order[static_cast<size_t>(i)];
            double latestFinish = res.totalDuration;
            std::map<std::string, std::vector<std::string> >::const_iterator it = adj_.find(u);
            if (it != adj_.end() && !it->second.empty()) {
                for (size_t j = 0; j < it->second.size(); ++j) {
                    const std::string& v = it->second[j];
                    double wv = 0.0;
                    std::map<std::string, double>::const_iterator wit = weight_.find(v);
                    if (wit != weight_.end()) wv = wit->second;
                    latestFinish = std::min(latestFinish, lf[v] - wv);
                }
            }
            lf[u] = latestFinish;
            double s = latestFinish - res.earliestFinish[u];
            if (s < 0.0) s = 0.0;
            res.slack[u] = s;
            if (s <= 1e-6) res.criticalPath.push_back(u);
        }
        std::reverse(res.criticalPath.begin(), res.criticalPath.end());
        return res;
    }

    const std::set<std::string>& nodes() const { return nodes_; }
    const std::map<std::string, std::vector<std::string> >& edges() const { return adj_; }
};

} // namespace sp

#endif
