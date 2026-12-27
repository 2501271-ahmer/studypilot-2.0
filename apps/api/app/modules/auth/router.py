import hashlib
import secrets
import time

from fastapi import APIRouter, Depends, HTTPException, status
from pydantic import BaseModel, Field
from sqlalchemy.orm import Session

from ...core.config import get_settings
from ...core.database import get_db
from ...core.security import (
    create_access_token,
    get_current_user,
    get_permissions_for_role,
    hash_password,
    needs_rehash,
    verify_password,
)
from ...models.schema import AuditLog, Institution, PasswordResetOTP, StudentProfile, TeacherProfile, User

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

SELF_REGISTER_ROLES = ("student", "teacher")


def _require_local_auth_mode() -> None:
    """Prevent a competing auth system when Supabase Auth is the active identity provider."""
    if get_settings().AUTH_PROVIDER == "supabase":
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Authentication is managed by Supabase Auth. Use your Supabase session token.",
        )


@router.get("/config")
def auth_config():
    s = get_settings()
    return {
        "provider": s.AUTH_PROVIDER,
        "supabase_configured": bool(s.SUPABASE_URL and s.SUPABASE_JWT_SECRET),
    }


class RegisterReq(BaseModel):
    name: str = Field(min_length=1, max_length=150)
    username: str = Field(min_length=3, max_length=80)
    email: str = Field(min_length=5, max_length=180)
    password: str = Field(min_length=8, max_length=128)
    role: str = "student"
    institution_slug: str = "default"


class LoginReq(BaseModel):
    username: str
    password: str
    expected_role: str = ""
    institution_slug: str = "default"


def _default_institution(db: Session, slug: str) -> Institution:
    inst = db.query(Institution).filter(Institution.slug == slug).first()
    if not inst:
        inst = Institution(name="Default Institution" if slug == "default" else slug.title(), slug=slug)
        db.add(inst)
        db.commit()
        db.refresh(inst)
    return inst


@router.post("/register", status_code=status.HTTP_201_CREATED)
def register(req: RegisterReq, db: Session = Depends(get_db)):
    _require_local_auth_mode()
    if "@" not in req.email or "." not in req.email.split("@")[-1]:
        raise HTTPException(400, "Valid email required")
    inst = _default_institution(db, req.institution_slug)
    exists = (
        db.query(User)
        .filter(
            User.institution_id == inst.id,
            (User.username == req.username) | (User.email == req.email.lower()),
        )
        .first()
    )
    if exists:
        raise HTTPException(409, "Username or email already registered")
    chosen_role = req.role.strip().lower()
    if chosen_role not in SELF_REGISTER_ROLES:
        chosen_role = "student"
    user = User(
        institution_id=inst.id,
        name=req.name.strip(),
        username=req.username.strip(),
        email=req.email.strip().lower(),
        password_hash=hash_password(req.password),
        role=chosen_role,
    )
    db.add(user)
    db.flush()
    if chosen_role == "teacher":
        db.add(TeacherProfile(user_id=user.id, institution_id=inst.id))
    else:
        db.add(StudentProfile(user_id=user.id))
    db.add(AuditLog(institution_id=inst.id, actor_id=user.id, action="user_registered", target_type="user", target_id=str(user.id), details=f"role={chosen_role}"))
    db.commit()
    token = create_access_token(user.id, user.role, inst.id)
    return {"access_token": token, "token_type": "bearer", "user": {"id": user.id, "name": user.name, "username": user.username, "role": user.role}}


@router.post("/login")
def login(req: LoginReq, db: Session = Depends(get_db)):
    _require_local_auth_mode()
    inst = db.query(Institution).filter(Institution.slug == req.institution_slug).first()
    if not inst:
        raise HTTPException(401, "Invalid credentials")
    user = db.query(User).filter(User.institution_id == inst.id, User.username == req.username.strip()).first()
    if not user or not verify_password(req.password, user.password_hash):
        if user:
            db.add(AuditLog(institution_id=inst.id, actor_id=user.id, action="login_failed", target_type="user", target_id=str(user.id)))
            db.commit()
        raise HTTPException(401, "Invalid credentials")
    if not user.is_active:
        db.add(AuditLog(institution_id=inst.id, actor_id=user.id, action="login_blocked_disabled", target_type="user", target_id=str(user.id)))
        db.commit()
        raise HTTPException(403, "Account is disabled")
    if req.expected_role:
        exp = req.expected_role.strip().lower()
        admin_roles = ("dept_admin", "inst_admin", "super_admin", "admin")
        if exp == "admin" and user.role not in admin_roles:
            raise HTTPException(403, f"This account is a {user.role}. Please select '{user.role.capitalize()}' to sign in.")
        if exp in ("student", "teacher") and user.role != exp:
            raise HTTPException(403, f"This account is registered as '{user.role}'. Please select the matching role.")
    if needs_rehash(user.password_hash) or user.needs_rehash:
        user.password_hash = hash_password(req.password)
        user.needs_rehash = False
    db.add(AuditLog(institution_id=inst.id, actor_id=user.id, action="login", target_type="user", target_id=str(user.id)))
    db.commit()
    token = create_access_token(user.id, user.role, inst.id)
    return {"access_token": token, "token_type": "bearer", "user": {"id": user.id, "name": user.name, "username": user.username, "role": user.role}}


@router.get("/me")
def me(user: User = Depends(get_current_user)):
    prof = user.profile
    return {
        "id": user.id,
        "institution_id": user.institution_id,
        "department_id": user.department_id,
        "name": user.name,
        "username": user.username,
        "email": user.email,
        "role": user.role,
        "permissions": get_permissions_for_role(user.role),
        "email_verified": user.email_verified,
        "is_active": user.is_active,
        "profile": {
            "degree": prof.degree if prof else "",
            "university": prof.university if prof else "",
            "semester": prof.semester if prof else 1,
        },
    }


@router.post("/supabase/sync")
def supabase_sync(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    """
    Syncs an authenticated Supabase Auth session with the authoritative StudyPilot user record.
    SECURITY: Deliberately accepts NO role or institution_id from the client.
    """
    db.add(AuditLog(institution_id=user.institution_id, actor_id=user.id, action="session_synced", target_type="user", target_id=str(user.id)))
    db.commit()
    return {
        "ok": True,
        "user": {
            "id": user.id,
            "institution_id": user.institution_id,
            "name": user.name,
            "username": user.username,
            "email": user.email,
            "role": user.role,
            "permissions": get_permissions_for_role(user.role),
            "email_verified": user.email_verified,
            "is_active": user.is_active,
        },
    }


@router.post("/logout")
def logout(user: User = Depends(get_current_user), db: Session = Depends(get_db)):
    db.add(AuditLog(institution_id=user.institution_id, actor_id=user.id, action="logout", target_type="user", target_id=str(user.id)))
    db.commit()
    return {"ok": True}


class ForgotStartReq(BaseModel):
    username: str
    email: str
    institution_slug: str = "default"


class ForgotVerifyReq(BaseModel):
    username: str
    otp: str
    institution_slug: str = "default"


class ForgotResetReq(BaseModel):
    username: str
    reset_token: str
    new_password: str = Field(min_length=8, max_length=128)
    institution_slug: str = "default"


@router.post("/forgot/start")
def forgot_start(req: ForgotStartReq, db: Session = Depends(get_db)):
    inst = db.query(Institution).filter(Institution.slug == req.institution_slug).first()
    if not inst:
        raise HTTPException(404, "Account not found")
    user = db.query(User).filter(User.institution_id == inst.id, User.username == req.username.strip()).first()
    if not user or user.email.lower() != req.email.strip().lower():
        raise HTTPException(404, "No account matches that username and email")
    otp = f"{secrets.randbelow(1000000):06d}"
    otp_hash = hashlib.sha256(otp.encode()).hexdigest()
    rec = PasswordResetOTP(user_id=user.id, otp_hash=otp_hash, expires_at=int(time.time()) + 300)
    db.add(rec)
    db.add(AuditLog(institution_id=inst.id, actor_id=user.id, action="otp_requested", target_type="user", target_id=str(user.id)))
    db.commit()
    at = user.email.find("@")
    masked = (user.email[0] + "***" + user.email[at:]) if at > 0 else "your email"
    return {"ok": True, "expires_in": 300, "masked_email": masked}


@router.post("/forgot/verify")
def forgot_verify(req: ForgotVerifyReq, db: Session = Depends(get_db)):
    inst = db.query(Institution).filter(Institution.slug == req.institution_slug).first()
    if not inst:
        raise HTTPException(404, "Account not found")
    user = db.query(User).filter(User.institution_id == inst.id, User.username == req.username.strip()).first()
    if not user:
        raise HTTPException(404, "Account not found")
    rec = db.query(PasswordResetOTP).filter(PasswordResetOTP.user_id == user.id, PasswordResetOTP.used == False).order_by(PasswordResetOTP.id.desc()).first()
    if not rec or int(time.time()) > rec.expires_at or rec.attempts >= 5:
        raise HTTPException(400, "OTP expired or locked")
    if hashlib.sha256(req.otp.strip().encode()).hexdigest() != rec.otp_hash:
        rec.attempts += 1
        db.commit()
        raise HTTPException(400, f"Invalid OTP ({5 - rec.attempts} attempts left)")
    reset_tok = secrets.token_urlsafe(32)
    rec.verified = True
    rec.reset_token_hash = hashlib.sha256(reset_tok.encode()).hexdigest()
    db.commit()
    return {"ok": True, "reset_token": reset_tok}


@router.post("/forgot/reset")
def forgot_reset(req: ForgotResetReq, db: Session = Depends(get_db)):
    inst = db.query(Institution).filter(Institution.slug == req.institution_slug).first()
    if not inst:
        raise HTTPException(404, "Account not found")
    user = db.query(User).filter(User.institution_id == inst.id, User.username == req.username.strip()).first()
    if not user:
        raise HTTPException(404, "Account not found")
    rec = db.query(PasswordResetOTP).filter(PasswordResetOTP.user_id == user.id, PasswordResetOTP.used == False, PasswordResetOTP.verified == True).order_by(PasswordResetOTP.id.desc()).first()
    if not rec or not rec.reset_token_hash or hashlib.sha256(req.reset_token.encode()).hexdigest() != rec.reset_token_hash:
        raise HTTPException(400, "Invalid or expired reset session")
    user.password_hash = hash_password(req.new_password)
    user.needs_rehash = False
    rec.used = True
    db.add(AuditLog(institution_id=inst.id, actor_id=user.id, action="password_reset", target_type="user", target_id=str(user.id)))
    db.commit()
    return {"ok": True}
