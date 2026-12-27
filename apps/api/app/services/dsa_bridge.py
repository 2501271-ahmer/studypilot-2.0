import math
from datetime import date, datetime
from typing import Dict, List, Optional, Tuple


PROFILES = {
    "classic": (0.85, 0.05, 0.05, 0.05),
    "deadline_rush": (0.90, 0.03, 0.04, 0.03),
    "workload_balance": (0.50, 0.25, 0.15, 0.10),
    "exam_prep": (0.45, 0.15, 0.25, 0.15),
}


def days_left(deadline_str: str) -> int:
    try:
        d = datetime.strptime(deadline_str, "%Y-%m-%d").date()
        return (d - date.today()).days
    except Exception:
        return -9999


def score_task(dleft: int, rem_hours: float, diff: int, credits: int, profile: str = "classic") -> float:
    wu, ww, wd, wc = PROFILES.get(profile, PROFILES["classic"])
    if dleft == -9999:
        urgency = 0.0
    elif dleft < 0:
        urgency = 100.0
    elif dleft == 0:
        urgency = 75.0
    else:
        urgency = 75.0 / (1.0 + dleft / 3.0)
    hrs = max(0.0, rem_hours)
    workload = 100.0 * hrs / (hrs + 5.0)
    diff_s = (max(1, min(3, diff)) - 1) * 50.0
    cred_s = (max(1, min(3, credits)) - 1) * 50.0
    return round(urgency * wu + workload * ww + diff_s * wd + cred_s * wc, 2)


def overdue_risk_pct(dleft: int, rem_hours: float, diff: int, credits: int, completed: bool) -> float:
    if completed:
        return 0.0
    if dleft != -9999 and dleft < 0:
        return 100.0
    eff = 7.0 if dleft == -9999 else max(0.25, float(dleft))
    z = -1.8 + 0.85 * (rem_hours / eff) + 0.55 * (diff - 1) + 0.25 * (credits - 1)
    if dleft == 0:
        z += 1.4
    elif dleft <= 2:
        z += 0.8
    return round(max(0.0, min(100.0, 100.0 / (1.0 + math.exp(-z)))), 1)


def levenshtein(a: str, b: str) -> int:
    if len(a) < len(b):
        a, b = b, a
    prev = list(range(len(b) + 1))
    for i, ca in enumerate(a, 1):
        curr = [i]
        for j, cb in enumerate(b, 1):
            curr.append(min(prev[j] + 1, curr[j - 1] + 1, prev[j - 1] + (ca != cb)))
        prev = curr
    return prev[-1]


def topo_sort_and_cycle(nodes: List[str], edges: List[Tuple[str, str]]) -> Tuple[List[str], bool]:
    indeg: Dict[str, int] = {n: 0 for n in nodes}
    adj: Dict[str, List[str]] = {n: [] for n in nodes}
    for u, v in edges:
        if u in adj and v in indeg:
            adj[u].append(v)
            indeg[v] += 1
    ready = sorted([n for n, d in indeg.items() if d == 0])
    order = []
    while ready:
        u = ready.pop(0)
        order.append(u)
        for v in adj[u]:
            indeg[v] -= 1
            if indeg[v] == 0:
                ready.append(v)
                ready.sort()
    return order, len(order) != len(nodes)
