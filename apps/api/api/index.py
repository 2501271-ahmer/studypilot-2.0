import os
import re
import sys
import traceback

ROOT_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)


def _sanitize(text: str) -> str:
    return re.sub(r"://[^@\s]+@", "://***:***@", text)


try:
    from app.main import app  # noqa: E402,F401
except Exception as exc:
    from fastapi import FastAPI
    from fastapi.responses import JSONResponse

    _err_type = type(exc).__name__
    _err_msg = _sanitize(str(exc))[:500]
    _tb = _sanitize(traceback.format_exc())[-1200:]

    app = FastAPI(title="StudyPilot 2.0 (Startup Diagnostic)")

    @app.api_route("/{full_path:path}", methods=["GET", "POST", "PUT", "PATCH", "DELETE", "OPTIONS"])
    async def startup_error(full_path: str):
        return JSONResponse(
            status_code=500,
            content={
                "ok": False,
                "stage": "startup_import",
                "error_type": _err_type,
                "error": _err_msg,
                "trace_tail": _tb,
            },
        )
