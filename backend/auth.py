"""Authentication and role-based authorization utilities (JWT + bcrypt)."""

from datetime import datetime, timedelta, timezone
import os

import bcrypt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

from database import get_connection

JWT_SECRET = os.getenv("JWT_SECRET", "dev-hr-onboarding-secret-key")
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
VALID_ROLES = {"HR", "IT", "Manager", "Finance", "Employee"}

_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
_bearer_scheme = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    """Hash a plaintext password using passlib[bcrypt], falling back to bcrypt on errors."""
    try:
        return _pwd_context.hash(password)
    except Exception:
        return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against its stored bcrypt hash."""
    try:
        return _pwd_context.verify(plain_password, hashed_password)
    except Exception:
        try:
            return bcrypt.checkpw(
                plain_password.encode("utf-8"),
                hashed_password.encode("utf-8"),
            )
        except Exception:
            return False


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Create a signed JWT access token with a 60-minute default expiry."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode.update({"exp": expire})
    return jwt.encode(to_encode, JWT_SECRET, algorithm=ALGORITHM)


def _unauthorized_exception() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> dict:
    """Validate the Bearer JWT token and return the authenticated user row."""
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized_exception()

    token = credentials.credentials
    try:
        payload = jwt.decode(token, JWT_SECRET, algorithms=[ALGORITHM])
        email = payload.get("sub")
        if not email:
            raise _unauthorized_exception()
    except JWTError:
        raise _unauthorized_exception()

    with get_connection() as conn:
        row = conn.execute(
            """
            SELECT user_id, name, email, role, employee_id
            FROM users
            WHERE email = ?
            """,
            (email,),
        ).fetchone()

    if row is None or row["role"] not in VALID_ROLES:
        raise _unauthorized_exception()

    return dict(row)


def require_roles(*roles: str):
    """Dependency factory allowing access only to users whose role is in `roles`."""

    def _role_checker(current_user: dict = Depends(get_current_user)) -> dict:
        if current_user["role"] not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Not allowed",
            )
        return current_user

    return _role_checker
