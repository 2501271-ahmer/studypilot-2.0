import json
from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.security import get_current_user
from ...models.schema import CommandHistory, Course, Task, User
from ...services.dsa_bridge import days_left, overdue_risk_pct, score_task

router = APIRouter(prefix="/api/v1/tasks", tags=["tasks"])


class TaskCreate(BaseModel):
    course_code: str
    title: str = Field(min_length=1, max_length=200)
    deadline: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    estimated_hours: float = Field(gt=0, le=1000)
    difficulty: int = Field(ge=1, le=3, default=2)


class TaskPatch(BaseModel):
    title: Optional[str] = Field(default=None, min_length=1, max_length=200)
    deadline: Optional[str] = Field(default=None, pattern=r"^\d{4}-\d{2}-\d{2}$")
    estimated_hours: Optional[float] = Field(default=None, gt=0, le=1000)
    remaining_hours: Optional[float] = Field(default=None, ge=0, le=1000)
    difficulty: Optional[int] = Field(default=None, ge=1, le=3)


def _ser(t: Task, profile: str = "classic") -> dict:
    dl = days_left(t.deadline)
    done = t.status in ("completed", "completed_late")
    return {
        "id": t.id,
        "course_code": t.course_code,
        "title": t.title,
        "deadline": t.deadline,
        "days_left": dl,
        "estimated_hours": t.estimated_hours,
        "remaining_hours": t.remaining_hours,
        "difficulty": t.difficulty,
        "credit_hours": t.credit_hours,
        "status": t.status,
        "score": 0.0 if done else score_task(dl, t.remaining_hours, t.difficulty, t.credit_hours, profile),
        "overdue_risk_pct": overdue_risk_pct(dl, t.remaining_hours, t.difficulty, t.credit_hours, done),
    }


@router.get("")
def list_tasks(profile: str = "classic", user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Task).filter(Task.owner_id == user.id, Task.status != "deleted").all()
    items = [_ser(t, profile) for t in rows]
    items.sort(key=lambda x: (x["status"] != "pending", -x["score"], x["id"]))
    return items


@router.post("", status_code=status.HTTP_201_CREATED)
def create_task(req: TaskCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    course = db.query(Course).filter(Course.owner_id == user.id, Course.code == req.course_code.strip().upper()).first()
    if not course:
        raise HTTPException(404, "Course not found")
    t = Task(
        institution_id=user.institution_id,
        owner_id=user.id,
        course_id=course.id,
        course_code=course.code,
        title=req.title.strip(),
        deadline=req.deadline,
        estimated_hours=req.estimated_hours,
        remaining_hours=req.estimated_hours,
        difficulty=req.difficulty,
        credit_hours=course.credits,
    )
    db.add(t)
    db.commit()
    db.refresh(t)
    return _ser(t)


@router.patch("/{task_id}")
def edit_task(task_id: int, req: TaskPatch, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.query(Task).filter(Task.id == task_id, Task.owner_id == user.id, Task.status != "deleted").first()
    if not t:
        raise HTTPException(404, "Task not found")
    before = {"title": t.title, "deadline": t.deadline, "estimated_hours": t.estimated_hours, "remaining_hours": t.remaining_hours, "difficulty": t.difficulty}
    if req.title is not None:
        t.title = req.title.strip()
    if req.deadline is not None:
        t.deadline = req.deadline
    if req.estimated_hours is not None:
        t.estimated_hours = req.estimated_hours
        if t.remaining_hours > t.estimated_hours:
            t.remaining_hours = t.estimated_hours
    if req.remaining_hours is not None:
        t.remaining_hours = min(t.estimated_hours, max(0.0, req.remaining_hours))
    if req.difficulty is not None:
        t.difficulty = req.difficulty
    db.add(CommandHistory(user_id=user.id, action="edit_task", entity_id=t.id, before_json=json.dumps(before)))
    db.commit()
    db.refresh(t)
    return _ser(t)


@router.post("/{task_id}/complete")
def complete_task(task_id: int, allow_late: bool = True, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.query(Task).filter(Task.id == task_id, Task.owner_id == user.id, Task.status != "deleted").first()
    if not t:
        raise HTTPException(404, "Task not found")
    dl = days_left(t.deadline)
    if dl < 0 and not allow_late:
        raise HTTPException(400, "Task is overdue")
    t.status = "completed_late" if dl < 0 else "completed"
    t.remaining_hours = 0.0
    t.completed_at = datetime.utcnow()
    db.commit()
    return _ser(t)


@router.delete("/{task_id}")
def delete_task(task_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    t = db.query(Task).filter(Task.id == task_id, Task.owner_id == user.id, Task.status != "deleted").first()
    if not t:
        raise HTTPException(404, "Task not found")
    t.status = "deleted"
    db.add(CommandHistory(user_id=user.id, action="delete_task", entity_id=t.id, before_json=json.dumps({"status": "pending"})))
    db.commit()
    return {"ok": True}


@router.post("/undo")
def undo_last(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cmd = (
        db.query(CommandHistory)
        .filter(CommandHistory.user_id == user.id, CommandHistory.is_undone == False)
        .order_by(CommandHistory.id.desc())
        .first()
    )
    if not cmd:
        raise HTTPException(404, "Nothing to undo")
    t = db.query(Task).filter(Task.id == cmd.entity_id, Task.owner_id == user.id).first()
    if t and cmd.action == "delete_task":
        t.status = "pending"
    elif t and cmd.action == "edit_task" and cmd.before_json:
        b = json.loads(cmd.before_json)
        for k, v in b.items():
            setattr(t, k, v)
    cmd.is_undone = True
    db.commit()
    return {"ok": True, "undone_action": cmd.action, "task_id": cmd.entity_id}


@router.post("/redo")
def redo_last(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    cmd = (
        db.query(CommandHistory)
        .filter(CommandHistory.user_id == user.id, CommandHistory.is_undone == True)
        .order_by(CommandHistory.id.asc())
        .first()
    )
    if not cmd:
        raise HTTPException(404, "Nothing to redo")
    t = db.query(Task).filter(Task.id == cmd.entity_id, Task.owner_id == user.id).first()
    if t and cmd.action == "delete_task":
        t.status = "deleted"
    cmd.is_undone = False
    db.commit()
    return {"ok": True, "redone_action": cmd.action, "task_id": cmd.entity_id}
