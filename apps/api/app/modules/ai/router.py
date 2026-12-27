from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ...core.config import get_settings
from ...core.database import get_db
from ...core.security import get_current_user
from ...models.schema import StudyNote, Task, User
from ...services.dsa_bridge import days_left, score_task

router = APIRouter(prefix="/api/v1/ai", tags=["ai"])


class ChatReq(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


@router.post("/chat")
async def ai_chat(req: ChatReq, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    settings = get_settings()
    if not settings.OPENROUTER_API_KEY:
        raise HTTPException(503, "AI provider key is not configured on the server (set OPENROUTER_API_KEY in .env)")
    import httpx

    rows = db.query(Task).filter(Task.owner_id == user.id, Task.status == "pending").all()
    notes = db.query(StudyNote).filter(StudyNote.owner_id == user.id).order_by(StudyNote.id.desc()).limit(5).all()
    top = sorted(
        [(score_task(days_left(t.deadline), t.remaining_hours, t.difficulty, t.credit_hours), t) for t in rows],
        key=lambda x: -x[0],
    )[:5]
    ctx = "; ".join([f"{t.title} ({t.course_code}, due {t.deadline}, score {s:.0f})" for s, t in top])
    rag_ctx = " | ".join([f"[{n.course_code}] {n.title}: {n.content[:300]}" for n in notes])
    sys_prompt = (
        "You are StudyPilot AI, a friendly study coach. Reply in the same language as the student "
        f"(English, Urdu, or Roman Urdu). Student: {user.name}. Top tasks: {ctx or 'none'}. "
        f"Saved Study Notes (RAG context): {rag_ctx or 'none'}."
    )
    async with httpx.AsyncClient(timeout=30.0) as client:
        r = await client.post(
            "https://openrouter.ai/api/v1/chat/completions",
            headers={"Authorization": f"Bearer {settings.OPENROUTER_API_KEY}", "Content-Type": "application/json"},
            json={
                "model": settings.OPENROUTER_MODEL,
                "messages": [{"role": "system", "content": sys_prompt}, {"role": "user", "content": req.message}],
            },
        )
    if r.status_code >= 400:
        raise HTTPException(502, "Upstream AI provider error")
    data = r.json()
    reply = data.get("choices", [{}])[0].get("message", {}).get("content", "")
    return {"reply": reply, "model": settings.OPENROUTER_MODEL}


class BreakdownReq(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    estimated_hours: float = Field(gt=0, le=200)


@router.post("/tasks/breakdown")
def breakdown_task(req: BreakdownReq, user: User = Depends(get_current_user)):
    """Deterministic DAG subtask breakdown (works even when no LLM key is configured)."""
    blocks = max(2, min(6, int((req.estimated_hours + 1.5) // 2)))
    per = round(req.estimated_hours / blocks, 1)
    labels = ["Scope & Gather Notes", "Core Study / Implementation", "Practice / Draft", "Review & Edge Cases", "Testing / Polish", "Final Submission Check"]
    subtasks = [{"step": i + 1, "title": f"{req.title} — {labels[i]}", "estimated_hours": per} for i in range(blocks)]
    return {"source": "smart_planner", "subtasks": subtasks}


class NoteCreate(BaseModel):
    course_code: str = "GENERAL"
    title: str = Field(min_length=2, max_length=180)
    content: str = Field(min_length=2, max_length=10000)


@router.get("/notes")
def list_notes(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    rows = db.query(StudyNote).filter(StudyNote.owner_id == user.id).order_by(StudyNote.id.desc()).all()
    return [
        {"id": n.id, "course_code": n.course_code, "title": n.title, "content": n.content, "created_at": str(n.created_at)}
        for n in rows
    ]


@router.post("/notes", status_code=201)
def create_note(req: NoteCreate, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = StudyNote(
        institution_id=user.institution_id,
        owner_id=user.id,
        course_code=req.course_code.strip().upper() or "GENERAL",
        title=req.title.strip(),
        content=req.content.strip(),
    )
    db.add(n)
    db.commit()
    db.refresh(n)
    return {"id": n.id, "course_code": n.course_code, "title": n.title, "content": n.content}


@router.delete("/notes/{note_id}")
def delete_note(note_id: int, user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    n = db.query(StudyNote).filter(StudyNote.id == note_id, StudyNote.owner_id == user.id).first()
    if not n:
        raise HTTPException(404, "Note not found")
    db.delete(n)
    db.commit()
    return {"ok": True}
