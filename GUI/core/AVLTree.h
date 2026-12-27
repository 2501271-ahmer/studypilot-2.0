#ifndef STUDYPILOT_AVL_TREE_H
#define STUDYPILOT_AVL_TREE_H

#include <vector>
#include <algorithm>
#include <utility>

namespace sp {

// Self-balancing AVL Tree supporting O(log n) insert/find/remove
// and O(log n + k) ordered range queries (e.g., deadline windows or priority score bands).
template <typename K, typename V>
class AVLTree {
    struct Node {
        K key;
        V value;
        int height;
        Node* left;
        Node* right;
        Node(const K& k, const V& v) : key(k), value(v), height(1), left(nullptr), right(nullptr) {}
    };

    Node* root_;
    size_t size_;

    static int h(Node* n) { return n ? n->height : 0; }
    static void upd(Node* n) { if (n) n->height = 1 + std::max(h(n->left), h(n->right)); }
    static int bf(Node* n) { return n ? h(n->left) - h(n->right) : 0; }

    static Node* rotateRight(Node* y) {
        Node* x = y->left;
        Node* T2 = x->right;
        x->right = y;
        y->left = T2;
        upd(y);
        upd(x);
        return x;
    }

    static Node* rotateLeft(Node* x) {
        Node* y = x->right;
        Node* T2 = y->left;
        y->left = x;
        x->right = T2;
        upd(x);
        upd(y);
        return y;
    }

    static Node* rebalance(Node* n) {
        upd(n);
        int b = bf(n);
        if (b > 1) {
            if (bf(n->left) < 0) n->left = rotateLeft(n->left);
            return rotateRight(n);
        }
        if (b < -1) {
            if (bf(n->right) > 0) n->right = rotateRight(n->right);
            return rotateLeft(n);
        }
        return n;
    }

    Node* insertNode(Node* n, const K& k, const V& v, bool& inserted) {
        if (!n) {
            inserted = true;
            return new Node(k, v);
        }
        if (k < n->key) n->left = insertNode(n->left, k, v, inserted);
        else if (n->key < k) n->right = insertNode(n->right, k, v, inserted);
        else {
            n->value = v;
            inserted = false;
            return n;
        }
        return rebalance(n);
    }

    static Node* minNode(Node* n) {
        while (n && n->left) n = n->left;
        return n;
    }

    Node* removeNode(Node* n, const K& k, bool& removed) {
        if (!n) return nullptr;
        if (k < n->key) n->left = removeNode(n->left, k, removed);
        else if (n->key < k) n->right = removeNode(n->right, k, removed);
        else {
            removed = true;
            if (!n->left || !n->right) {
                Node* child = n->left ? n->left : n->right;
                delete n;
                return child;
            }
            Node* succ = minNode(n->right);
            n->key = succ->key;
            n->value = succ->value;
            bool dummy = false;
            n->right = removeNode(n->right, succ->key, dummy);
        }
        return rebalance(n);
    }

    void destroy(Node* n) {
        if (!n) return;
        destroy(n->left);
        destroy(n->right);
        delete n;
    }

    void rangeHelper(Node* n, const K& lo, const K& hi, std::vector<std::pair<K, V> >& out) const {
        if (!n) return;
        if (lo < n->key) rangeHelper(n->left, lo, hi, out);
        if (!(n->key < lo) && !(hi < n->key)) out.push_back(std::make_pair(n->key, n->value));
        if (n->key < hi) rangeHelper(n->right, lo, hi, out);
    }

    void inOrderHelper(Node* n, std::vector<std::pair<K, V> >& out) const {
        if (!n) return;
        inOrderHelper(n->left, out);
        out.push_back(std::make_pair(n->key, n->value));
        inOrderHelper(n->right, out);
    }

    bool isBalancedHelper(Node* n) const {
        if (!n) return true;
        int b = bf(n);
        if (b < -1 || b > 1) return false;
        return isBalancedHelper(n->left) && isBalancedHelper(n->right);
    }

public:
    AVLTree() : root_(nullptr), size_(0) {}
    ~AVLTree() { destroy(root_); }
    AVLTree(const AVLTree&) = delete;
    AVLTree& operator=(const AVLTree&) = delete;

    void insert(const K& key, const V& value) {
        bool inserted = false;
        root_ = insertNode(root_, key, value, inserted);
        if (inserted) ++size_;
    }

    bool remove(const K& key) {
        bool removed = false;
        root_ = removeNode(root_, key, removed);
        if (removed) --size_;
        return removed;
    }

    bool find(const K& key, V& out) const {
        Node* c = root_;
        while (c) {
            if (key < c->key) c = c->left;
            else if (c->key < key) c = c->right;
            else { out = c->value; return true; }
        }
        return false;
    }

    std::vector<std::pair<K, V> > rangeQuery(const K& lo, const K& hi) const {
        std::vector<std::pair<K, V> > out;
        rangeHelper(root_, lo, hi, out);
        return out;
    }

    std::vector<std::pair<K, V> > inOrder() const {
        std::vector<std::pair<K, V> > out;
        inOrderHelper(root_, out);
        return out;
    }

    size_t size() const { return size_; }
    int height() const { return h(root_); }
    bool isBalanced() const { return isBalancedHelper(root_); }
    void clear() { destroy(root_); root_ = nullptr; size_ = 0; }
};

} // namespace sp

#endif
