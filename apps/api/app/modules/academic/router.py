from datetime import datetime
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.security import get_current_user, require_roles
from ...models.schema import (
    Assignment,
    AttendanceRecord,
    Course,
    Enrollment,
    GradeRecord,
    GroupMember,
    Notification,
    Recommendation,
    Semester,
    Skill,
    StudentSkill,
    StudyGroup,
    Submission,
    User,
)

router = APIRouter(prefix="/api/v1/academic", tags=["academic"])

GRADE_POINTS = {
    "A": 4.0, "A-": 3.7, "B+": 3.3, "B": 3.0, "B-": 2.7,
    "C+": 2.3, "C": 2.0, "D": 1.0, "F": 0.0,
}


# ---------- Semesters ----------
class SemesterCreate(BaseModel):
    name: str = Field(min_length=2, max_length=80)
    start_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    end_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")


@router.get("/semesters")
def list_semesters(
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rows = (
        db.query(Semester)
        .filter(Semester.institution_id == user.institution_id)
        .order_by(Semester.start_date.desc())
        .offset(offset)
        .limit(limit)
        .all()
    )
    return [{"id": s.id, "name": s.name, "start_date": s.start_date, "end_date": s.end_date, "is_active": s.is_active} for s in rows]


@router.post("/semesters", status_code=status.HTTP_201_CREATED)
def create_semester(
    req: SemesterCreate,
    user: User = Depends(require_roles("dept_admin", "inst_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    dup = db.query(Semester).filter(Semester.institution_id == user.institution_id, Semester.name == req.name.strip()).first()
    if dup:
        raise HTTPException(409, "Semester already exists")
    s = Semester(institution_id=user.institution_id, name=req.name.strip(), start_date=req.start_date, end_date=req.end_date)
    db.add(s)
    db.commit()
    db.refresh(s)
    return {"id": s.id, "name": s.name, "start_date": s.start_date, "end_date": s.end_date, "is_active": s.is_active}


# ---------- Enrollments ----------
class EnrollmentCreate(BaseModel):
    course_id: int
    student_id: Optional[int] = None
    semester_id: Optional[int] = None


@router.get("/enrollments")
def list_enrollments(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(Enrollment).filter(Enrollment.institution_id == user.institution_id)
    if user.role == "student":
        q = q.filter(Enrollment.student_id == user.id)
    rows = q.order_by(Enrollment.id.desc()).all()
    return [{"id": e.id, "student_id": e.student_id, "course_id": e.course_id, "semester_id": e.semester_id, "status": e.status} for e in rows]


@router.post("/enrollments", status_code=status.HTTP_201_CREATED)
def enroll(req: EnrollmentCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    target_student = req.student_id if (req.student_id and user.role != "student") else user.id
    course = db.query(Course).filter(Course.id == req.course_id, Course.institution_id == user.institution_id).first()
    if not course:
        raise HTTPException(404, "Course not found in institution")
    dup = db.query(Enrollment).filter(Enrollment.student_id == target_student, Enrollment.course_id == course.id).first()
    if dup:
        raise HTTPException(409, "Already enrolled")
    e = Enrollment(institution_id=user.institution_id, student_id=target_student, course_id=course.id, semester_id=req.semester_id)
    db.add(e)
    db.commit()
    db.refresh(e)
    return {"id": e.id, "student_id": e.student_id, "course_id": e.course_id, "status": e.status}


# ---------- Assignments & Submissions ----------
class AssignmentCreate(BaseModel):
    course_id: int
    title: str = Field(min_length=2, max_length=200)
    description: str = ""
    due_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    max_marks: float = Field(gt=0, le=1000, default=100.0)


class SubmissionCreate(BaseModel):
    assignment_id: int
    content: str = Field(min_length=1, max_length=10000)


class GradeSubmissionReq(BaseModel):
    marks: float = Field(ge=0, le=1000)
    feedback: str = ""


@router.get("/assignments")
def list_assignments(
    course_id: Optional[int] = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    q = db.query(Assignment).filter(Assignment.institution_id == user.institution_id)
    if course_id:
        q = q.filter(Assignment.course_id == course_id)
    rows = q.order_by(Assignment.due_date.asc()).offset(offset).limit(limit).all()
    return [
        {"id": a.id, "course_id": a.course_id, "title": a.title, "description": a.description, "due_date": a.due_date, "max_marks": a.max_marks}
        for a in rows
    ]


@router.post("/assignments", status_code=status.HTTP_201_CREATED)
def create_assignment(
    req: AssignmentCreate,
    user: User = Depends(require_roles("teacher", "dept_admin", "inst_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    course = db.query(Course).filter(Course.id == req.course_id, Course.institution_id == user.institution_id).first()
    if not course:
        raise HTTPException(404, "Course not found in institution")
    a = Assignment(
        institution_id=user.institution_id,
        course_id=course.id,
        created_by=user.id,
        title=req.title.strip(),
        description=req.description.strip(),
        due_date=req.due_date,
        max_marks=req.max_marks,
    )
    db.add(a)
    db.commit()
    db.refresh(a)
    return {"id": a.id, "course_id": a.course_id, "title": a.title, "due_date": a.due_date, "max_marks": a.max_marks}


@router.post("/submissions", status_code=status.HTTP_201_CREATED)
def submit_assignment(req: SubmissionCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    a = db.query(Assignment).filter(Assignment.id == req.assignment_id, Assignment.institution_id == user.institution_id).first()
    if not a:
        raise HTTPException(404, "Assignment not found")
    existing = db.query(Submission).filter(Submission.assignment_id == a.id, Submission.student_id == user.id).first()
    if existing:
        existing.content = req.content.strip()
        existing.submitted_at = datetime.utcnow()
        db.commit()
        return {"id": existing.id, "status": existing.status, "marks": existing.marks}
    sub = Submission(institution_id=user.institution_id, assignment_id=a.id, student_id=user.id, content=req.content.strip())
    db.add(sub)
    db.commit()
    db.refresh(sub)
    return {"id": sub.id, "status": sub.status, "marks": sub.marks}


@router.patch("/submissions/{submission_id}/grade")
def grade_submission(
    submission_id: int,
    req: GradeSubmissionReq,
    user: User = Depends(require_roles("teacher", "dept_admin", "inst_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    sub = db.query(Submission).filter(Submission.id == submission_id, Submission.institution_id == user.institution_id).first()
    if not sub:
        raise HTTPException(404, "Submission not found")
    sub.marks = req.marks
    sub.feedback = req.feedback.strip()
    sub.status = "graded"
    db.add(Notification(institution_id=user.institution_id, user_id=sub.student_id, title="Assignment Graded", body=f"Marks: {req.marks}. {req.feedback.strip()}"))
    db.commit()
    return {"id": sub.id, "marks": sub.marks, "status": sub.status}


# ---------- Attendance ----------
class AttendanceCreate(BaseModel):
    course_id: int
    student_id: Optional[int] = None
    session_date: str = Field(pattern=r"^\d{4}-\d{2}-\d{2}$")
    status: str = Field(pattern=r"^(present|absent|late)$")


@router.get("/attendance")
def list_attendance(course_id: Optional[int] = None, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(AttendanceRecord).filter(AttendanceRecord.institution_id == user.institution_id)
    if user.role == "student":
        q = q.filter(AttendanceRecord.student_id == user.id)
    if course_id:
        q = q.filter(AttendanceRecord.course_id == course_id)
    rows = q.order_by(AttendanceRecord.session_date.desc()).all()
    return [{"id": r.id, "course_id": r.course_id, "student_id": r.student_id, "session_date": r.session_date, "status": r.status} for r in rows]


@router.post("/attendance", status_code=status.HTTP_201_CREATED)
def mark_attendance(req: AttendanceCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    target_student = req.student_id if (req.student_id and user.role != "student") else user.id
    course = db.query(Course).filter(Course.id == req.course_id, Course.institution_id == user.institution_id).first()
    if not course:
        raise HTTPException(404, "Course not found")
    rec = db.query(AttendanceRecord).filter(
        AttendanceRecord.course_id == course.id,
        AttendanceRecord.student_id == target_student,
        AttendanceRecord.session_date == req.session_date,
    ).first()
    if rec:
        rec.status = req.status
        db.commit()
        return {"id": rec.id, "status": rec.status}
    rec = AttendanceRecord(
        institution_id=user.institution_id,
        course_id=course.id,
        student_id=target_student,
        session_date=req.session_date,
        status=req.status,
        marked_by=user.id,
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "status": rec.status}


# ---------- Grades ----------
class GradeCreate(BaseModel):
    course_id: int
    student_id: Optional[int] = None
    letter_grade: str
    remarks: str = ""


@router.get("/grades")
def list_grades(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    q = db.query(GradeRecord).filter(GradeRecord.institution_id == user.institution_id)
    if user.role == "student":
        q = q.filter(GradeRecord.student_id == user.id)
    rows = q.all()
    return [{"id": g.id, "course_id": g.course_id, "student_id": g.student_id, "letter_grade": g.letter_grade, "grade_points": g.grade_points} for g in rows]


@router.post("/grades", status_code=status.HTTP_201_CREATED)
def upsert_grade(req: GradeCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    lg = req.letter_grade.strip().upper()
    if lg not in GRADE_POINTS:
        raise HTTPException(400, f"Invalid grade. Use one of: {', '.join(GRADE_POINTS.keys())}")
    target_student = req.student_id if (req.student_id and user.role != "student") else user.id
    course = db.query(Course).filter(Course.id == req.course_id, Course.institution_id == user.institution_id).first()
    if not course:
        raise HTTPException(404, "Course not found")
    rec = db.query(GradeRecord).filter(GradeRecord.course_id == course.id, GradeRecord.student_id == target_student).first()
    if rec:
        rec.letter_grade = lg
        rec.grade_points = GRADE_POINTS[lg]
        rec.remarks = req.remarks.strip()
        rec.updated_at = datetime.utcnow()
        db.commit()
        return {"id": rec.id, "letter_grade": rec.letter_grade, "grade_points": rec.grade_points}
    rec = GradeRecord(
        institution_id=user.institution_id,
        course_id=course.id,
        student_id=target_student,
        letter_grade=lg,
        grade_points=GRADE_POINTS[lg],
        remarks=req.remarks.strip(),
    )
    db.add(rec)
    db.commit()
    db.refresh(rec)
    return {"id": rec.id, "letter_grade": rec.letter_grade, "grade_points": rec.grade_points}


# ---------- Skills ----------
class SkillAddReq(BaseModel):
    name: str = Field(min_length=1, max_length=100)
    category: str = "general"
    level: int = Field(ge=1, le=5, default=3)


@router.get("/skills")
def list_my_skills(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(StudentSkill, Skill)
        .join(Skill, StudentSkill.skill_id == Skill.id)
        .filter(StudentSkill.student_id == user.id)
        .all()
    )
    return [{"id": sk.id, "name": sk.name, "category": sk.category, "level": ss.level} for ss, sk in rows]


@router.post("/skills", status_code=status.HTTP_201_CREATED)
def add_my_skill(req: SkillAddReq, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    name = req.name.strip()
    sk = db.query(Skill).filter(Skill.institution_id == user.institution_id, Skill.name == name).first()
    if not sk:
        sk = Skill(institution_id=user.institution_id, name=name, category=req.category.strip())
        db.add(sk)
        db.flush()
    link = db.query(StudentSkill).filter(StudentSkill.student_id == user.id, StudentSkill.skill_id == sk.id).first()
    if link:
        link.level = req.level
    else:
        db.add(StudentSkill(institution_id=user.institution_id, student_id=user.id, skill_id=sk.id, level=req.level))
    db.commit()
    return {"id": sk.id, "name": sk.name, "level": req.level}


# ---------- Study Groups ----------
class GroupCreateReq(BaseModel):
    name: str = Field(min_length=2, max_length=140)
    course_id: Optional[int] = None


@router.get("/study-groups")
def list_groups(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(StudyGroup).filter(StudyGroup.institution_id == user.institution_id).order_by(StudyGroup.id.desc()).all()
    return [{"id": g.id, "name": g.name, "course_id": g.course_id, "created_by": g.created_by} for g in rows]


@router.post("/study-groups", status_code=status.HTTP_201_CREATED)
def create_group(req: GroupCreateReq, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    g = StudyGroup(institution_id=user.institution_id, course_id=req.course_id, name=req.name.strip(), created_by=user.id)
    db.add(g)
    db.flush()
    db.add(GroupMember(group_id=g.id, user_id=user.id, role="owner"))
    db.commit()
    db.refresh(g)
    return {"id": g.id, "name": g.name, "course_id": g.course_id}


# ---------- Notifications & Recommendations ----------
@router.get("/notifications")
def list_notifications(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Notification)
        .filter(Notification.user_id == user.id, Notification.institution_id == user.institution_id)
        .order_by(Notification.id.desc())
        .limit(50)
        .all()
    )
    return [{"id": n.id, "title": n.title, "body": n.body, "is_read": n.is_read, "created_at": str(n.created_at)} for n in rows]


@router.get("/recommendations")
def list_recommendations(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = (
        db.query(Recommendation)
        .filter(Recommendation.user_id == user.id, Recommendation.is_dismissed == False)
        .order_by(Recommendation.id.desc())
        .all()
    )
    return [{"id": r.id, "category": r.category, "message": r.message} for r in rows]
