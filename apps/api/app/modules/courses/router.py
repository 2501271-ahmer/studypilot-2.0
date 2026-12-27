from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.security import get_current_user
from ...models.schema import Course, Task, User

router = APIRouter(prefix="/api/v1/courses", tags=["courses"])


class CourseCreate(BaseModel):
    code: str = Field(min_length=1, max_length=32)
    name: str = Field(min_length=1, max_length=160)
    credits: int = Field(ge=1, le=6, default=3)
    difficulty: int = Field(ge=1, le=3, default=2)


class CoursePatch(BaseModel):
    name: str = Field(default="", max_length=160)
    credits: int = Field(default=0, ge=0, le=6)
    difficulty: int = Field(default=0, ge=0, le=3)


@router.get("")
def list_courses(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Course).filter(Course.owner_id == user.id).order_by(Course.code).all()
    return [{"id": c.id, "code": c.code, "name": c.name, "credits": c.credits, "difficulty": c.difficulty} for c in rows]


@router.post("", status_code=status.HTTP_201_CREATED)
def create_course(req: CourseCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    code = req.code.strip().upper()
    dup = db.query(Course).filter(Course.owner_id == user.id, Course.code == code).first()
    if dup:
        raise HTTPException(409, "Course code already exists")
    c = Course(institution_id=user.institution_id, owner_id=user.id, code=code, name=req.name.strip(), credits=req.credits, difficulty=req.difficulty)
    db.add(c)
    db.commit()
    db.refresh(c)
    return {"id": c.id, "code": c.code, "name": c.name, "credits": c.credits, "difficulty": c.difficulty}


@router.patch("/{course_id}")
def update_course(course_id: int, req: CoursePatch, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = db.query(Course).filter(Course.id == course_id, Course.owner_id == user.id).first()
    if not c:
        raise HTTPException(404, "Course not found")
    if req.name.strip():
        c.name = req.name.strip()
    if 1 <= req.credits <= 6:
        c.credits = req.credits
    if 1 <= req.difficulty <= 3:
        c.difficulty = req.difficulty
    db.commit()
    db.refresh(c)
    return {"id": c.id, "code": c.code, "name": c.name, "credits": c.credits, "difficulty": c.difficulty}


@router.delete("/{course_id}")
def delete_course(course_id: int, force: bool = False, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    c = db.query(Course).filter(Course.id == course_id, Course.owner_id == user.id).first()
    if not c:
        raise HTTPException(404, "Course not found")
    linked = db.query(Task).filter(Task.course_id == c.id, Task.status != "deleted").count()
    if linked > 0 and not force:
        raise HTTPException(409, f"Course has {linked} active task(s). Pass force=true to override.")
    db.delete(c)
    db.commit()
    return {"ok": True}
