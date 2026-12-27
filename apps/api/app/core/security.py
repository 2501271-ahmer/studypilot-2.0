import base64
import hashlib
import hmac
import secrets
import time
from typing import Optional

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
    # Legacy v1 16-hex-salt$sha256 compatibility (flagged for rehash on login)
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


def create_access_token(user_id: int, role: str, institution_id: int) -> str:
    settings = get_settings()
    exp = int(time.time()) + settings.ACCESS_TOKEN_MINUTES * 60
    payload = {"sub": str(user_id), "role": role, "tid": institution_id, "exp": exp}
    if HAS_PYJWT:
        return pyjwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
    raw = f"{user_id}.{role}.{institution_id}.{exp}".encode()
    sig = hmac.new(settings.SECRET_KEY.encode(), raw, hashlib.sha256).hexdigest()
    return base64.urlsafe_b64encode(raw).decode() + "." + sig


def decode_access_token(token: str) -> Optional[dict]:
    settings = get_settings()
    if HAS_PYJWT:
        try:
            return pyjwt.decode(token, settings.SECRET_KEY, algorithms=["HS256"])
        except Exception:
            return None
    try:
        b64, sig = token.rsplit(".", 1)
        raw = base64.urlsafe_b64decode(b64.encode())
        expected = hmac.new(settings.SECRET_KEY.encode(), raw, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(sig, expected):
            return None
        uid, role, tid, exp = raw.decode().split(".")
        if int(exp) < int(time.time()):
            return None
        return {"sub": uid, "role": role, "tid": int(tid), "exp": int(exp)}
    except Exception:
        return None


def get_current_user(
    creds: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    from ..models.schema import User

    if creds is None or not creds.credentials:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Authentication required")
    payload = decode_access_token(creds.credentials)
    if not payload:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid or expired token")
    user = db.query(User).filter(User.id == int(payload["sub"]), User.is_active == True).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found")
    return user


def require_roles(*allowed_roles: str):
    def _dep(user=Depends(get_current_user)):
        if user.role not in allowed_roles:
            raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail="Insufficient permissions")
        return user
    return _dep
