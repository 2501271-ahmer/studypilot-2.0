#include <iostream>
#include <cassert>
#include <chrono>
#include <cmath>
#include <string>
#include <vector>

#include "AdvancedHashTable.h"
#include "HashStrategies.h"
#include "AdvancedIndexing.h"
#include "BKTree.h"
#include "GraphAlgorithms.h"
#include "LRUCache.h"
#include "SortUtils.h"
#include "AVLTree.h"
#include "InvertedIndex.h"
#include "IndexedPriorityQueue.h"
#include "StudyGraph.h"
#include "AnalyticsEngine.h"
#include "CommandHistory.h"
#include "JsonLite.h"

using namespace std;
using namespace sp;

static int g_passed = 0;
#define CHECK(cond, msg) do { if (!(cond)) { cerr << "[FAIL] " << msg << endl; return 1; } ++g_passed; } while (0)

static int testHashTable() {
    RobinHoodHashTable<int> ht(11, true);
    for (int i = 0; i < 200; ++i) {
        CHECK(ht.insertOrUpdate("Student_" + to_string(i), i), "insert new key");
    }
    CHECK(ht.size() == 200, "hash table size after 200 inserts");
    int v = -1;
    CHECK(ht.find("student_42", v) && v == 42, "case-insensitive lookup");
    CHECK(!ht.insertOrUpdate("STUDENT_42", 999), "update existing key");
    CHECK(ht.find("student_42", v) && v == 999, "updated value read");
    CHECK(ht.erase("student_10"), "erase existing");
    CHECK(!ht.erase("student_10"), "erase missing");
    CHECK(!ht.contains("student_10"), "erased key gone");
    CHECK(ht.size() == 199, "size decremented after erase");
    for (int i = 0; i < 200; ++i) {
        if (i == 10) continue;
        CHECK(ht.find("STUDENT_" + to_string(i), v), "all remaining keys reachable after backward-shift delete");
    }
    cout << "[PASS] RobinHoodHashTable" << endl;
    return 0;
}

static int testAVLTree() {
    AVLTree<int, string> avl;
    for (int i = 1; i <= 100; ++i) {
        avl.insert(i, "T" + to_string(i));
        CHECK(avl.isBalanced(), "AVL balanced on insert");
    }
    CHECK(avl.size() == 100, "AVL size 100");
    CHECK(avl.height() <= 8, "AVL height logarithmic");
    vector<pair<int, string> > rng = avl.rangeQuery(25, 30);
    CHECK(rng.size() == 6, "AVL rangeQuery inclusive count");
    CHECK(rng.front().first == 25 && rng.back().first == 30, "AVL rangeQuery bounds");
    for (int i = 1; i <= 50; ++i) {
        CHECK(avl.remove(i), "AVL remove existing");
        CHECK(avl.isBalanced(), "AVL balanced on remove");
    }
    CHECK(avl.size() == 50, "AVL size 50 after deletes");
    cout << "[PASS] AVLTree" << endl;
    return 0;
}

static int testInvertedIndex() {
    InvertedIndex idx;
    idx.addDocument(1, "CS286 Data Structures Assignment 2 Binary Trees");
    idx.addDocument(2, "CS110 Mobile Computing Quiz 3");
    idx.addDocument(3, "MA110 Calculus Presentation");
    idx.addDocument(4, "CS286L Data Structures Lab Project");

    vector<InvertedIndex::Result> r1 = idx.search("data structures");
    CHECK(r1.size() == 2, "BM25 finds both Data Structures docs");
    CHECK(r1[0].docId == 1 || r1[0].docId == 4, "BM25 top hit valid");

    // Typo tolerance ("calclus" -> "calculus")
    vector<InvertedIndex::Result> r2 = idx.search("calclus", true, 2);
    CHECK(r2.size() == 1 && r2[0].docId == 3 && r2[0].fuzzy, "Fuzzy search matches typo");

    // Prefix match
    vector<InvertedIndex::Result> r3 = idx.search("comp");
    CHECK(r3.size() == 1 && r3[0].docId == 2, "Prefix matches Computing");
    cout << "[PASS] InvertedIndex (BM25 + Fuzzy)" << endl;
    return 0;
}

static int testIndexedPQ() {
    IndexedPriorityQueue pq;
    pq.insertOrUpdate(1, 30.0);
    pq.insertOrUpdate(2, 80.0);
    pq.insertOrUpdate(3, 50.0);
    IndexedPriorityQueue::Item top;
    CHECK(pq.peekMax(top) && top.id == 2, "initial max is 2");
    pq.insertOrUpdate(1, 95.0);
    CHECK(pq.peekMax(top) && top.id == 1 && fabs(top.priority - 95.0) < 1e-6, "updateKey promotes 1");
    CHECK(pq.remove(2), "remove middle item");
    CHECK(!pq.contains(2), "removed item not contained");
    vector<IndexedPriorityQueue::Item> snap = pq.sortedSnapshot();
    CHECK(snap.size() == 2 && snap[0].id == 1 && snap[1].id == 3, "non-destructive snapshot ordered");
    CHECK(pq.size() == 2, "snapshot leaves heap intact");
    cout << "[PASS] IndexedPriorityQueue" << endl;
    return 0;
}

static int testStudyGraph() {
    StudyGraph g;
    g.addNode("CS101", 3.0);
    g.addNode("CS201", 4.0);
    g.addNode("CS301", 5.0);
    g.addNode("ENG101", 2.0);
    CHECK(g.addDependency("CS101", "CS201"), "add CS101->CS201");
    CHECK(g.addDependency("CS201", "CS301"), "add CS201->CS301");
    CHECK(!g.addDependency("CS301", "CS101"), "reject cycle CS301->CS101");
    CHECK(!g.addDependency("CS101", "CS101"), "reject self loop");

    bool hasCycle = true;
    vector<string> order = g.topologicalSort(hasCycle);
    CHECK(!hasCycle && order.size() == 4, "topo sort valid DAG");
    vector<string> prereqs = g.prerequisitesOf("CS301");
    CHECK(prereqs.size() == 2, "BFS finds both prereqs of CS301");

    StudyGraph::CriticalPathResult cpm = g.computeCriticalPath();
    CHECK(fabs(cpm.totalDuration - 12.0) < 1e-6, "CPM total duration = 3+4+5 = 12");
    CHECK(cpm.criticalPath.size() == 3 && cpm.criticalPath[0] == "CS101" && cpm.criticalPath[2] == "CS301", "CPM critical path exact");
    cout << "[PASS] StudyGraph (DAG + Topo + BFS + CPM)" << endl;
    return 0;
}

static int testAnalyticsAndHistory() {
    vector<TaskMetricInput> tasks;
    TaskMetricInput a; a.id = 1; a.courseID = "CS286"; a.title = "Proj"; a.deadline = "2026-12-26";
    a.daysLeft = 2; a.estimatedHours = 8; a.remainingHours = 8; a.difficulty = 3; a.creditHours = 3; a.completed = false;
    TaskMetricInput b; b.id = 2; b.courseID = "CS286"; b.title = "HW"; b.deadline = "2026-12-25";
    b.daysLeft = 1; b.estimatedHours = 4; b.remainingHours = 4; b.difficulty = 2; b.creditHours = 3; b.completed = false;
    TaskMetricInput c; c.id = 3; c.courseID = "MA110"; c.title = "Quiz"; c.deadline = "2026-12-20";
    c.daysLeft = -4; c.estimatedHours = 2; c.remainingHours = 0; c.difficulty = 1; c.creditHours = 3; c.completed = true;
    tasks.push_back(a); tasks.push_back(b); tasks.push_back(c);

    AnalyticsReport rep = computeAnalytics(tasks);
    CHECK(rep.totalTasks == 3 && rep.completedTasks == 1 && rep.pendingTasks == 2, "analytics counts");
    CHECK(rep.workloadSpikeAlert, "workload spike detected (12h in 3 days)");
    CHECK(!rep.recommendations.empty(), "recommendations generated");
    CHECK(predictOverdueRiskPct(a) > 70.0, "high risk task flagged");

    CommandHistory ch(3);
    CommandEntry e1; e1.action = "delete_task"; e1.targetId = 1; e1.summary = "del 1";
    CommandEntry e2; e2.action = "edit_task"; e2.targetId = 2; e2.summary = "edit 2";
    ch.push(e1); ch.push(e2);
    CommandEntry out;
    CHECK(ch.popUndo(out) && out.targetId == 2, "undo LIFO");
    CHECK(ch.canRedo() && ch.popRedo(out) && out.targetId == 2, "redo works");
    cout << "[PASS] AnalyticsEngine + CommandHistory" << endl;
    return 0;
}

static int testJsonLite() {
    // Substring trap: "title" contains literal "\"id\":999"
    string sample = "{\"title\":\"test \\\"id\\\":999 here\",\"id\":42,\"hours\":3.5,\"ok\":true,\"nested\":{\"a\":1},\"arr\":[1,2]}";
    JsonValue root;
    CHECK(parseJson(sample, root) && root.isObject(), "parse valid JSON object");
    CHECK(root.getInt("id") == 42, "ignores fake key inside string value");
    CHECK(root.getString("title") == "test \"id\":999 here", "unescapes quotes properly");
    CHECK(fabs(root.getNumber("hours") - 3.5) < 1e-6, "parses float");
    CHECK(root.getBool("ok") == true, "parses boolean");
    CHECK(root.get("arr") && root.get("arr")->asArray().size() == 2, "parses array");

    JsonValue bad;
    CHECK(!parseJson("{unterminated", bad), "rejects malformed JSON");
    cout << "[PASS] JsonLite (strict recursive-descent parser)" << endl;
    return 0;
}

static int testDoubleHashTable() {
    DoubleHashTable<int> ht(11, true);
    CHECK(!ht.insertOrUpdate("", 1), "DoubleHash rejects empty key");
    for (int i = 0; i < 300; ++i) {
        CHECK(ht.insertOrUpdate("ID-" + to_string(i), i), "DoubleHash insert new key");
    }
    CHECK(ht.size() == 300, "DoubleHash size 300 after rehashing");
    CHECK(ht.capacity() > 300, "DoubleHash grew capacity dynamically");
    CHECK(ht.loadFactor() <= 0.71, "DoubleHash load factor bounded");

    int v = -1;
    CHECK(ht.find("id-150", v) && v == 150, "DoubleHash case-insensitive lookup");
    CHECK(!ht.insertOrUpdate("ID-150", 777), "DoubleHash duplicate key updates");
    CHECK(ht.find("id-150", v) && v == 777, "DoubleHash updated value read");

    // Delete 150 entries to exercise tombstones + compaction
    for (int i = 0; i < 150; ++i) {
        CHECK(ht.erase("id-" + to_string(i)), "DoubleHash erase existing");
    }
    CHECK(!ht.erase("id-10"), "DoubleHash erase missing returns false");
    CHECK(ht.size() == 150, "DoubleHash size 150 after deletes");
    for (int i = 150; i < 300; ++i) {
        CHECK(ht.find("ID-" + to_string(i), v), "DoubleHash remaining keys reachable across tombstones");
    }
    cout << "[PASS] DoubleHashTable (prime cap, tombstones, rehash)" << endl;
    return 0;
}

static int testChainedHashTable() {
    ChainedHashTable<string> emails(11, true);
    CHECK(!emails.insertOrUpdate("", "x"), "ChainedHash rejects empty key");
    for (int i = 0; i < 250; ++i) {
        CHECK(emails.insertOrUpdate("User" + to_string(i) + "@uni.edu", "STU" + to_string(i)), "ChainedHash insert");
    }
    CHECK(emails.size() == 250, "ChainedHash size 250");
    CHECK(emails.loadFactor() <= 1.0, "ChainedHash load factor bounded by rehash");

    string out;
    CHECK(emails.find("user42@uni.edu", out) && out == "STU42", "ChainedHash case-insensitive email lookup");
    CHECK(!emails.insertOrUpdate("USER42@UNI.EDU", "STU42-NEW"), "ChainedHash duplicate update");
    CHECK(emails.find("user42@uni.edu", out) && out == "STU42-NEW", "ChainedHash updated value");
    CHECK(emails.erase("user42@uni.edu") && !emails.contains("user42@uni.edu"), "ChainedHash erase");
    CHECK(!emails.erase("user42@uni.edu"), "ChainedHash erase missing");
    CHECK(emails.size() == 249, "ChainedHash size decremented");
    cout << "[PASS] ChainedHashTable (separate chaining, rehash)" << endl;
    return 0;
}

static int testLRUCache() {
    LRUCache<string, int> cache(3);
    cache.put("CS101", 1);
    cache.put("CS201", 2);
    cache.put("MA110", 3);
    int v = 0;
    CHECK(cache.get("CS101", v) && v == 1, "LRU hit promotes CS101");
    cache.put("ENG101", 4); // should evict CS201 (least recently used)
    CHECK(!cache.contains("CS201"), "LRU evicted CS201");
    CHECK(cache.contains("CS101") && cache.contains("MA110") && cache.contains("ENG101"), "LRU kept MRU items");
    CHECK(cache.evictions() == 1 && cache.hits() == 1, "LRU metrics tracked");
    CHECK(!cache.get("MISSING", v) && cache.misses() == 1, "LRU miss counted");
    CHECK(cache.erase("MA110") && cache.size() == 2, "LRU erase works");
    cout << "[PASS] LRUCache (O(1) get/put/eviction)" << endl;
    return 0;
}

static int testSortUtils() {
    vector<int> emptyVec;
    mergeSort(emptyVec);
    heapSort(emptyVec);
    CHECK(emptyVec.empty(), "sort empty vector safe");

    struct TaskScore {
        int score;
        int order;
    };
    vector<TaskScore> items;
    items.push_back({50, 1});
    items.push_back({90, 2});
    items.push_back({50, 3});
    items.push_back({10, 4});
    items.push_back({90, 5});

    auto descScore = [](const TaskScore& a, const TaskScore& b) { return a.score > b.score; };
    mergeSort(items, descScore);
    CHECK(items[0].score == 90 && items[0].order == 2 && items[1].order == 5, "mergeSort stable on ties");
    CHECK(items[2].score == 50 && items[2].order == 1 && items[3].order == 3, "mergeSort preserves middle ties");

    vector<int> nums = {42, 7, 19, 3, 99, 15, 3, 88};
    heapSort(nums);
    for (size_t i = 1; i < nums.size(); ++i) {
        CHECK(nums[i - 1] <= nums[i], "heapSort ascending sorted");
    }

    vector<int> top3 = topK(nums, 3, [](int a, int b) { return a > b; });
    CHECK(top3.size() == 3 && top3[0] == 99 && top3[1] == 88 && top3[2] == 42, "topK returns exact top 3 desc");
    cout << "[PASS] SortUtils (stable mergeSort, heapSort, topK)" << endl;
    return 0;
}

static int testCuckooAndBloom() {
    CuckooHashTable<int> ck(17, true);
    CHECK(!ck.insertOrUpdate("", 1), "Cuckoo rejects empty key");
    for (int i = 0; i < 400; ++i) {
        CHECK(ck.insertOrUpdate("COURSE-" + to_string(i), i), "Cuckoo insert");
    }
    CHECK(ck.size() == 400, "Cuckoo size 400 after rehash/evictions");
    int v = -1;
    CHECK(ck.find("course-250", v) && v == 250, "Cuckoo worst-case O(1) lookup");
    CHECK(!ck.insertOrUpdate("COURSE-250", 999), "Cuckoo duplicate update");
    CHECK(ck.find("course-250", v) && v == 999, "Cuckoo updated value");
    CHECK(ck.erase("course-250") && !ck.contains("course-250"), "Cuckoo erase");
    CHECK(!ck.erase("course-250"), "Cuckoo erase missing");
    CHECK(ck.size() == 399, "Cuckoo size 399");

    BloomFilter bf(500, 0.01, true);
    for (int i = 0; i < 200; ++i) {
        bf.add("stu" + to_string(i) + "@uni.edu");
    }
    for (int i = 0; i < 200; ++i) {
        CHECK(bf.mightContain("STU" + to_string(i) + "@UNI.EDU"), "BloomFilter zero false negatives");
    }
    int fp = 0;
    for (int i = 500; i < 700; ++i) {
        if (bf.mightContain("stu" + to_string(i) + "@uni.edu")) ++fp;
    }
    CHECK(fp <= 15, "BloomFilter low false-positive rate");
    cout << "[PASS] CuckooHashTable + BloomFilter (fp=" << fp << "/200)" << endl;
    return 0;
}

static int testBKTree() {
    BKTree bk;
    CHECK(bk.insert("calculus"), "BKTree insert calculus");
    CHECK(bk.insert("algorithm"), "BKTree insert algorithm");
    CHECK(bk.insert("structures"), "BKTree insert structures");
    CHECK(bk.insert("database"), "BKTree insert database");
    CHECK(bk.insert("operating"), "BKTree insert operating");
    CHECK(!bk.insert("CALCULUS"), "BKTree rejects duplicate");
    CHECK(bk.size() == 5, "BKTree size 5");

    vector<BKTree::Match> m1 = bk.search("calclus", 2);
    CHECK(!m1.empty() && m1[0].term == "calculus" && m1[0].distance == 1, "BKTree matches typo calclus->calculus");
    vector<BKTree::Match> m2 = bk.search("algorthm", 2);
    CHECK(!m2.empty() && m2[0].term == "algorithm" && m2[0].distance == 1, "BKTree matches typo algorthm->algorithm");
    vector<BKTree::Match> m3 = bk.search("zzzzzz", 1);
    CHECK(m3.empty(), "BKTree returns empty for unrelated query");
    cout << "[PASS] BKTree (metric-space fuzzy typo search)" << endl;
    return 0;
}

static int testDisjointSetAndDijkstra() {
    DisjointSet dsu(6);
    CHECK(dsu.components() == 6, "DSU initial 6 components");
    CHECK(dsu.unite(0, 1) && dsu.unite(1, 2), "DSU unite study group A");
    CHECK(!dsu.unite(0, 2), "DSU already connected");
    CHECK(dsu.unite(3, 4), "DSU unite study group B");
    CHECK(dsu.connected(0, 2) && !dsu.connected(0, 3), "DSU connectivity accurate");
    CHECK(dsu.components() == 3, "DSU 3 components remain");

    map<string, vector<WeightedEdge> > adj;
    adj["CS101"].push_back(WeightedEdge("CS201", 6.0));
    adj["CS101"].push_back(WeightedEdge("CS150", 2.0));
    adj["CS150"].push_back(WeightedEdge("CS201", 3.0));
    adj["CS201"].push_back(WeightedEdge("CS301", 4.0));
    ShortestPathResult spRes = shortestStudyPath(adj, "CS101", "CS301");
    CHECK(spRes.reachable && fabs(spRes.totalHours - 9.0) < 1e-6, "Dijkstra finds 2+3+4=9h optimal path");
    CHECK(spRes.path.size() == 4 && spRes.path[1] == "CS150", "Dijkstra selects cheaper intermediate course");
    ShortestPathResult noPath = shortestStudyPath(adj, "CS301", "CS101");
    CHECK(!noPath.reachable, "Dijkstra detects unreachable target");
    cout << "[PASS] DisjointSet (Union-Find) + Dijkstra shortestStudyPath" << endl;
    return 0;
}

static void runBenchmarks() {
    const int N = 10000;
    RobinHoodHashTable<int> rh(31, true);
    DoubleHashTable<int> dh(31, true);
    ChainedHashTable<int> ch(31, true);
    CuckooHashTable<int> ck(31, true);

    vector<string> keys;
    keys.reserve(N);
    for (int i = 0; i < N; ++i) keys.push_back("stu_" + to_string(i));

    auto t0 = chrono::high_resolution_clock::now();
    for (int i = 0; i < N; ++i) rh.insertOrUpdate(keys[i], i);
    auto t1 = chrono::high_resolution_clock::now();
    for (int i = 0; i < N; ++i) dh.insertOrUpdate(keys[i], i);
    auto t2 = chrono::high_resolution_clock::now();
    for (int i = 0; i < N; ++i) ch.insertOrUpdate(keys[i], i);
    auto t3 = chrono::high_resolution_clock::now();
    for (int i = 0; i < N; ++i) ck.insertOrUpdate(keys[i], i);
    auto t4 = chrono::high_resolution_clock::now();

    auto ms = [](chrono::high_resolution_clock::time_point a, chrono::high_resolution_clock::time_point b) {
        return chrono::duration<double, milli>(b - a).count();
    };
    cout << "[BENCH] Insert " << N << " keys: "
         << "RobinHood=" << ms(t0, t1) << "ms, "
         << "DoubleHash=" << ms(t1, t2) << "ms, "
         << "ChainedHash=" << ms(t2, t3) << "ms, "
         << "Cuckoo=" << ms(t3, t4) << "ms" << endl;

    int sink = 0;
    auto l0 = chrono::high_resolution_clock::now();
    for (int i = 0; i < N; ++i) { int v = 0; if (ck.find(keys[i], v)) sink += v; }
    auto l1 = chrono::high_resolution_clock::now();
    cout << "[BENCH] Lookup " << N << " keys (Cuckoo 2-probe max): " << ms(l0, l1) << "ms" << (sink == -1 ? "!" : "") << endl;

    vector<int> data1(N), data2(N);
    for (int i = 0; i < N; ++i) {
        int val = (i * 7919) % 100000;
        data1[i] = val;
        data2[i] = val;
    }
    auto s0 = chrono::high_resolution_clock::now();
    mergeSort(data1);
    auto s1 = chrono::high_resolution_clock::now();
    heapSort(data2);
    auto s2 = chrono::high_resolution_clock::now();
    vector<int> tk = topK(data1, 20, [](int a, int b) { return a > b; });
    auto s3 = chrono::high_resolution_clock::now();
    (void)tk;
    cout << "[BENCH] Sort/Rank " << N << " ints: "
         << "mergeSort=" << ms(s0, s1) << "ms, "
         << "heapSort=" << ms(s1, s2) << "ms, "
         << "topK(20)=" << ms(s2, s3) << "ms" << endl;
}

int main() {
    int rc = 0;
    rc |= testHashTable();
    rc |= testDoubleHashTable();
    rc |= testChainedHashTable();
    rc |= testCuckooAndBloom();
    rc |= testBKTree();
    rc |= testDisjointSetAndDijkstra();
    rc |= testLRUCache();
    rc |= testSortUtils();
    rc |= testAVLTree();
    rc |= testInvertedIndex();
    rc |= testIndexedPQ();
    rc |= testStudyGraph();
    rc |= testAnalyticsAndHistory();
    rc |= testJsonLite();
    if (rc == 0) {
        runBenchmarks();
        cout << "\nALL " << g_passed << " CHECKS PASSED!" << endl;
    }
    return rc;
}
