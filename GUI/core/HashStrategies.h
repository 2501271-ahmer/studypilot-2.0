#ifndef STUDYPILOT_HASH_STRATEGIES_H
#define STUDYPILOT_HASH_STRATEGIES_H

#include "AdvancedHashTable.h"
#include <cstddef>
#include <cstdint>
#include <list>
#include <string>
#include <utility>
#include <vector>

namespace sp {

inline bool isPrimeSize(size_t n) {
    if (n < 2) return false;
    if (n % 2 == 0) return n == 2;
    for (size_t i = 3; i * i <= n; i += 2) {
        if (n % i == 0) return false;
    }
    return true;
}

inline size_t nextPrimeSize(size_t n) {
    size_t candidate = (n < 11) ? 11 : n;
    if (candidate % 2 == 0) ++candidate;
    while (!isPrimeSize(candidate)) candidate += 2;
    return candidate;
}

// Secondary independent hash (djb2a XOR mix) used as probe step for Double Hashing.
inline uint64_t secondaryHash(const std::string& s) {
    uint64_t h = 5381ULL;
    for (size_t i = 0; i < s.size(); ++i) {
        h = ((h << 5) + h) ^ static_cast<unsigned char>(s[i]);
    }
    h ^= h >> 33;
    h *= 0xff51afd7ed558ccdULL;
    h ^= h >> 33;
    return h;
}

// ============================================================================
// 1. Double Hashing Open-Addressing Hash Table (RAII, prime capacity, tombstones)
//    Best for: read-heavy Student ID / Course Code lookups with tight memory.
//    Complexity: Avg O(1) insert/find/erase, Worst O(n), Space O(capacity).
// ============================================================================
template <typename V>
class DoubleHashTable {
    enum State : uint8_t { EMPTY = 0, OCCUPIED = 1, DELETED = 2 };

    struct Slot {
        std::string key;
        V value;
        State state;
        Slot() : key(), value(), state(EMPTY) {}
    };

    std::vector<Slot> table_;
    size_t count_;
    size_t tombstones_;
    bool caseInsensitive_;

    std::string norm(const std::string& k) const {
        return caseInsensitive_ ? toLowerKey(k) : k;
    }

    size_t h1(const std::string& nk) const {
        return static_cast<size_t>(fnv1aHash(nk) % table_.size());
    }

    size_t h2(const std::string& nk) const {
        // Guaranteed non-zero and coprime with prime table_.size()
        return static_cast<size_t>(1 + (secondaryHash(nk) % (table_.size() - 1)));
    }

    void rehash(size_t newCap) {
        size_t primeCap = nextPrimeSize(newCap);
        std::vector<Slot> old;
        old.swap(table_);
        table_.assign(primeCap, Slot());
        count_ = 0;
        tombstones_ = 0;
        for (size_t i = 0; i < old.size(); ++i) {
            if (old[i].state == OCCUPIED) {
                insertNormalized(old[i].key, old[i].value);
            }
        }
    }

    bool insertNormalized(const std::string& nk, const V& value) {
        // Resize when (live + tombstones + 1) / cap >= 0.70
        if ((count_ + tombstones_ + 1) * 10 >= table_.size() * 7) {
            size_t target = (count_ * 2 > table_.size()) ? table_.size() * 2 : table_.size();
            rehash(target);
        }
        const size_t cap = table_.size();
        const size_t start = h1(nk);
        const size_t step = h2(nk);
        size_t firstDeleted = cap;

        for (size_t i = 0; i < cap; ++i) {
            size_t idx = (start + i * step) % cap;
            if (table_[idx].state == OCCUPIED) {
                if (table_[idx].key == nk) {
                    table_[idx].value = value;
                    return false; // updated duplicate key
                }
            } else if (table_[idx].state == DELETED) {
                if (firstDeleted == cap) firstDeleted = idx;
            } else {
                size_t dst = (firstDeleted != cap) ? firstDeleted : idx;
                if (table_[dst].state == DELETED) --tombstones_;
                table_[dst].key = nk;
                table_[dst].value = value;
                table_[dst].state = OCCUPIED;
                ++count_;
                return true;
            }
        }
        if (firstDeleted != cap) {
            --tombstones_;
            table_[firstDeleted].key = nk;
            table_[firstDeleted].value = value;
            table_[firstDeleted].state = OCCUPIED;
            ++count_;
            return true;
        }
        rehash(cap * 2);
        return insertNormalized(nk, value);
    }

public:
    explicit DoubleHashTable(size_t initialCap = 31, bool caseInsensitive = true)
        : table_(nextPrimeSize(initialCap)), count_(0), tombstones_(0), caseInsensitive_(caseInsensitive) {}

    bool insertOrUpdate(const std::string& key, const V& value) {
        if (key.empty()) return false;
        return insertNormalized(norm(key), value);
    }

    bool find(const std::string& key, V& out) const {
        if (count_ == 0 || key.empty()) return false;
        const std::string nk = norm(key);
        const size_t cap = table_.size();
        const size_t start = h1(nk);
        const size_t step = h2(nk);

        for (size_t i = 0; i < cap; ++i) {
            size_t idx = (start + i * step) % cap;
            if (table_[idx].state == EMPTY) return false;
            if (table_[idx].state == OCCUPIED && table_[idx].key == nk) {
                out = table_[idx].value;
                return true;
            }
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
        const size_t cap = table_.size();
        const size_t start = h1(nk);
        const size_t step = h2(nk);

        for (size_t i = 0; i < cap; ++i) {
            size_t idx = (start + i * step) % cap;
            if (table_[idx].state == EMPTY) return false;
            if (table_[idx].state == OCCUPIED && table_[idx].key == nk) {
                table_[idx].state = DELETED;
                table_[idx].key.clear();
                --count_;
                ++tombstones_;
                // Compact tombstones if they exceed 35% of capacity
                if (tombstones_ * 10 >= cap * 3.5) {
                    rehash(count_ * 2 + 11);
                }
                return true;
            }
        }
        return false;
    }

    void clear() {
        table_.assign(nextPrimeSize(31), Slot());
        count_ = 0;
        tombstones_ = 0;
    }

    size_t size() const { return count_; }
    size_t capacity() const { return table_.size(); }
    size_t tombstones() const { return tombstones_; }
    bool empty() const { return count_ == 0; }
    double loadFactor() const {
        return table_.empty() ? 0.0 : static_cast<double>(count_) / static_cast<double>(table_.size());
    }
};

// ============================================================================
// 2. Separate Chaining Hash Table (RAII, dynamic rehashing, collision buckets)
//    Best for: write/delete-heavy Email & Task ID indexes with predictable erases.
//    Complexity: Avg O(1) insert/find/erase (with load factor <= 1.0), Worst O(n).
// ============================================================================
template <typename V>
class ChainedHashTable {
    typedef std::pair<std::string, V> Entry;
    std::vector<std::list<Entry> > buckets_;
    size_t count_;
    bool caseInsensitive_;

    std::string norm(const std::string& k) const {
        return caseInsensitive_ ? toLowerKey(k) : k;
    }

    size_t bucketIndex(const std::string& nk) const {
        return static_cast<size_t>(fnv1aHash(nk) % buckets_.size());
    }

    void rehash(size_t newCap) {
        size_t primeCap = nextPrimeSize(newCap);
        std::vector<std::list<Entry> > old;
        old.swap(buckets_);
        buckets_.assign(primeCap, std::list<Entry>());
        for (size_t i = 0; i < old.size(); ++i) {
            typename std::list<Entry>::iterator it = old[i].begin();
            for (; it != old[i].end(); ++it) {
                size_t idx = bucketIndex(it->first);
                buckets_[idx].push_back(*it);
            }
        }
    }

public:
    explicit ChainedHashTable(size_t initialCap = 31, bool caseInsensitive = true)
        : buckets_(nextPrimeSize(initialCap)), count_(0), caseInsensitive_(caseInsensitive) {}

    bool insertOrUpdate(const std::string& key, const V& value) {
        if (key.empty()) return false;
        const std::string nk = norm(key);
        if (count_ + 1 > buckets_.size()) {
            rehash(buckets_.size() * 2);
        }
        std::list<Entry>& chain = buckets_[bucketIndex(nk)];
        typename std::list<Entry>::iterator it = chain.begin();
        for (; it != chain.end(); ++it) {
            if (it->first == nk) {
                it->second = value;
                return false; // updated duplicate key
            }
        }
        chain.push_back(std::make_pair(nk, value));
        ++count_;
        return true;
    }

    bool find(const std::string& key, V& out) const {
        if (count_ == 0 || key.empty()) return false;
        const std::string nk = norm(key);
        const std::list<Entry>& chain = buckets_[bucketIndex(nk)];
        typename std::list<Entry>::const_iterator it = chain.begin();
        for (; it != chain.end(); ++it) {
            if (it->first == nk) {
                out = it->second;
                return true;
            }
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
        std::list<Entry>& chain = buckets_[bucketIndex(nk)];
        typename std::list<Entry>::iterator it = chain.begin();
        for (; it != chain.end(); ++it) {
            if (it->first == nk) {
                chain.erase(it);
                --count_;
                return true;
            }
        }
        return false;
    }

    void clear() {
        buckets_.assign(nextPrimeSize(31), std::list<Entry>());
        count_ = 0;
    }

    size_t maxBucketSize() const {
        size_t best = 0;
        for (size_t i = 0; i < buckets_.size(); ++i) {
            if (buckets_[i].size() > best) best = buckets_[i].size();
        }
        return best;
    }

    size_t size() const { return count_; }
    size_t capacity() const { return buckets_.size(); }
    bool empty() const { return count_ == 0; }
    double loadFactor() const {
        return buckets_.empty() ? 0.0 : static_cast<double>(count_) / static_cast<double>(buckets_.size());
    }
};

} // namespace sp

#endif // STUDYPILOT_HASH_STRATEGIES_H
