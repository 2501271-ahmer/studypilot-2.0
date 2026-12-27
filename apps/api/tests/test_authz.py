import base64
import hashlib
import hmac
import json
import os
import sys
import tempfile
import time
from pathlib import Path

# Configure isolated Supabase Auth test environment BEFORE importing app
tmp_db = Path(tempfile.gettempdir()) / "studypilot_v2_authz_test.db"
if tmp_db.exists():
    tmp_db.unlink()

SUPABASE_URL = "https://test-project.supabase.co"
SUPABASE_JWT_SECRET = "super-secret-supabase-jwt-signing-key-for-tests-123456"

os.environ["DATABASE_URL"] = f"sqlite:///{tmp_db.as_posix()}"
os.environ["AUTH_PROVIDER"] = "supabase"
os.environ["SUPABASE_URL"] = SUPABASE_URL
os.environ["SUPABASE_JWT_SECRET"] = SUPABASE_JWT_SECRET
os.environ["SUPABASE_JWT_AUDIENCE"] = "authenticated"

API_ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(API_ROOT))

from fastapi.testclient import TestClient
from app.core.database import SessionLocal
from app.main import app
from app.models.schema import AuditLog, Institution, User


def _b64u(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def make_supabase_jwt(
    sub: str,
    email: str,
    *,
    secret: str = SUPABASE_JWT_SECRET,
    aud: str = "authenticated",
    iss: str = f"{SUPABASE_URL}/auth/v1",
    exp_offset: int = 3600,
    user_metadata: dict | None = None,
    email_confirmed_at: str | None = "2026-12-27T00:00:00Z",
) -> str:
    header = _b64u(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode())
    payload_dict = {
        "sub": sub,
        "email": email,
        "aud": aud,
        "iss": iss,
        "exp": int(time.time()) + exp_offset,
        "user_metadata": user_metadata or {},
    }
    if email_confirmed_at:
        payload_dict["email_confirmed_at"] = email_confirmed_at
    payload = _b64u(json.dumps(payload_dict, separators=(",", ":")).encode())
    sig = hmac.new(secret.encode(), f"{header}.{payload}".encode(), hashlib.sha256).digest()
    return f"{header}.{payload}.{_b64u(sig)}"


def auth_h(tok: str) -> dict:
    return {"Authorization": f"Bearer {tok}"}


def run_authz_tests():
    client = TestClient(app)

    # 1. Public config reports supabase mode with ZERO secrets exposed
    cfg = client.get("/api/v1/auth/config")
    assert cfg.status_code == 200
    assert cfg.json() == {"provider": "supabase", "supabase_configured": True}
    assert SUPABASE_JWT_SECRET not in cfg.text

    # 2. Competing local /register and /login MUST be disabled in supabase mode
    assert client.post("/api/v1/auth/register", json={"name": "X", "username": "xuser", "email": "x@e.com", "password": "Password@123"}).status_code == 403
    assert client.post("/api/v1/auth/login", json={"username": "xuser", "password": "Password@123"}).status_code == 403

    # 3. Invalid JWTs rejected (missing, bad signature, expired, wrong aud, wrong iss)
    assert client.get("/api/v1/auth/me").status_code == 401
    bad_sig = make_supabase_jwt("u1", "a@e.com", secret="wrong-secret")
    assert client.get("/api/v1/auth/me", headers=auth_h(bad_sig)).status_code == 401
    expired = make_supabase_jwt("u1", "a@e.com", exp_offset=-10)
    assert client.get("/api/v1/auth/me", headers=auth_h(expired)).status_code == 401
    bad_aud = make_supabase_jwt("u1", "a@e.com", aud="anon")
    assert client.get("/api/v1/auth/me", headers=auth_h(bad_aud)).status_code == 401
    bad_iss = make_supabase_jwt("u1", "a@e.com", iss="https://evil.example.com/auth/v1")
    assert client.get("/api/v1/auth/me", headers=auth_h(bad_iss)).status_code == 401

    # 4. Zero-trust role provisioning: metadata claims super_admin, backend MUST assign student!
    spoof_tok = make_supabase_jwt(
        "uid-student",
        "student@inst1.edu",
        user_metadata={"full_name": "Sara Student", "role": "super_admin"},
    )
    me_s = client.get("/api/v1/auth/me", headers=auth_h(spoof_tok))
    assert me_s.status_code == 200
    assert me_s.json()["role"] == "student"
    assert me_s.json()["email_verified"] is True
    assert "tasks:own" in me_s.json()["permissions"]
    assert "users:role" not in me_s.json()["permissions"]

    # Sync endpoint ignores client-supplied role
    sync_r = client.post("/api/v1/auth/supabase/sync", json={"role": "super_admin"}, headers=auth_h(spoof_tok))
    assert sync_r.status_code == 200 and sync_r.json()["user"]["role"] == "student"

    # Provision 4 more roles + 1 cross-institution admin via DB (authoritative source)
    teacher_tok = make_supabase_jwt("uid-teacher", "teacher@inst1.edu")
    dept_tok = make_supabase_jwt("uid-dept", "dept@inst1.edu")
    inst1_tok = make_supabase_jwt("uid-inst1", "admin@inst1.edu")
    super_tok = make_supabase_jwt("uid-super", "super@global.edu")
    inst2_tok = make_supabase_jwt("uid-inst2", "admin@inst2.edu")

    for tok in (teacher_tok, dept_tok, inst1_tok, super_tok, inst2_tok):
        assert client.get("/api/v1/auth/me", headers=auth_h(tok)).status_code == 200

    db = SessionLocal()
    inst2 = Institution(name="Second University", slug="second-uni")
    db.add(inst2)
    db.flush()

    def set_db(sub: str, role: str, inst_id: int | None = None):
        u = db.query(User).filter(User.supabase_uid == sub).first()
        u.role = role
        if inst_id is not None:
            u.institution_id = inst_id
        return u.id

    student_id = db.query(User).filter(User.supabase_uid == "uid-student").first().id
    set_db("uid-teacher", "teacher")
    set_db("uid-dept", "dept_admin")
    inst1_admin_id = set_db("uid-inst1", "inst_admin")
    super_id = set_db("uid-super", "super_admin")
    inst2_admin_id = set_db("uid-inst2", "inst_admin", inst2.id)
    db.commit()

    # 5. Role-by-role least-privilege verification
    # Student
    assert client.get("/api/v1/institution/stats", headers=auth_h(spoof_tok)).status_code == 403
    assert client.get("/api/v1/institution/users", headers=auth_h(spoof_tok)).status_code == 403
    assert client.post("/api/v1/institution/announcements", json={"title": "Hi", "body": "All"}, headers=auth_h(spoof_tok)).status_code == 403
    assert client.patch(f"/api/v1/institution/users/{student_id}/role", json={"role": "super_admin"}, headers=auth_h(spoof_tok)).status_code == 403

    # Teacher: stats + announcements allowed, users/roles/departments blocked
    assert client.get("/api/v1/institution/stats", headers=auth_h(teacher_tok)).status_code == 200
    assert client.post("/api/v1/institution/announcements", json={"title": "Quiz", "body": "Tomorrow"}, headers=auth_h(teacher_tok)).status_code == 201
    assert client.get("/api/v1/institution/users", headers=auth_h(teacher_tok)).status_code == 403
    assert client.patch(f"/api/v1/institution/users/{student_id}/role", json={"role": "dept_admin"}, headers=auth_h(teacher_tok)).status_code == 403

    # Dept Admin: users/audit/departments allowed, role change & status change blocked
    assert client.get("/api/v1/institution/users", headers=auth_h(dept_tok)).status_code == 200
    assert client.get("/api/v1/institution/audit-logs", headers=auth_h(dept_tok)).status_code == 200
    assert client.post("/api/v1/institution/departments", json={"name": "Computer Science"}, headers=auth_h(dept_tok)).status_code == 201
    assert client.patch(f"/api/v1/institution/users/{student_id}/role", json={"role": "teacher"}, headers=auth_h(dept_tok)).status_code == 403
    assert client.patch(f"/api/v1/institution/users/{student_id}/status", json={"is_active": False}, headers=auth_h(dept_tok)).status_code == 403

    # Inst Admin (Inst 1): can manage roles inside Inst 1, CANNOT promote to super_admin, CANNOT self-disable
    assert client.patch(f"/api/v1/institution/users/{student_id}/role", json={"role": "teacher"}, headers=auth_h(inst1_tok)).status_code == 200
    assert client.patch(f"/api/v1/institution/users/{student_id}/role", json={"role": "super_admin"}, headers=auth_h(inst1_tok)).status_code == 403
    assert client.patch(f"/api/v1/institution/users/{super_id}/role", json={"role": "student"}, headers=auth_h(inst1_tok)).status_code == 403
    assert client.patch(f"/api/v1/institution/users/{inst1_admin_id}/status", json={"is_active": False}, headers=auth_h(inst1_tok)).status_code == 400

    # 6. Cross-institution isolation
    inst1_users = client.get("/api/v1/institution/users", headers=auth_h(inst1_tok)).json()
    assert all(u["id"] != inst2_admin_id for u in inst1_users)
    assert client.patch(f"/api/v1/institution/users/{student_id}/role", json={"role": "student"}, headers=auth_h(inst2_tok)).status_code == 403
    assert client.patch(f"/api/v1/institution/users/{student_id}/status", json={"is_active": False}, headers=auth_h(inst2_tok)).status_code == 403

    # Super Admin CAN cross institution boundaries
    all_users = client.get("/api/v1/institution/users", headers=auth_h(super_tok)).json()
    assert any(u["id"] == inst2_admin_id for u in all_users)
    assert client.patch(f"/api/v1/institution/users/{student_id}/role", json={"role": "student"}, headers=auth_h(super_tok)).status_code == 200

    # 7. Account status management immediately revokes access
    assert client.patch(f"/api/v1/institution/users/{student_id}/status", json={"is_active": False}, headers=auth_h(inst1_tok)).status_code == 200
    assert client.get("/api/v1/auth/me", headers=auth_h(spoof_tok)).status_code == 403
    assert client.patch(f"/api/v1/institution/users/{student_id}/status", json={"is_active": True}, headers=auth_h(inst1_tok)).status_code == 200
    assert client.get("/api/v1/auth/me", headers=auth_h(spoof_tok)).status_code == 200

    # 8. Logout & Audit logs
    assert client.post("/api/v1/auth/logout", headers=auth_h(spoof_tok)).status_code == 200
    actions = {a.action for a in db.query(AuditLog).all()}
    for expected_action in ("supabase_user_provisioned", "session_synced", "role_changed", "status_changed", "logout"):
        assert expected_action in actions, f"Missing audit action: {expected_action}"
    db.close()

    print("ALL SUPABASE AUTH & 5-ROLE RBAC AUTHORIZATION TESTS PASSED!")


if __name__ == "__main__":
    run_authz_tests()
