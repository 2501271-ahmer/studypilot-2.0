from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.security import get_current_user, require_roles
from ...models.schema import Announcement, AuditLog, Course, Department, Task, User, VALID_ROLES

router = APIRouter(prefix="/api/v1/institution", tags=["institution"])


class DeptCreate(BaseModel):
    name: str = Field(min_length=2, max_length=120)


class RoleUpdate(BaseModel):
    role: str


@router.get("/stats")
def institution_stats(
    user: User = Depends(require_roles("teacher", "dept_admin", "inst_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    tid = user.institution_id
    users_q = db.query(User)
    courses_q = db.query(Course)
    tasks_q = db.query(Task).filter(Task.status != "deleted")
    if user.role != "super_admin":
        users_q = users_q.filter(User.institution_id == tid)
        courses_q = courses_q.filter(Course.institution_id == tid)
        tasks_q = tasks_q.filter(Task.institution_id == tid)
    total_tasks = tasks_q.count()
    done_tasks = tasks_q.filter(Task.status.in_(("completed", "completed_late"))).count()
    return {
        "institution_id": tid,
        "users": users_q.count(),
        "courses": courses_q.count(),
        "tasks_total": total_tasks,
        "tasks_completed": done_tasks,
    }


@router.get("/departments")
def list_departments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Department).filter(Department.institution_id == user.institution_id).order_by(Department.name).all()
    return [{"id": d.id, "name": d.name} for d in rows]


@router.post("/departments", status_code=status.HTTP_201_CREATED)
def create_department(
    req: DeptCreate,
    user: User = Depends(require_roles("dept_admin", "inst_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    dup = db.query(Department).filter(Department.institution_id == user.institution_id, Department.name == req.name.strip()).first()
    if dup:
        raise HTTPException(409, "Department already exists")
    d = Department(institution_id=user.institution_id, name=req.name.strip())
    db.add(d)
    db.commit()
    db.refresh(d)
    return {"id": d.id, "name": d.name}


@router.get("/users")
def list_users(
    user: User = Depends(require_roles("dept_admin", "inst_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    q = db.query(User)
    if user.role != "super_admin":
        q = q.filter(User.institution_id == user.institution_id)
    rows = q.order_by(User.id).all()
    return [{"id": u.id, "name": u.name, "username": u.username, "email": u.email, "role": u.role, "is_active": u.is_active} for u in rows]


@router.patch("/users/{target_id}/role")
def set_user_role(
    target_id: int,
    req: RoleUpdate,
    user: User = Depends(require_roles("inst_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    if req.role not in VALID_ROLES:
        raise HTTPException(400, f"Invalid role. Must be one of: {', '.join(VALID_ROLES)}")
    target = db.query(User).filter(User.id == target_id).first()
    if not target or (user.role != "super_admin" and target.institution_id != user.institution_id):
        raise HTTPException(404, "User not found")
    old = target.role
    target.role = req.role
    db.add(AuditLog(institution_id=user.institution_id, actor_id=user.id, action="role_changed", target_type="user", target_id=str(target.id), details=f"{old}->{req.role}"))
    db.commit()
    return {"ok": True, "user_id": target.id, "role": target.role}


@router.get("/audit-logs")
def list_audit_logs(
    limit: int = 50,
    user: User = Depends(require_roles("dept_admin", "inst_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    q = db.query(AuditLog)
    if user.role != "super_admin":
        q = q.filter(AuditLog.institution_id == user.institution_id)
    rows = q.order_by(AuditLog.id.desc()).limit(max(1, min(200, limit))).all()
    return [
        {"id": a.id, "actor_id": a.actor_id, "action": a.action, "target_type": a.target_type, "target_id": a.target_id, "details": a.details, "created_at": str(a.created_at)}
        for a in rows
    ]


class AnnouncementCreate(BaseModel):
    title: str = Field(min_length=2, max_length=160)
    body: str = Field(min_length=2, max_length=2000)
    target_user_id: int = 0


@router.get("/announcements")
def list_announcements(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Announcement)
        .filter(
            Announcement.institution_id == user.institution_id,
            (Announcement.target_user_id == None) | (Announcement.target_user_id == user.id) | (Announcement.author_id == user.id),
        )
        .order_by(Announcement.id.desc())
        .limit(50)
        .all()
    )
    return [
        {"id": a.id, "title": a.title, "body": a.body, "target_user_id": a.target_user_id, "created_at": str(a.created_at)}
        for a in rows
    ]


@router.post("/announcements", status_code=status.HTTP_201_CREATED)
def create_announcement(
    req: AnnouncementCreate,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    a = Announcement(
        institution_id=user.institution_id,
        author_id=user.id,
        target_user_id=req.target_user_id if req.target_user_id > 0 else None,
        title=req.title.strip(),
        body=req.body.strip(),
    )
    db.add(a)
    db.add(AuditLog(institution_id=user.institution_id, actor_id=user.id, action="announcement_posted", target_type="announcement", target_id="0", details=req.title.strip()))
    db.commit()
    db.refresh(a)
    return {"id": a.id, "title": a.title, "body": a.body, "created_at": str(a.created_at)}
