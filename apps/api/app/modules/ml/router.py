from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from ...core.database import get_db
from ...core.security import get_current_user
from ...models.schema import Task, User
from ...services.dsa_bridge import days_left, overdue_risk_pct

router = APIRouter(prefix="/api/v1/ml", tags=["ml"])

try:
    import torch  # noqa: F401
    HAS_TORCH = True
except ImportError:
    HAS_TORCH = False


@router.get("/status")
def ml_status(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    completed = db.query(Task).filter(Task.owner_id == user.id, Task.status.in_(("completed", "completed_late"))).count()
    ready_for_personalized = completed >= 20
    return {
        "torch_installed": HAS_TORCH,
        "completed_tasks": completed,
        "cold_start_threshold": 20,
        "active_engine": "pytorch_personalized" if (HAS_TORCH and ready_for_personalized) else "logistic_heuristic_fallback",
    }


@router.get("/predictions")
def ml_predictions(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(Task).filter(Task.owner_id == user.id, Task.status == "pending").all()
    preds = []
    for t in rows:
        dl = days_left(t.deadline)
        risk = overdue_risk_pct(dl, t.remaining_hours, t.difficulty, t.credit_hours, False)
        # Duration adjustment based on difficulty
        diff_factor = {1: 0.9, 2: 1.05, 3: 1.25}.get(t.difficulty, 1.0)
        preds.append({
            "task_id": t.id,
            "title": t.title,
            "course_code": t.course_code,
            "predicted_actual_hours": round(t.estimated_hours * diff_factor, 2),
            "overdue_risk_pct": risk,
            "risk_band": "high" if risk >= 70 else "medium" if risk >= 40 else "low",
        })
    preds.sort(key=lambda x: -x["overdue_risk_pct"])
    return {"model": "risk_net_v1_fallback", "predictions": preds}
