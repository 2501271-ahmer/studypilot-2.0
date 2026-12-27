import base64
import hashlib
import hmac
import json
import secrets
import time
import urllib.request
from typing import Dict, List, Optional, Set

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from .config import get_settings
from .database import get_db

try:
    from argon2 import PasswordHasher
    from argon2.exceptions import VerifyMismatchError
    _ph = PasswordHasher()
    HAS_ARGON2 = True
except ImportError:
    _ph = None
    HAS_ARGON2 = False

try:
    import jwt as pyjwt
    HAS_PYJWT = True
except ImportError:
    pyjwt = None
    HAS_PYJWT = False

bearer_scheme = HTTPBearer(auto_error=False)

# Authoritative least-privilege permission matrix (backend source of truth)
ROLE_PERMISSIONS: Dict[str, Set[str]] = {
    "student": {
        "tasks:own",
        "courses:own",
        "academic:own",
        "announcements:read",
        "ai:use",
        "profile:own",
    },
    "teacher": {
        "tasks:own",
        "courses:own",
        "courses:teach",
        "academic:own",
        "assignments:manage",
        "submissions:grade",
        "attendance:manage",
        "grades:manage",
        "announcements:read",
        "announcements:write",
        "stats:read",
        "ai:use",
        "profile:own",
    },
    "dept_admin": {
        "tasks:own",
        "courses:own",
        "courses:teach",
        "academic:own",
        "assignments:manage",
        "submissions:grade",
        "attendance:manage",
        "grades:manage",
        "announcements:read",
        "announcements:write",
        "departments:manage",
        "users:read",
        "audit:read",
        "stats:read",
        "ai:use",
        "profile:own",
    },
    "inst_admin": {
        "tasks:own",
        "courses:own",
        "courses:teach",
        "academic:own",
        "assignments:manage",
        "submissions:grade",
        "attendance:manage",
        "grades:manage",
        "announcements:read",
        "announcements:write",
        "departments:manage",
        "users:read",
        "users:role",
        "users:status",
        "audit:read",
        "stats:read",
        "ai:use",
        "profile:own",
    },
    "super_admin": {
        "tasks:own",
        "courses:own",
        "courses:teach",
        "academic:own",
        "assignments:manage",
        "submissions:grade",
        "attendance:manage",
        "grades:manage",
        "announcements:read",
        "announcements:write",
        "departments:manage",
        "users:read",
        "users:role",
        "users:status",
        "users:promote_super_admin",
        "institutions:cross_access",
        "audit:read",
        "stats:read",
        "ai:use",
        "profile:own",
    },
}

_JWKS_CACHE: Dict[str, object] = {"fetched_at": 0.0, "keys": None}


def get_permissions_for_role(role: str) -> List[str]:
    return sorted(ROLE_PERMISSIONS.get(role, set()))


def hash_password(plain: str) -> str:
    if HAS_ARGON2:
        return _ph.hash(plain)
    salt = secrets.token_bytes(16)
    dk = hashlib.pbkdf2_hmac("sha256", plain.encode("utf-8"), salt, 200_000)
    return "pbkdf2$" + base64.b64encode(salt).decode() + "$" + base64.b64encode(dk).decode()


def verify_password(plain: str, stored: str) -> bool:
    if not stored:
        return False
    if stored.startswith("$argon2") and HAS_ARGON2:
        try:
            return _ph.verify(stored, plain)
        except VerifyMismatchError:
            return False
        except Exception:
            return False
    if stored.startswith("pbkdf2$"):
        parts = stored.split("$")
        if len(parts) != 3:
            return False
        salt = base64.b64decode(parts[1])
        expected = base64.b64decode(parts[2])
        actual = hashlib.pbkdf2_hmac("sha256", plain.encode("utf-8"), salt, 200_000)
        return hmac.compare_digest(actual, expected)
    if len(stored) == 81 and stored[16] == "$":
        salt, expected = stored[:16], stored[17:]
        h = hashlib.sha256((salt + plain).encode("utf-8")).hexdigest()
        for _ in range(10000):
            h = hashlib.sha256((h + salt).encode("utf-8")).hexdigest()
        return hmac.compare_digest(h, expected)
    return False


def needs_rehash(stored: str) -> bool:
    if HAS_ARGON2:
        return not stored.startswith("$argon2")
    return not stored.startswith("pbkdf2$")


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(s: str) -> bytes:
    pad = "=" * ((4 - len(s) % 4) % 4)
    return base64.urlsafe_b64decode((s + pad).encode("ascii"))


def _verify_hs256_jwt(token: str, secret: str, expected_aud: Optional[str] = None, expected_iss: Optional[str] = None) -> Optional[dict]:
    """Verify HS256 JWT signature and standard claims (exp, aud, iss)."""
    if HAS_PYJWT:
        try:
            opts = {"verify_aud": bool(expected_aud), "verify_iss": bool(expected_iss)}
            return pyjwt.decode(
                token,
                secret,
                algorithms=["HS256"],
                audience=expected_aud if expected_aud else None,
                issuer=expected_iss if expected_iss else None,
                options=opts,
            )
        except Exception:
            return None
    # Pure-stdlib constant-time HS256 JWT verification fallback
    try:
        parts = token.split(".")
        if len(parts) != 3:
            return None
        header_b64, payload_b64, sig_b64 = parts
        header = json.loads(_b64url_decode(header_b64).decode("utf-8"))
        if header.get("alg") != "HS256":
            return None
        signing_input = f"{header_b64}.{payload_b64}".encode("ascii")
        expected_sig = hmac.new(secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
        actual_sig = _b64url_decode(sig_b64)
        if not hmac.compare_digest(expected_sig, actual_sig):
            return None
        payload = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
        exp = payload.get("exp")
        if exp is None or int(exp) < int(time.time()):
            return None
        if expected_aud:
            aud = payload.get("aud")
            if isinstance(aud, list):
                if expected_aud not in aud:
                    return None
            elif aud != expected_aud:
                return None
        if expected_iss and payload.get("iss") != expected_iss:
            return None
        return payload
    except Exception:
        return None


def _get_supabase_jwks(supabase_url: str) -> Optional[dict]:
    now = time.time()
    cached_keys = _JWKS_CACHE.get("keys")
    if cached_keys and (now - float(_JWKS_CACHE.get("fetched_at", 0.0))) < 3600:
        return cached_keys  # type: ignore[return-value]
    try:
        req = urllib.request.Request(f"{supabase_url}/auth/v1/.well-known/jwks.json", headers={"Accept": "application/json"})
        with urllib.request.urlopen(req, timeout=5) as resp:
            data = json.loads(resp.read().decode("utf-8"))
            _JWKS_CACHE["keys"] = data
            _JWKS_CACHE["fetched_at"] = now
            return data
    except Exception:
        return None


def verify_supabase_token(token: str) -> Optional[dict]:
    """Verify a Supabase Auth JWT using HS256 secret (or RS256/ES256 JWKS when PyJWT is installed)."""
    settings = get_settings()
    if not settings.SUPABASE_URL and not settings.SUPABASE_JWT_SECRET:
        return None
    expected_iss = f"{settings.SUPABASE_URL}/auth/v1" if settings.SUPABASE_URL else None
    expected_aud = settings.SUPABASE_JWT_AUDIENCE or "authenticated"

    if settings.SUPABASE_JWT_SECRET:
        payload = _verify_hs256_jwt(token, settings.SUPABASE_JWT_SECRET, expected_aud=expected_aud, expected_iss=expected_iss)
        if payload and payload.get("sub"):
            return payload

    if HAS_PYJWT and settings.SUPABASE_URL:
        try:
            header = pyjwt.get_unverified_header(token)
            alg = header.get("alg", "")
            kid = header.get("kid")
            if alg in ("RS256", "ES256"):
                jwks = _get_supabase_jwks(settings.SUPABASE_URL)
                if jwks:
                    for jwk_dict in jwks.get("keys", []):
                        if not kid or jwk_dict.get("kid") == kid:
                            key = pyjwt.algorithms.RSAAlgorithm.from_jwk(json.dumps(jwk_dict)) if alg == "RS256" else pyjwt.algorithms.ECAlgorithm.from_jwk(json.dumps(jwk_dict))
                            payload = pyjwt.decode(
                                token,
                                key,
                                algorithms=[alg],
                                audience=expected_aud,
                                issuer=expected_iss,
                            )
                            if payload and payload.get("sub"):
                                return payload
        except Exception:
            return None
    return None


def create_access_token(user_id: int, role: str, institution_id: int) -> str:
    """Create a signed local HS256 access token (used only in local/dev mode)."""
    settings = get_settings()
    exp = int(time.time()) + settings.ACCESS_TOKEN_MINUTES * 60
    payload = {"sub": str(user_id), "role": role, "tid": institution_id, "exp": exp}
    if HAS_PYJWT:
        return pyjwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
    header_b64 = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}, separators=(",", ":")).encode("utf-8"))
    payload_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    sig = hmac.new(settings.SECRET_KEY.encode("utf-8"), f"{header_b64}.{payload_b64}".encode("ascii"), hashlib.sha256).digest()
    return f"{header_b64}.{payload_b64}.{_b64url_encode(sig)}"


def decode_access_token(token: str) -> Optional[dict]:
    settings = get_settings()
    return _verify_hs256_jwt(token, settings.SECRET_KEY)


def _provision_supabase_user(db: Session, claims: dict):
    """
    Resolve or auto-provision a verified Supabase Auth user.
    SECURITY: Never trusts any role supplied in user_metadata or client payloads;
    new users are ALWAYS provisioned with least-privilege role='student'.
    """
    from ..models.schema import AuditLog, Institution, StudentProfile, User

    sub = str(claims.get("sub") or "").strip()
    email = str(claims.get("email") or "").strip().lower()
    if not sub:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject")

    user = db.query(User).filter(User.supabase_uid == sub).first()
    if not user and email:
        user = db.query(User).filter(User.email == email).first()
        if user:
            user.supabase_uid = sub
            user.email_verified = bool(claims.get("email_confirmed_at") or claims.get("user_metadata", {}).get("email_verified"))
            db.commit()
            db.refresh(user)

    if not user:
        if not email:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Verified email required")
        inst = db.query(Institution).filter(Institution.slug == "default").first()
        if not inst:
            inst = Institution(name="Default Institution", slug="default")
            db.add(inst)
            db.flush()
        meta = claims.get("user_metadata") if isinstance(claims.get("user_metadata"), dict) else {}
        raw_name = str(meta.get("full_name") or meta.get("name") or email.split("@")[0]).strip()[:150]
        base_uname = (email.split("@")[0].replace(".", "_") or "user")[:64]
        uname = base_uname
        suffix = 1
        while db.query(User).filter(User.institution_id == inst.id, User.username == uname).first():
            suffix += 1
            uname = f"{base_uname}{suffix}"[:80]
        is_verified = bool(claims.get("email_confirmed_at") or meta.get("email_verified"))
        user = User(
            institution_id=inst.id,
            name=raw_name,
            username=uname,
            email=email,
            password_hash="!supabase_auth_managed!",
            role="student",  # Least privilege: NEVER trust client/metadata role
            supabase_uid=sub,
            email_verified=is_verified,
            is_active=True,
        )
        db.add(user)
        db.flush()
        db.add(StudentProfile(user_id=user.id))
        db.add(
            AuditLog(
                institution_id=inst.id,
                actor_id=user.id,
                action="supabase_user_provisioned",
                target_type="user",
                target_id=str(user.id),
                details="role=student",
            )
        )
        db.commit()
        db.refresh(user)

    return user


def get_current_user(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    from ..models.schema import User

    if creds is None or not creds.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")

    settings = get_settings()
    token = creds.credentials.strip()
    user = None

    if settings.AUTH_PROVIDER == "supabase":
        claims = verify_supabase_token(token)
        if not claims:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
        user = _provision_supabase_user(db, claims)
    else:
        # Local/dev mode (never used when AUTH_PROVIDER=supabase)
        payload = decode_access_token(token)
        if not payload or not payload.get("sub"):
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
        try:
            uid = int(payload["sub"])
        except ValueError:
            raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject")
        user = db.query(User).filter(User.id == uid).first()

    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    if not user.is_active:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Account is disabled")
    return user


def require_roles(*allowed_roles: str):
    def _dep(user=Depends(get_current_user)):
        if user.role not in allowed_roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user
    return _dep


def require_permission(permission: str):
    def _dep(user=Depends(get_current_user)):
        perms = ROLE_PERMISSIONS.get(user.role, set())
        if permission not in perms:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=f"Missing permission: {permission}")
        return user
    return _dep


def assert_same_institution(actor, target_institution_id: int) -> None:
    """Enforce tenant isolation; only super_admin may cross institution boundaries."""
    if actor.role == "super_admin":
        return
    if actor.institution_id != target_institution_id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Cross-institution access denied")
