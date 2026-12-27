#ifndef STUDYPILOT_INDEXED_PRIORITY_QUEUE_H
#define STUDYPILOT_INDEXED_PRIORITY_QUEUE_H

#include <vector>
#include <map>
#include <utility>
#include <algorithm>

namespace sp {

// Indexed Binary Max-Heap supporting O(log n) insert, extractMax, updateKey, and remove by task ID.
class IndexedPriorityQueue {
public:
    struct Item {
        int id;
        double priority;
    };

private:
    std::vector<Item> heap_;
    std::map<int, size_t> pos_;

    void swapNodes(size_t i, size_t j) {
        std::swap(heap_[i], heap_[j]);
        pos_[heap_[i].id] = i;
        pos_[heap_[j].id] = j;
    }

    static bool higher(const Item& a, const Item& b) {
        if (a.priority != b.priority) return a.priority > b.priority;
        return a.id < b.id;
    }

    void siftUp(size_t i) {
        while (i > 0) {
            size_t p = (i - 1) / 2;
            if (higher(heap_[i], heap_[p])) {
                swapNodes(i, p);
                i = p;
            } else {
                break;
            }
        }
    }

    void siftDown(size_t i) {
        size_t n = heap_.size();
        while (true) {
            size_t best = i;
            size_t l = 2 * i + 1;
            size_t r = 2 * i + 2;
            if (l < n && higher(heap_[l], heap_[best])) best = l;
            if (r < n && higher(heap_[r], heap_[best])) best = r;
            if (best != i) {
                swapNodes(i, best);
                i = best;
            } else {
                break;
            }
        }
    }

public:
    void clear() { heap_.clear(); pos_.clear(); }
    bool empty() const { return heap_.empty(); }
    size_t size() const { return heap_.size(); }
    bool contains(int id) const { return pos_.find(id) != pos_.end(); }

    void insertOrUpdate(int id, double priority) {
        std::map<int, size_t>::iterator it = pos_.find(id);
        if (it != pos_.end()) {
            size_t i = it->second;
            heap_[i].priority = priority;
            siftUp(i);
            siftDown(i);
            return;
        }
        Item item; item.id = id; item.priority = priority;
        heap_.push_back(item);
        size_t i = heap_.size() - 1;
        pos_[id] = i;
        siftUp(i);
    }

    bool remove(int id) {
        std::map<int, size_t>::iterator it = pos_.find(id);
        if (it == pos_.end()) return false;
        size_t i = it->second;
        size_t last = heap_.size() - 1;
        pos_.erase(it);
        if (i == last) {
            heap_.pop_back();
            return true;
        }
        heap_[i] = heap_[last];
        pos_[heap_[i].id] = i;
        heap_.pop_back();
        siftUp(i);
        siftDown(i);
        return true;
    }

    bool peekMax(Item& out) const {
        if (heap_.empty()) return false;
        out = heap_[0];
        return true;
    }

    bool extractMax(Item& out) {
        if (heap_.empty()) return false;
        out = heap_[0];
        remove(out.id);
        return true;
    }

    // Non-destructive priority-ordered snapshot
    std::vector<Item> sortedSnapshot() const {
        IndexedPriorityQueue copy = *this;
        std::vector<Item> out;
        out.reserve(copy.size());
        Item x;
        while (copy.extractMax(x)) out.push_back(x);
        return out;
    }
};

} // namespace sp

#endif
