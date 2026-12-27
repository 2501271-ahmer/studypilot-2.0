# StudyPilot 2.0 — C++ DSA Engine ↔ FastAPI Integration Interface

The C++ DSA engine under `GUI/core/` is **zero-dependency, header-only, RAII-safe standard C++11** and stays completely decoupled from permanent database storage (PostgreSQL / SQLite).

## Data Structure Inventory & Complexity

| Header | Structure | StudyPilot Use Case | Time (Avg / Worst) | Space |
|---|---|---|---|---|
| `AdvancedHashTable.h` | `sp::RobinHoodHashTable<V>` | Case-insensitive course/student lookup with bounded probe variance | O(1) / O(n) | O(cap) |
| `HashStrategies.h` | `sp::DoubleHashTable<V>` | Read-heavy Student ID / Course Code index with prime capacities & tombstones | O(1) / O(n) | O(cap) |
| `HashStrategies.h` | `sp::ChainedHashTable<V>` | Write/delete-heavy Email & Task ID index with dynamic rehashing (`λ ≤ 1.0`) | O(1) / O(n) | O(n + cap) |
| `AdvancedIndexing.h` | `sp::CuckooHashTable<V>` | Worst-case O(1) lookup (max 2 probes) for Student ID & Course Code | O(1) worst find/erase | O(cap) |
| `AdvancedIndexing.h` | `sp::BloomFilter` | Pre-check duplicate email/IDs with zero false negatives | O(k) | O(m bits) |
| `BKTree.h` | `sp::BKTree` | Metric-space Levenshtein fuzzy typo search & autocomplete | O(n^α) avg (sub-linear) | O(n) |
| `GraphAlgorithms.h` | `sp::DisjointSet`, `sp::shortestStudyPath` | Study group clustering (Union-Find) & Dijkstra optimal study-hours path | O(α(n)) / O((V+E) log V) | O(n) / O(V+E) |
| `AVLTree.h` | `sp::AVLTree<K, V>` | Ordered deadline window & score-band range queries | O(log n) insert/find/remove, O(log n + k) range | O(n) |
| `InvertedIndex.h` | `sp::InvertedIndex` | Academic keyword search with BM25 ranking + Levenshtein fuzzy fallback | O(terms · postings) | O(tokens) |
| `LRUCache.h` | `sp::LRUCache<K, V>` | Caching hot Student/Course lookups & recent search results with hit/miss metrics | O(1) avg get/put/erase | O(cap) |
| `SortUtils.h` | `sp::mergeSort`, `sp::heapSort`, `sp::topK` | Stable task ranking, in-place sorting, and Top-K urgent task selection | O(n log n) / O(n log k) | O(n) / O(1) / O(k) |
| `IndexedPriorityQueue.h` | `sp::IndexedPriorityQueue` | O(log n) priority updates for smart task queue | O(log n) push/update/pop | O(n) |
| `StudyGraph.h` | `sp::StudyGraph` | Prerequisite DAG, cycle detection, topological sort, critical path (CPM) | O(V + E) | O(V + E) |
| `CommandHistory.h` | `sp::CommandHistory` | Bounded undo/redo stack for task operations | O(1) push/undo/redo | O(max_depth) |

## FastAPI Integration Boundary

In serverless deployments (e.g., Vercel Python), `apps/api/app/services/dsa_bridge.py` provides pure-Python equivalents for scoring, overdue risk, Levenshtein fuzzy matching, and DAG topological sort / cycle detection.

For dedicated native/Docker hosts where a C++ compiler is available, expose `GUI/core/` as a stateless JSON worker or `pybind11` module matching these exact contracts:

- `score_task(dleft: int, rem_hours: float, diff: int, credits: int, profile: str) -> float`
- `overdue_risk_pct(dleft: int, rem_hours: float, diff: int, credits: int, completed: bool) -> float`
- `search_inverted_index(docs: list[dict], query: str, fuzzy: bool) -> list[dict]`
- `range_query_deadlines(tasks: list[dict], from_date: str, to_date: str) -> list[dict]`
- `topo_sort_and_cycle(nodes: list[str], edges: list[tuple[str, str]]) -> tuple[list[str], bool]`
