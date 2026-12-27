#ifndef STUDYPILOT_LRU_CACHE_H
#define STUDYPILOT_LRU_CACHE_H

#include <cstddef>
#include <cstdint>
#include <list>
#include <unordered_map>
#include <utility>

namespace sp {

// ============================================================================
// LRU Cache (RAII, zero raw pointers, O(1) average get/put/erase)
// Best for: caching hot Student/Course lookup results and recent search queries.
// Complexity: O(1) avg get/put/erase, Space O(capacity).
// ============================================================================
template <typename K, typename V>
class LRUCache {
    typedef std::pair<K, V> Node;
    typedef typename std::list<Node>::iterator ListIter;

    size_t capacity_;
    std::list<Node> order_; // front = most recently used, back = least recently used
    std::unordered_map<K, ListIter> index_;
    uint64_t hits_;
    uint64_t misses_;
    uint64_t evictions_;

public:
    explicit LRUCache(size_t capacity = 128)
        : capacity_(capacity == 0 ? 1 : capacity),
          hits_(0),
          misses_(0),
          evictions_(0) {}

    bool get(const K& key, V& out) {
        typename std::unordered_map<K, ListIter>::iterator it = index_.find(key);
        if (it == index_.end()) {
            ++misses_;
            return false;
        }
        order_.splice(order_.begin(), order_, it->second);
        out = it->second->second;
        ++hits_;
        return true;
    }

    void put(const K& key, const V& value) {
        typename std::unordered_map<K, ListIter>::iterator it = index_.find(key);
        if (it != index_.end()) {
            it->second->second = value;
            order_.splice(order_.begin(), order_, it->second);
            return;
        }
        if (order_.size() >= capacity_) {
            const K& lruKey = order_.back().first;
            index_.erase(lruKey);
            order_.pop_back();
            ++evictions_;
        }
        order_.push_front(std::make_pair(key, value));
        index_[key] = order_.begin();
    }

    bool erase(const K& key) {
        typename std::unordered_map<K, ListIter>::iterator it = index_.find(key);
        if (it == index_.end()) return false;
        order_.erase(it->second);
        index_.erase(it);
        return true;
    }

    bool contains(const K& key) const {
        return index_.find(key) != index_.end();
    }

    void clear() {
        order_.clear();
        index_.clear();
        hits_ = 0;
        misses_ = 0;
        evictions_ = 0;
    }

    size_t size() const { return order_.size(); }
    size_t capacity() const { return capacity_; }
    bool empty() const { return order_.empty(); }
    uint64_t hits() const { return hits_; }
    uint64_t misses() const { return misses_; }
    uint64_t evictions() const { return evictions_; }
    double hitRate() const {
        uint64_t total = hits_ + misses_;
        return total == 0 ? 0.0 : static_cast<double>(hits_) / static_cast<double>(total);
    }
};

} // namespace sp

#endif // STUDYPILOT_LRU_CACHE_H
