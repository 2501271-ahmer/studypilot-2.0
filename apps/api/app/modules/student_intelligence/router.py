from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.security import assert_same_institution, get_current_user, require_roles
from ...models.schema import AuditLog, User
from ...services.student_intelligence import (
    build_support_priority_queue,
    compute_student_intelligence,
    render_report_csv,
)

router = APIRouter(prefix="/api/v1/student-intelligence", tags=["student-intelligence"])


@router.get("/me")
def my_intelligence_report(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    return compute_student_intelligence(db, user)


@router.get("/me/report.csv")
def download_my_report_csv(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    report = compute_student_intelligence(db, user)
    csv_text = render_report_csv(report)
    db.add(
        AuditLog(
            institution_id=user.institution_id,
            actor_id=user.id,
            action="intelligence_report_downloaded",
            target_type="user",
            target_id=str(user.id),
            details="format=csv",
        )
    )
    db.commit()
    return Response(
        content=csv_text,
        media_type="text/csv; charset=utf-8",
        headers={"Content-Disposition": f'attachment; filename="studypilot_report_{user.username}.csv"'},
    )


@router.get("/me/report.json")
def download_my_report_json(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    report = compute_student_intelligence(db, user)
    db.add(
        AuditLog(
            institution_id=user.institution_id,
            actor_id=user.id,
            action="intelligence_report_downloaded",
            target_type="user",
            target_id=str(user.id),
            details="format=json",
        )
    )
    db.commit()
    import json
    return Response(
        content=json.dumps(report, indent=2),
        media_type="application/json",
        headers={"Content-Disposition": f'attachment; filename="studypilot_report_{user.username}.json"'},
    )


@router.get("/students/{student_id}")
def student_intelligence_by_id(
    student_id: int,
    actor: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if actor.role == "student" and actor.id != student_id:
        raise HTTPException(403, "Students can only view their own academic intelligence report")
    target = db.query(User).filter(User.id == student_id).first()
    if not target:
        raise HTTPException(404, "Student not found")
    assert_same_institution(actor, target.institution_id)
    return compute_student_intelligence(db, target)


@router.get("/support-queue")
def support_priority_queue(
    actor: User = Depends(require_roles("teacher", "dept_admin", "inst_admin", "super_admin")),
    db: Session = Depends(get_db),
):
    q = db.query(User).filter(User.role == "student", User.is_active == True)
    if actor.role != "super_admin":
        q = q.filter(User.institution_id == actor.institution_id)
    students = q.all()
    reports = [compute_student_intelligence(db, s) for s in students]
    queue = build_support_priority_queue(reports)
    db.add(
        AuditLog(
            institution_id=actor.institution_id,
            actor_id=actor.id,
            action="support_queue_viewed",
            target_type="institution",
            target_id=str(actor.institution_id),
            details=f"ranked={len(queue)}",
        )
    )
    db.commit()
    return {
        "advisory_only": True,
        "note": "Ranked using a binary-heap priority queue over observed records only. Missing data is excluded from alerts.",
        "total_students_evaluated": len(students),
        "insufficient_data_count": len(students) - len(queue),
        "queue": queue,
    }
