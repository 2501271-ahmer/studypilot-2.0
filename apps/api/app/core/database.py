import re
from sqlalchemy import create_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from .config import get_settings

settings = get_settings()
_db_url = settings.DATABASE_URL
db_engine_error = ""

try:
    if _db_url.startswith("sqlite"):
        engine = create_engine(
            _db_url,
            connect_args={"check_same_thread": False},
            future=True,
        )
    else:
        engine = create_engine(
            _db_url,
            connect_args={"connect_timeout": 5},
            pool_pre_ping=True,
            pool_size=2,
            max_overflow=3,
            future=True,
        )
except Exception as exc:
    _msg = re.sub(r"://[^@\s]+@", "://***:***@", str(exc))
    db_engine_error = f"{type(exc).__name__}: {_msg[:240]}"
    engine = create_engine(
        "sqlite:////tmp/studypilot_v2_fallback.db" if __import__("os").getenv("VERCEL") else "sqlite:///./studypilot_v2.db",
        connect_args={"check_same_thread": False},
        future=True,
    )

SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False, future=True)
Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
