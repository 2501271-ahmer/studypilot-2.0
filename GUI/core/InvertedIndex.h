#ifndef STUDYPILOT_INVERTED_INDEX_H
#define STUDYPILOT_INVERTED_INDEX_H

#include <string>
#include <vector>
#include <map>
#include <cmath>
#include <cctype>
#include <algorithm>
#include <utility>

namespace sp {

// Inverted Index with BM25-style ranking and Levenshtein fuzzy fallback.
class InvertedIndex {
    struct Posting {
        int docId;
        int freq;
    };

    std::map<std::string, std::vector<Posting> > index_;
    std::map<int, int> docLen_;
    double avgDocLen_;

    static std::vector<std::string> tokenize(const std::string& text) {
        std::vector<std::string> tokens;
        std::string cur;
        for (size_t i = 0; i < text.size(); ++i) {
            unsigned char c = static_cast<unsigned char>(text[i]);
            if (std::isalnum(c)) {
                cur.push_back(static_cast<char>(std::tolower(c)));
            } else if (!cur.empty()) {
                tokens.push_back(cur);
                cur.clear();
            }
        }
        if (!cur.empty()) tokens.push_back(cur);
        return tokens;
    }

    void updateAvgLen() {
        if (docLen_.empty()) { avgDocLen_ = 0.0; return; }
        double sum = 0.0;
        for (std::map<int, int>::const_iterator it = docLen_.begin(); it != docLen_.end(); ++it) {
            sum += it->second;
        }
        avgDocLen_ = sum / static_cast<double>(docLen_.size());
    }

public:
    struct Result {
        int docId;
        double score;
        bool fuzzy;
    };

    InvertedIndex() : avgDocLen_(0.0) {}

    static int levenshtein(const std::string& a, const std::string& b) {
        size_t n = a.size(), m = b.size();
        if (n == 0) return static_cast<int>(m);
        if (m == 0) return static_cast<int>(n);
        std::vector<int> prev(m + 1), curr(m + 1);
        for (size_t j = 0; j <= m; ++j) prev[j] = static_cast<int>(j);
        for (size_t i = 1; i <= n; ++i) {
            curr[0] = static_cast<int>(i);
            for (size_t j = 1; j <= m; ++j) {
                int cost = (a[i - 1] == b[j - 1]) ? 0 : 1;
                curr[j] = std::min(std::min(prev[j] + 1, curr[j - 1] + 1), prev[j - 1] + cost);
            }
            prev.swap(curr);
        }
        return prev[m];
    }

    void clear() {
        index_.clear();
        docLen_.clear();
        avgDocLen_ = 0.0;
    }

    void addDocument(int docId, const std::string& text) {
        std::vector<std::string> tokens = tokenize(text);
        if (tokens.empty()) return;
        std::map<std::string, int> tf;
        for (size_t i = 0; i < tokens.size(); ++i) tf[tokens[i]] += 1;
        docLen_[docId] = static_cast<int>(tokens.size());
        for (std::map<std::string, int>::const_iterator it = tf.begin(); it != tf.end(); ++it) {
            Posting p; p.docId = docId; p.freq = it->second;
            index_[it->first].push_back(p);
        }
        updateAvgLen();
    }

    // Ranked BM25 search with optional prefix + fuzzy typo fallback
    std::vector<Result> search(const std::string& query, bool allowFuzzy = true, int maxEditDist = 2) const {
        std::vector<std::string> qtokens = tokenize(query);
        std::vector<Result> out;
        if (qtokens.empty() || docLen_.empty()) return out;

        const double k1 = 1.5;
        const double b = 0.75;
        const double N = static_cast<double>(docLen_.size());
        std::map<int, double> scores;
        std::map<int, bool> usedFuzzy;

        for (size_t qi = 0; qi < qtokens.size(); ++qi) {
            const std::string& qt = qtokens[qi];
            bool exactHit = false;

            for (std::map<std::string, std::vector<Posting> >::const_iterator it = index_.begin(); it != index_.end(); ++it) {
                const std::string& term = it->first;
                double termWeight = 0.0;
                bool isFuzzy = false;

                if (term == qt) {
                    termWeight = 1.0;
                    exactHit = true;
                } else if (term.size() > qt.size() && term.compare(0, qt.size(), qt) == 0) {
                    termWeight = 0.8;
                    exactHit = true;
                } else if (allowFuzzy && qt.size() >= 3) {
                    int maxD = qt.size() <= 4 ? 1 : maxEditDist;
                    int d = levenshtein(qt, term);
                    if (d <= maxD) {
                        termWeight = 0.5 / static_cast<double>(d);
                        isFuzzy = true;
                    }
                }

                if (termWeight <= 0.0) continue;

                const std::vector<Posting>& postings = it->second;
                double df = static_cast<double>(postings.size());
                double idf = std::log((N - df + 0.5) / (df + 0.5) + 1.0);
                for (size_t pi = 0; pi < postings.size(); ++pi) {
                    int docId = postings[pi].docId;
                    double tf = static_cast<double>(postings[pi].freq);
                    double dl = static_cast<double>(docLen_.find(docId)->second);
                    double denom = tf + k1 * (1.0 - b + b * (avgDocLen_ > 0.0 ? dl / avgDocLen_ : 1.0));
                    double bm25 = idf * ((tf * (k1 + 1.0)) / denom) * termWeight;
                    scores[docId] += bm25;
                    if (isFuzzy && !exactHit) usedFuzzy[docId] = true;
                }
            }
        }

        out.reserve(scores.size());
        for (std::map<int, double>::const_iterator it = scores.begin(); it != scores.end(); ++it) {
            Result r;
            r.docId = it->first;
            r.score = it->second;
            std::map<int, bool>::const_iterator fi = usedFuzzy.find(it->first);
            r.fuzzy = (fi != usedFuzzy.end() && fi->second);
            out.push_back(r);
        }
        std::sort(out.begin(), out.end(), [](const Result& a, const Result& b) {
            if (a.score != b.score) return a.score > b.score;
            return a.docId < b.docId;
        });
        return out;
    }

    size_t documentCount() const { return docLen_.size(); }
    size_t termCount() const { return index_.size(); }
};

} // namespace sp

#endif
