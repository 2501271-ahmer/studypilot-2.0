import re
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from .core.config import get_settings
from .core.database import Base, engine
from .modules.academic.router import router as academic_router
from .modules.ai.router import router as ai_router
from .modules.auth.router import router as auth_router
from .modules.courses.router import router as courses_router
from .modules.institution.router import router as institution_router
from .modules.intelligence.router import router as intel_router
from .modules.ml.router import router as ml_router
from .modules.student_intelligence.router import router as student_intel_router
from .modules.tasks.router import router as tasks_router

settings = get_settings()
_db_init_done = False
_db_init_ok = False
_db_init_error = ""


def _ensure_db_init() -> None:
    global _db_init_done, _db_init_ok, _db_init_error
    if _db_init_done:
        return
    _db_init_done = True
    try:
        Base.metadata.create_all(bind=engine)
        # Idempotent column migration for existing Postgres/SQLite databases
        from sqlalchemy import inspect, text
        insp = inspect(engine)
        if insp.has_table("users"):
            cols = {c["name"] for c in insp.get_columns("users")}
            with engine.begin() as conn:
                if "supabase_uid" not in cols:
                    conn.execute(text("ALTER TABLE users ADD COLUMN supabase_uid VARCHAR(128)"))
                if "email_verified" not in cols:
                    conn.execute(text("ALTER TABLE users ADD COLUMN email_verified BOOLEAN NOT NULL DEFAULT FALSE"))
        _db_init_ok = True
        _db_init_error = ""
    except Exception as exc:
        _db_init_ok = False
        _msg = re.sub(r"://[^@\s]+@", "://***:***@", str(exc))
        _db_init_error = f"{type(exc).__name__}: {_msg[:240]}"


app = FastAPI(title=settings.APP_NAME, version="2.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_origin_regex=r"^https://studypilot-2-?0.*\.vercel\.app$",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    _msg = re.sub(r"://[^@\s]+@", "://***:***@", str(exc))
    return JSONResponse(
        status_code=500,
        content={"detail": f"Server error ({type(exc).__name__}): {_msg[:180]}"},
    )


@app.middleware("http")
async def security_headers(request: Request, call_next):
    # Only initialize DB tables for API routes (never block / or /health)
    if request.url.path.startswith("/api/") and request.url.path != "/api/v1/health/details":
        _ensure_db_init()
    resp = await call_next(request)
    resp.headers["X-Content-Type-Options"] = "nosniff"
    resp.headers["X-Frame-Options"] = "DENY"
    resp.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return resp


@app.get("/")
def root():
    return {
        "ok": True,
        "service": settings.APP_NAME,
        "version": "2.0.0",
        "health": "/health",
        "details": "/api/v1/health/details",
        "docs": "/docs",
    }


@app.get("/health")
def health():
    return {"ok": True, "service": settings.APP_NAME, "version": "2.0.0", "db_init_ok": _db_init_ok}


@app.get("/api/v1/health/details")
def health_details():
    _ensure_db_init()
    from .core.database import db_engine_error
    from .core.security import HAS_ARGON2, HAS_PYJWT
    return {
        "ok": True,
        "env": settings.APP_ENV,
        "database_driver": settings.DATABASE_URL.split(":", 1)[0],
        "db_engine_error": db_engine_error or None,
        "db_init_ok": _db_init_ok,
        "db_init_error": _db_init_error or None,
        "argon2_enabled": HAS_ARGON2,
        "pyjwt_enabled": HAS_PYJWT,
        "auth_provider": settings.AUTH_PROVIDER,
        "supabase_configured": bool(settings.SUPABASE_URL and settings.SUPABASE_JWT_SECRET),
        "ai_configured": bool(settings.OPENROUTER_API_KEY or settings.GEMINI_API_KEY),
    }


app.include_router(auth_router)
app.include_router(courses_router)
app.include_router(tasks_router)
app.include_router(intel_router)
app.include_router(institution_router)
app.include_router(academic_router)
app.include_router(ml_router)
app.include_router(student_intel_router)
app.include_router(ai_router)
