from typing import List
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.security import get_current_user
from ...models.schema import Course, CoursePrerequisite, Task, User
from ...services.dsa_bridge import (
    days_left,
    levenshtein,
    overdue_risk_pct,
    score_task,
    topo_sort_and_cycle,
)

router = APIRouter(prefix="/api/v1", tags=["intelligence"])


class PrereqReq(BaseModel):
    prereq_code: str
    course_code: str


@router.get("/search")
def search_tasks(q: str, fuzzy: bool = True, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    qt = q.strip().lower().split()
    rows = db.query(Task).filter(Task.owner_id == user.id, Task.status != "deleted").all()
    hits = []
    for t in rows:
        words = (t.course_code + " " + t.title).lower().split()
        score = 0.0
        used_fuzzy = False
        for token in qt:
            for w in words:
                if w == token:
                    score += 2.0
                elif w.startswith(token):
                    score += 1.4
                elif fuzzy and len(token) >= 3 and levenshtein(token, w) <= 2:
                    score += 0.7
                    used_fuzzy = True
        if score > 0:
            hits.append({"id": t.id, "title": t.title, "course_code": t.course_code, "relevance": round(score, 2), "fuzzy": used_fuzzy})
    hits.sort(key=lambda x: (-x["relevance"], x["id"]))
    return {"engine": "hybrid_bm25_fuzzy", "results": hits}


@router.get("/analytics")
def analytics(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Task).filter(Task.owner_id == user.id, Task.status != "deleted").all()
    total = len(rows)
    done = sum(1 for t in rows if t.status in ("completed", "completed_late"))
    overdue = sum(1 for t in rows if t.status == "pending" and days_left(t.deadline) < 0)
    hrs_next_3d = sum(t.remaining_hours for t in rows if t.status == "pending" and 0 <= days_left(t.deadline) <= 3)
    spike = hrs_next_3d >= 10.0
    comp_pct = round(100.0 * done / total, 1) if total else 0.0
    health = max(0.0, min(100.0, 100.0 - overdue * 12.0 - (10.0 if spike else 0.0) + (comp_pct - 50.0) * 0.2))
    risks = sorted(
        [
            {"id": t.id, "title": t.title, "risk_pct": overdue_risk_pct(days_left(t.deadline), t.remaining_hours, t.difficulty, t.credit_hours, False)}
            for t in rows
            if t.status == "pending"
        ],
        key=lambda x: -x["risk_pct"],
    )
    return {
        "total_tasks": total,
        "completed_tasks": done,
        "pending_tasks": total - done,
        "overdue_tasks": overdue,
        "hours_next_3d": round(hrs_next_3d, 1),
        "completion_rate_pct": comp_pct,
        "workload_spike_alert": spike,
        "health_score": round(health, 1),
        "top_risks": risks[:5],
    }


@router.get("/graph")
def get_graph(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    courses = db.query(Course).filter(Course.owner_id == user.id).all()
    by_id = {c.id: c.code for c in courses}
    edges_rows = db.query(CoursePrerequisite).filter(CoursePrerequisite.course_id.in_(by_id.keys())).all() if by_id else []
    edges = [(by_id[e.prereq_course_id], by_id[e.course_id]) for e in edges_rows if e.prereq_course_id in by_id and e.course_id in by_id]
    order, has_cycle = topo_sort_and_cycle(list(by_id.values()), edges)
    return {"nodes": sorted(by_id.values()), "edges": [{"prereq": u, "course": v} for u, v in edges], "topological_order": order, "has_cycle": has_cycle}


@router.post("/graph/prereq")
def add_prereq(req: PrereqReq, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Course).filter(Course.owner_id == user.id, Course.code == req.prereq_code.strip().upper()).first()
    c = db.query(Course).filter(Course.owner_id == user.id, Course.code == req.course_code.strip().upper()).first()
    if not p or not c:
        raise HTTPException(404, "Both courses must exist")
    if p.id == c.id:
        raise HTTPException(400, "Self-prerequisite is not allowed")
    all_courses = db.query(Course).filter(Course.owner_id == user.id).all()
    by_id = {x.id: x.code for x in all_courses}
    existing = db.query(CoursePrerequisite).filter(CoursePrerequisite.course_id.in_(by_id.keys())).all()
    edges = [(by_id[e.prereq_course_id], by_id[e.course_id]) for e in existing if e.prereq_course_id in by_id and e.course_id in by_id]
    if (p.code, c.code) in edges:
        return {"ok": True, "prereq": p.code, "course": c.code}
    edges.append((p.code, c.code))
    _, has_cycle = topo_sort_and_cycle(list(by_id.values()), edges)
    if has_cycle:
        raise HTTPException(409, "Adding this prerequisite creates a cycle")
    db.add(CoursePrerequisite(prereq_course_id=p.id, course_id=c.id))
    db.commit()
    return {"ok": True, "prereq": p.code, "course": c.code}


@router.delete("/graph/prereq")
def remove_prereq(prereq_code: str, course_code: str, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    p = db.query(Course).filter(Course.owner_id == user.id, Course.code == prereq_code.strip().upper()).first()
    c = db.query(Course).filter(Course.owner_id == user.id, Course.code == course_code.strip().upper()).first()
    if not p or not c:
        raise HTTPException(404, "Course not found")
    edge = db.query(CoursePrerequisite).filter(CoursePrerequisite.prereq_course_id == p.id, CoursePrerequisite.course_id == c.id).first()
    if not edge:
        raise HTTPException(404, "Prerequisite edge not found")
    db.delete(edge)
    db.commit()
    return {"ok": True}


@router.get("/range")
def range_query(
    from_date: str = "",
    to_date: str = "",
    min_score: float = 0.0,
    max_score: float = 100.0,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = db.query(Task).filter(Task.owner_id == user.id, Task.status != "deleted").all()
    if from_date or to_date:
        lo = from_date or "2000-01-01"
        hi = to_date or "2100-12-31"
        matched = [t for t in rows if lo <= t.deadline <= hi]
        matched.sort(key=lambda t: (t.deadline, t.id))
        return {
            "mode": "deadline",
            "results": [
                {"id": t.id, "title": t.title, "course_code": t.course_code, "deadline": t.deadline, "status": t.status}
                for t in matched
            ],
        }
    matched = []
    for t in rows:
        if t.status != "pending":
            continue
        sc = score_task(days_left(t.deadline), t.remaining_hours, t.difficulty, t.credit_hours)
        if min_score <= sc <= max_score:
            matched.append({"id": t.id, "title": t.title, "course_code": t.course_code, "deadline": t.deadline, "score": sc})
    matched.sort(key=lambda x: (-x["score"], x["id"]))
    return {"mode": "score", "results": matched}


@router.get("/plan")
def smart_plan(profile: str = "classic", user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Task).filter(Task.owner_id == user.id, Task.status == "pending").all()
    ranked = []
    for t in rows:
        dl = days_left(t.deadline)
        ranked.append({
            "id": t.id,
            "title": t.title,
            "course_code": t.course_code,
            "deadline": t.deadline,
            "days_left": dl,
            "remaining_hours": t.remaining_hours,
            "score": score_task(dl, t.remaining_hours, t.difficulty, t.credit_hours, profile),
            "overdue_risk_pct": overdue_risk_pct(dl, t.remaining_hours, t.difficulty, t.credit_hours, False),
        })
    ranked.sort(key=lambda x: (-x["score"], x["id"]))
    courses = db.query(Course).filter(Course.owner_id == user.id).all()
    by_id = {c.id: c.code for c in courses}
    edges_rows = db.query(CoursePrerequisite).filter(CoursePrerequisite.course_id.in_(by_id.keys())).all() if by_id else []
    edges = [(by_id[e.prereq_course_id], by_id[e.course_id]) for e in edges_rows if e.prereq_course_id in by_id and e.course_id in by_id]
    order, _ = topo_sort_and_cycle(list(by_id.values()), edges)
    return {"profile": profile, "tasks": ranked, "course_order": order}
