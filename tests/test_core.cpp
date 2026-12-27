#include <iostream>
#include <cassert>
#include <cmath>
#include <string>
#include <vector>

#include "AdvancedHashTable.h"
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

int main() {
    int rc = 0;
    rc |= testHashTable();
    rc |= testAVLTree();
    rc |= testInvertedIndex();
    rc |= testIndexedPQ();
    rc |= testStudyGraph();
    rc |= testAnalyticsAndHistory();
    rc |= testJsonLite();
    if (rc == 0) cout << "\nALL " << g_passed << " CHECKS PASSED!" << endl;
    return rc;
}
