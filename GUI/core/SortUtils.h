#ifndef STUDYPILOT_SORT_UTILS_H
#define STUDYPILOT_SORT_UTILS_H

#include <cstddef>
#include <functional>
#include <utility>
#include <vector>

namespace sp {

// ============================================================================
// Efficient Sorting & Ranking Utilities (RAII, comparator-driven, std C++11)
//   - mergeSort: Stable, O(n log n) worst-case, O(n) aux space.
//                Best for: ranking academic tasks when tie-order matters.
//   - heapSort:  In-place, O(n log n) worst-case, O(1) aux space.
//                Best for: memory-constrained sorting of large score arrays.
//   - topK:      O(n log k) selection using a bounded binary heap.
//                Best for: fetching top-K urgent tasks or top-K search results.
// ============================================================================

namespace detail {

template <typename T, typename Compare>
void mergeRange(std::vector<T>& arr, std::vector<T>& buf, size_t lo, size_t mid, size_t hi, Compare comp) {
    size_t i = lo;
    size_t j = mid;
    size_t k = lo;
    while (i < mid && j < hi) {
        // Stable: if equal, take left element first
        if (comp(arr[j], arr[i])) {
            buf[k++] = std::move(arr[j++]);
        } else {
            buf[k++] = std::move(arr[i++]);
        }
    }
    while (i < mid) buf[k++] = std::move(arr[i++]);
    while (j < hi) buf[k++] = std::move(arr[j++]);
    for (size_t idx = lo; idx < hi; ++idx) {
        arr[idx] = std::move(buf[idx]);
    }
}

template <typename T, typename Compare>
void mergeSortRec(std::vector<T>& arr, std::vector<T>& buf, size_t lo, size_t hi, Compare comp) {
    if (hi - lo <= 1) return;
    size_t mid = lo + (hi - lo) / 2;
    mergeSortRec(arr, buf, lo, mid, comp);
    mergeSortRec(arr, buf, mid, hi, comp);
    mergeRange(arr, buf, lo, mid, hi, comp);
}

template <typename T, typename Compare>
void siftDownMax(std::vector<T>& arr, size_t start, size_t end, Compare comp) {
    size_t root = start;
    while (true) {
        size_t child = root * 2 + 1;
        if (child >= end) break;
        size_t swapIdx = root;
        if (comp(arr[swapIdx], arr[child])) swapIdx = child;
        if (child + 1 < end && comp(arr[swapIdx], arr[child + 1])) swapIdx = child + 1;
        if (swapIdx == root) break;
        std::swap(arr[root], arr[swapIdx]);
        root = swapIdx;
    }
}

} // namespace detail

template <typename T, typename Compare>
void mergeSort(std::vector<T>& arr, Compare comp) {
    if (arr.size() <= 1) return;
    std::vector<T> buf(arr.size());
    detail::mergeSortRec(arr, buf, 0, arr.size(), comp);
}

template <typename T>
void mergeSort(std::vector<T>& arr) {
    mergeSort(arr, std::less<T>());
}

template <typename T, typename Compare>
void heapSort(std::vector<T>& arr, Compare comp) {
    const size_t n = arr.size();
    if (n <= 1) return;
    for (size_t start = n / 2; start-- > 0;) {
        detail::siftDownMax(arr, start, n, comp);
    }
    for (size_t end = n; end-- > 1;) {
        std::swap(arr[0], arr[end]);
        detail::siftDownMax(arr, 0, end, comp);
    }
}

template <typename T>
void heapSort(std::vector<T>& arr) {
    heapSort(arr, std::less<T>());
}

// Returns the top K elements according to `better(a, b)` (true if a ranks ahead of b).
template <typename T, typename Better>
std::vector<T> topK(const std::vector<T>& arr, size_t k, Better better) {
    std::vector<T> result;
    if (k == 0 || arr.empty()) return result;
    if (k >= arr.size()) {
        result = arr;
        mergeSort(result, better);
        return result;
    }
    // Keep a bounded heap where index 0 is the WORST among the top-K candidates
    auto worseFirst = [&better](const T& a, const T& b) { return better(b, a); };
    result.reserve(k);
    for (size_t i = 0; i < arr.size(); ++i) {
        if (result.size() < k) {
            result.push_back(arr[i]);
            if (result.size() == k) {
                for (size_t start = k / 2; start-- > 0;) {
                    detail::siftDownMax(result, start, k, [&worseFirst](const T& x, const T& y) {
                        return !worseFirst(x, y);
                    });
                }
            }
        } else if (better(arr[i], result[0])) {
            result[0] = arr[i];
            detail::siftDownMax(result, 0, k, [&worseFirst](const T& x, const T& y) {
                return !worseFirst(x, y);
            });
        }
    }
    mergeSort(result, better);
    return result;
}

} // namespace sp

#endif // STUDYPILOT_SORT_UTILS_H
