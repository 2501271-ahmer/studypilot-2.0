#ifndef STUDYPILOT_BK_TREE_H
#define STUDYPILOT_BK_TREE_H

#include "AdvancedHashTable.h"
#include "InvertedIndex.h"
#include <algorithm>
#include <cstddef>
#include <map>
#include <string>
#include <vector>

namespace sp {

// ============================================================================
// BK-Tree (Burkhard-Keller Tree) for fast metric-space fuzzy typo search.
// Pure RAII arena storage (zero raw pointers, zero leaks).
// Best for: StudyPilot autocomplete & typo-tolerant academic search bar
//           ("calclus" -> "calculus", "algorthm" -> "algorithm").
// Complexity: Avg sub-linear O(n^alpha) fuzzy lookup (alpha < 1), Space O(n).
// ============================================================================
class BKTree {
    struct Node {
        std::string term;
        std::map<int, size_t> children; // edit distance -> node index in arena
        explicit Node(const std::string& t) : term(t) {}
    };

    std::vector<Node> nodes_;

    void searchRec(size_t nodeIdx, const std::string& query, int maxDist, std::vector<std::pair<int, std::string> >& out) const {
        const Node& node = nodes_[nodeIdx];
        int d = InvertedIndex::levenshtein(query, node.term);
        if (d <= maxDist) {
            out.push_back(std::make_pair(d, node.term));
        }
        int lo = d - maxDist;
        int hi = d + maxDist;
        for (std::map<int, size_t>::const_iterator it = node.children.lower_bound(lo);
             it != node.children.end() && it->first <= hi;
             ++it) {
            searchRec(it->second, query, maxDist, out);
        }
    }

public:
    struct Match {
        std::string term;
        int distance;
    };

    BKTree() {}

    bool insert(const std::string& rawTerm) {
        if (rawTerm.empty()) return false;
        std::string term = toLowerKey(rawTerm);
        if (nodes_.empty()) {
            nodes_.push_back(Node(term));
            return true;
        }
        size_t cur = 0;
        while (true) {
            int d = InvertedIndex::levenshtein(term, nodes_[cur].term);
            if (d == 0) return false; // duplicate term
            std::map<int, size_t>::iterator it = nodes_[cur].children.find(d);
            if (it == nodes_[cur].children.end()) {
                size_t newIdx = nodes_.size();
                nodes_.push_back(Node(term));
                nodes_[cur].children[d] = newIdx;
                return true;
            }
            cur = it->second;
        }
    }

    std::vector<Match> search(const std::string& rawQuery, int maxDist = 2) const {
        std::vector<Match> result;
        if (nodes_.empty() || rawQuery.empty() || maxDist < 0) return result;
        std::string query = toLowerKey(rawQuery);
        std::vector<std::pair<int, std::string> > raw;
        searchRec(0, query, maxDist, raw);
        std::sort(raw.begin(), raw.end());
        result.reserve(raw.size());
        for (size_t i = 0; i < raw.size(); ++i) {
            Match m;
            m.distance = raw[i].first;
            m.term = raw[i].second;
            result.push_back(m);
        }
        return result;
    }

    void clear() { nodes_.clear(); }
    size_t size() const { return nodes_.size(); }
    bool empty() const { return nodes_.empty(); }
};

} // namespace sp

#endif // STUDYPILOT_BK_TREE_H
