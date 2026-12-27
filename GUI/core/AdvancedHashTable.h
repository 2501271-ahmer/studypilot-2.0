#ifndef STUDYPILOT_ADVANCED_HASH_TABLE_H
#define STUDYPILOT_ADVANCED_HASH_TABLE_H

#include <string>
#include <vector>
#include <cctype>
#include <cstdint>
#include <utility>

namespace sp {

inline std::string toLowerKey(const std::string& s) {
    std::string out;
    out.reserve(s.size());
    for (size_t i = 0; i < s.size(); ++i) {
        out.push_back(static_cast<char>(std::tolower(static_cast<unsigned char>(s[i]))));
    }
    return out;
}

inline uint64_t fnv1aHash(const std::string& s) {
    uint64_t h = 14695981039346656037ULL;
    for (size_t i = 0; i < s.size(); ++i) {
        h ^= static_cast<unsigned char>(s[i]);
        h *= 1099511628211ULL;
    }
    // SplitMix64 finalizer for strong avalanche
    h ^= h >> 30;
    h *= 0xbf58476d1ce4e5b9ULL;
    h ^= h >> 27;
    h *= 0x94d049bb133111ebULL;
    h ^= h >> 31;
    return h;
}

// Robin Hood Open-Addressing Hash Table (case-insensitive string keys)
// Avg O(1) insert/find/erase with bounded probe variance.
template <typename V>
class RobinHoodHashTable {
    struct Entry {
        std::string key;      // normalized lowercase key
        V value;
        uint32_t dist;        // probe distance from ideal bucket
        bool occupied;
        Entry() : value(), dist(0), occupied(false) {}
    };

    std::vector<Entry> table_;
    size_t count_;
    bool caseInsensitive_;

    std::string norm(const std::string& k) const {
        return caseInsensitive_ ? toLowerKey(k) : k;
    }

    size_t idealIndex(const std::string& nk) const {
        return static_cast<size_t>(fnv1aHash(nk) % table_.size());
    }

    void rehash(size_t newCap) {
        std::vector<Entry> old;
        old.swap(table_);
        table_.assign(newCap, Entry());
        count_ = 0;
        for (size_t i = 0; i < old.size(); ++i) {
            if (old[i].occupied) {
                insertNormalized(old[i].key, old[i].value);
            }
        }
    }

    bool insertNormalized(std::string nk, V val) {
        if ((count_ + 1) * 4 >= table_.size() * 3) {
            rehash(table_.size() * 2 + 1);
        }
        size_t idx = idealIndex(nk);
        uint32_t d = 0;
        while (true) {
            if (!table_[idx].occupied) {
                table_[idx].key = nk;
                table_[idx].value = val;
                table_[idx].dist = d;
                table_[idx].occupied = true;
                ++count_;
                return true;
            }
            if (table_[idx].key == nk) {
                table_[idx].value = val;
                return false; // updated existing
            }
            if (table_[idx].dist < d) {
                std::swap(nk, table_[idx].key);
                std::swap(val, table_[idx].value);
                std::swap(d, table_[idx].dist);
            }
            idx = (idx + 1) % table_.size();
            ++d;
        }
    }

public:
    explicit RobinHoodHashTable(size_t initialCap = 31, bool caseInsensitive = true)
        : table_(initialCap < 11 ? 11 : initialCap), count_(0), caseInsensitive_(caseInsensitive) {}

    bool insertOrUpdate(const std::string& key, const V& value) {
        return insertNormalized(norm(key), value);
    }

    bool find(const std::string& key, V& out) const {
        if (count_ == 0) return false;
        std::string nk = norm(key);
        size_t idx = idealIndex(nk);
        uint32_t d = 0;
        while (true) {
            if (!table_[idx].occupied || table_[idx].dist < d) return false;
            if (table_[idx].key == nk) {
                out = table_[idx].value;
                return true;
            }
            idx = (idx + 1) % table_.size();
            ++d;
        }
    }

    bool contains(const std::string& key) const {
        V tmp;
        return find(key, tmp);
    }

    bool erase(const std::string& key) {
        if (count_ == 0) return false;
        std::string nk = norm(key);
        size_t idx = idealIndex(nk);
        uint32_t d = 0;
        while (true) {
            if (!table_[idx].occupied || table_[idx].dist < d) return false;
            if (table_[idx].key == nk) {
                // Backward-shift deletion avoids tombstones
                size_t curr = idx;
                while (true) {
                    size_t next = (curr + 1) % table_.size();
                    if (!table_[next].occupied || table_[next].dist == 0) {
                        table_[curr].occupied = false;
                        table_[curr].key.clear();
                        table_[curr].dist = 0;
                        break;
                    }
                    table_[curr] = table_[next];
                    table_[curr].dist -= 1;
                    curr = next;
                }
                --count_;
                return true;
            }
            idx = (idx + 1) % table_.size();
            ++d;
        }
    }

    size_t size() const { return count_; }
    size_t capacity() const { return table_.size(); }
    bool empty() const { return count_ == 0; }
    void clear() {
        table_.assign(table_.size(), Entry());
        count_ = 0;
    }

    template <typename Fn>
    void forEach(Fn fn) const {
        for (size_t i = 0; i < table_.size(); ++i) {
            if (table_[i].occupied) fn(table_[i].key, table_[i].value);
        }
    }
};

} // namespace sp

#endif
