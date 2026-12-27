#ifndef STUDYPILOT_ADVANCED_INDEXING_H
#define STUDYPILOT_ADVANCED_INDEXING_H

#include "HashStrategies.h"
#include <cmath>
#include <cstddef>
#include <cstdint>
#include <string>
#include <utility>
#include <vector>

namespace sp {

// ============================================================================
// 1. Cuckoo Hash Table (RAII, two independent tables, worst-case O(1) lookup!)
//    Best for: read-heavy Student ID / Course Code lookups with guaranteed
//              maximum 2 probes per lookup (zero linear chains).
//    Complexity: Worst-case O(1) find/erase, Amortized O(1) insert, Space O(cap).
// ============================================================================
template <typename V>
class CuckooHashTable {
    struct Slot {
        std::string key;
        V value;
        bool occupied;
        Slot() : key(), value(), occupied(false) {}
    };

    std::vector<Slot> t1_;
    std::vector<Slot> t2_;
    size_t count_;
    bool caseInsensitive_;

    std::string norm(const std::string& k) const {
        return caseInsensitive_ ? toLowerKey(k) : k;
    }

    size_t h1(const std::string& nk) const {
        return static_cast<size_t>(fnv1aHash(nk) % t1_.size());
    }

    size_t h2(const std::string& nk) const {
        return static_cast<size_t>(secondaryHash(nk) % t2_.size());
    }

    void rehash(size_t newHalfCap) {
        size_t primeCap = nextPrimeSize(newHalfCap);
        std::vector<Slot> old1, old2;
        old1.swap(t1_);
        old2.swap(t2_);
        t1_.assign(primeCap, Slot());
        t2_.assign(primeCap, Slot());
        count_ = 0;

        for (size_t i = 0; i < old1.size(); ++i) {
            if (old1[i].occupied) insertNormalized(old1[i].key, old1[i].value);
        }
        for (size_t i = 0; i < old2.size(); ++i) {
            if (old2[i].occupied) insertNormalized(old2[i].key, old2[i].value);
        }
    }

    bool insertNormalized(std::string nk, V val) {
        // Check duplicate in at most 2 probes
        size_t i1 = h1(nk);
        if (t1_[i1].occupied && t1_[i1].key == nk) {
            t1_[i1].value = val;
            return false;
        }
        size_t i2 = h2(nk);
        if (t2_[i2].occupied && t2_[i2].key == nk) {
            t2_[i2].value = val;
            return false;
        }

        // Keep combined load factor <= 0.50 for fast, low-cycle eviction
        if ((count_ + 1) * 2 >= (t1_.size() + t2_.size())) {
            rehash(t1_.size() * 2);
        }

        const size_t maxKicks = 2 * (t1_.size() + 8);
        bool inTable1 = true;
        for (size_t kick = 0; kick < maxKicks; ++kick) {
            if (inTable1) {
                size_t idx = h1(nk);
                if (!t1_[idx].occupied) {
                    t1_[idx].key = nk;
                    t1_[idx].value = val;
                    t1_[idx].occupied = true;
                    ++count_;
                    return true;
                }
                std::swap(nk, t1_[idx].key);
                std::swap(val, t1_[idx].value);
            } else {
                size_t idx = h2(nk);
                if (!t2_[idx].occupied) {
                    t2_[idx].key = nk;
                    t2_[idx].value = val;
                    t2_[idx].occupied = true;
                    ++count_;
                    return true;
                }
                std::swap(nk, t2_[idx].key);
                std::swap(val, t2_[idx].value);
            }
            inTable1 = !inTable1;
        }

        // Cycle detected: grow and reinsert displaced entry
        rehash(t1_.size() * 2);
        return insertNormalized(nk, val);
    }

public:
    explicit CuckooHashTable(size_t initialHalfCap = 17, bool caseInsensitive = true)
        : t1_(nextPrimeSize(initialHalfCap)),
          t2_(nextPrimeSize(initialHalfCap)),
          count_(0),
          caseInsensitive_(caseInsensitive) {}

    bool insertOrUpdate(const std::string& key, const V& value) {
        if (key.empty()) return false;
        return insertNormalized(norm(key), value);
    }

    // Guaranteed worst-case O(1): strictly 2 probes!
    bool find(const std::string& key, V& out) const {
        if (count_ == 0 || key.empty()) return false;
        const std::string nk = norm(key);
        size_t i1 = h1(nk);
        if (t1_[i1].occupied && t1_[i1].key == nk) {
            out = t1_[i1].value;
            return true;
        }
        size_t i2 = h2(nk);
        if (t2_[i2].occupied && t2_[i2].key == nk) {
            out = t2_[i2].value;
            return true;
        }
        return false;
    }

    bool contains(const std::string& key) const {
        V dummy;
        return find(key, dummy);
    }

    bool erase(const std::string& key) {
        if (count_ == 0 || key.empty()) return false;
        const std::string nk = norm(key);
        size_t i1 = h1(nk);
        if (t1_[i1].occupied && t1_[i1].key == nk) {
            t1_[i1].occupied = false;
            t1_[i1].key.clear();
            --count_;
            return true;
        }
        size_t i2 = h2(nk);
        if (t2_[i2].occupied && t2_[i2].key == nk) {
            t2_[i2].occupied = false;
            t2_[i2].key.clear();
            --count_;
            return true;
        }
        return false;
    }

    void clear() {
        size_t cap = nextPrimeSize(17);
        t1_.assign(cap, Slot());
        t2_.assign(cap, Slot());
        count_ = 0;
    }

    size_t size() const { return count_; }
    size_t capacity() const { return t1_.size() + t2_.size(); }
    bool empty() const { return count_ == 0; }
    double loadFactor() const {
        size_t cap = capacity();
        return cap == 0 ? 0.0 : static_cast<double>(count_) / static_cast<double>(cap);
    }
};

// ============================================================================
// 2. Bloom Filter (RAII bitset, Kirsch-Mitzenmacher double hashing)
//    Best for: instant O(k) negative lookup before hitting DB
//              (e.g., duplicate email / username / student ID pre-check).
//    Guarantee: ZERO false negatives; tunable false-positive rate.
//    Complexity: O(k) add/mightContain, Space O(m bits).
// ============================================================================
class BloomFilter {
    std::vector<bool> bits_;
    size_t hashCount_;
    size_t inserted_;
    bool caseInsensitive_;

    std::string norm(const std::string& k) const {
        return caseInsensitive_ ? toLowerKey(k) : k;
    }

public:
    BloomFilter(size_t expectedItems = 1000, double falsePositiveRate = 0.01, bool caseInsensitive = true)
        : hashCount_(3), inserted_(0), caseInsensitive_(caseInsensitive) {
        size_t n = expectedItems == 0 ? 16 : expectedItems;
        double p = (falsePositiveRate <= 0.0 || falsePositiveRate >= 1.0) ? 0.01 : falsePositiveRate;
        double m = -(static_cast<double>(n) * std::log(p)) / (std::log(2.0) * std::log(2.0));
        size_t bitCount = static_cast<size_t>(std::ceil(m));
        if (bitCount < 64) bitCount = 64;
        double k = (static_cast<double>(bitCount) / static_cast<double>(n)) * std::log(2.0);
        size_t kc = static_cast<size_t>(std::round(k));
        hashCount_ = (kc < 1) ? 1 : ((kc > 12) ? 12 : kc);
        bits_.assign(bitCount, false);
    }

    void add(const std::string& key) {
        if (key.empty() || bits_.empty()) return;
        const std::string nk = norm(key);
        const uint64_t a = fnv1aHash(nk);
        const uint64_t b = secondaryHash(nk) | 1ULL; // ensure odd step
        const size_t m = bits_.size();
        for (size_t i = 0; i < hashCount_; ++i) {
            size_t idx = static_cast<size_t>((a + i * b) % m);
            bits_[idx] = true;
        }
        ++inserted_;
    }

    bool mightContain(const std::string& key) const {
        if (key.empty() || bits_.empty()) return false;
        const std::string nk = norm(key);
        const uint64_t a = fnv1aHash(nk);
        const uint64_t b = secondaryHash(nk) | 1ULL;
        const size_t m = bits_.size();
        for (size_t i = 0; i < hashCount_; ++i) {
            size_t idx = static_cast<size_t>((a + i * b) % m);
            if (!bits_[idx]) return false;
        }
        return true;
    }

    void clear() {
        bits_.assign(bits_.size(), false);
        inserted_ = 0;
    }

    size_t bitSize() const { return bits_.size(); }
    size_t hashFunctions() const { return hashCount_; }
    size_t insertedCount() const { return inserted_; }
};

} // namespace sp

#endif // STUDYPILOT_ADVANCED_INDEXING_H
