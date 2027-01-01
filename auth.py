"""Authentication utilities — password hashing + JWT."""

import os
from datetime import datetime, timedelta, timezone

import jwt
from passlib.context import CryptContext

SECRET_KEY = os.getenv("SECRET_KEY", "")
if not SECRET_KEY:
    raise RuntimeError("The SECRET_KEY environment variable is not set")

ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 30
MAX_PASSWORD_BYTES = 72  # bcrypt ignores everything after this

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def is_supported_password(password: str) -> bool:
    """Check that bcrypt can use the whole password."""
    return len(password.encode()) <= MAX_PASSWORD_BYTES and "\0" not in password


def hash_password(password: str) -> str:
    """Hash a password with bcrypt."""
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plain password against a hash."""
    return is_supported_password(plain) and pwd_context.verify(plain, hashed)


def create_access_token(data: dict, expires_delta: timedelta | None = None) -> str:
    """Create a JWT access token."""
    to_encode = data.copy()
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode["exp"] = expire
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT. Raises jwt.PyJWTError if invalid."""
    return jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])