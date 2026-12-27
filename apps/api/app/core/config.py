import os
from functools import lru_cache


def _default_database_url() -> str:
    raw = os.getenv("DATABASE_URL", "").strip()
    if raw:
        # Handle accidental copy-paste of "psql '...'" or surrounding quotes from Neon dashboard
        if raw.lower().startswith("psql "):
            raw = raw[5:].strip()
        if (raw.startswith("'") and raw.endswith("'")) or (raw.startswith('"') and raw.endswith('"')):
            raw = raw[1:-1].strip()
        if raw.startswith("postgres://"):
            return "postgresql://" + raw[len("postgres://"):]
        return raw
    if os.getenv("VERCEL"):
        return "sqlite:////tmp/studypilot_v2.db"
    return "sqlite:///./studypilot_v2.db"


class Settings:
    APP_NAME: str = os.getenv("APP_NAME", "StudyPilot 2.0")
    APP_ENV: str = os.getenv("APP_ENV", "development")
    SECRET_KEY: str = os.getenv("SECRET_KEY", "")
    DATABASE_URL: str = _default_database_url()
    ACCESS_TOKEN_MINUTES: int = int(os.getenv("ACCESS_TOKEN_MINUTES", "60"))
    OPENROUTER_API_KEY: str = os.getenv("OPENROUTER_API_KEY", "")
    OPENROUTER_MODEL: str = os.getenv("OPENROUTER_MODEL", "openrouter/free")
    GEMINI_API_KEY: str = os.getenv("GEMINI_API_KEY", "")
    CORS_ORIGINS: list = list(dict.fromkeys([
        *[
            o.strip().rstrip("/")
            for o in os.getenv(
                "CORS_ORIGINS",
                "http://localhost:3000,http://localhost:8081,http://localhost:8080,https://studypilot-2-0.vercel.app",
            ).split(",")
            if o.strip()
        ],
        "https://studypilot-2-0.vercel.app",
    ]))
    # Supabase Auth configuration (single identity provider in production)
    SUPABASE_URL: str = os.getenv("SUPABASE_URL", "").strip().rstrip("/")
    SUPABASE_JWT_SECRET: str = os.getenv("SUPABASE_JWT_SECRET", "").strip()
    SUPABASE_JWT_AUDIENCE: str = os.getenv("SUPABASE_JWT_AUDIENCE", "authenticated").strip()
    AUTH_PROVIDER: str = os.getenv(
        "AUTH_PROVIDER",
        "supabase" if (os.getenv("SUPABASE_URL", "").strip() and os.getenv("SUPABASE_JWT_SECRET", "").strip()) else "local",
    ).strip().lower()


@lru_cache()
def get_settings() -> Settings:
    s = Settings()
    if not s.SECRET_KEY:
        import secrets
        s.SECRET_KEY = secrets.token_urlsafe(48)
    return s
