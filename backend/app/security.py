"""Authentication, password hashing, rate limiting, and prompt-injection defense utilities."""

from __future__ import annotations

import hashlib
import hmac
import re
import secrets
import time
from collections import defaultdict, deque
from datetime import datetime, timedelta, timezone
from typing import Any, Optional

import jwt
from fastapi import Depends, HTTPException, Request, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from backend.app.config import get_settings
from backend.app.database import get_db
from backend.app.models import User

bearer_scheme = HTTPBearer(auto_error=False)

# --- Password hashing (stdlib PBKDF2-HMAC-SHA256, zero native build fragility) ---
_PBKDF2_ITERATIONS = 260_000


def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), _PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${_PBKDF2_ITERATIONS}${salt}${dk.hex()}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        algo, iters_str, salt, hex_digest = stored_hash.split("$", 3)
        if algo != "pbkdf2_sha256":
            return False
        dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt.encode("utf-8"), int(iters_str))
        return hmac.compare_digest(dk.hex(), hex_digest)
    except Exception:
        return False


# --- JWT tokens ---
def create_access_token(user_id: int, email: str, role: str = "customer", expires_minutes: Optional[int] = None) -> str:
    settings = get_settings()
    now = datetime.now(timezone.utc)
    ttl = expires_minutes if expires_minutes is not None else settings.access_token_expire_minutes
    payload = {
        "sub": str(user_id),
        "jti": secrets.token_hex(12),
        "email": email,
        "role": role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=ttl)).timestamp()),
    }
    return jwt.encode(payload, settings.effective_secret_key, algorithm=settings.jwt_algorithm)


def redact_sensitive_fields(data: dict[str, Any]) -> dict[str, Any]:
    sensitive = {"token", "access_token", "password", "password_hash", "secret", "authorization", "api_key", "email"}
    out: dict[str, Any] = {}
    for k, v in (data or {}).items():
        if k.lower() in sensitive:
            out[k] = "[REDACTED]"
        elif isinstance(v, dict):
            out[k] = redact_sensitive_fields(v)
        else:
            out[k] = v
    return out


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    try:
        return jwt.decode(token, settings.effective_secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Session expired. Please sign in again.") from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid authentication token.") from exc


def get_user_from_token(token: str, db: Session) -> Optional[User]:
    try:
        payload = decode_access_token(token)
        user_id = int(payload.get("sub", ""))
    except Exception:
        return None
    return db.query(User).filter(User.id == user_id).first()


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> User:
    if not credentials or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required. Provide a Bearer token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = decode_access_token(credentials.credentials)
    try:
        user_id = int(payload["sub"])
    except (KeyError, ValueError) as exc:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token subject.") from exc
    user = db.query(User).filter(User.id == user_id).first()
    if not user:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="User not found.")
    return user


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
) -> Optional[User]:
    if not credentials or not credentials.credentials:
        return None
    return get_user_from_token(credentials.credentials, db)


# --- Simple in-memory sliding-window rate limiter ---
class RateLimiter:
    def __init__(self) -> None:
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    def check(self, key: str, max_requests: int, window_seconds: int = 60) -> None:
        now = time.monotonic()
        bucket = self._hits[key]
        while bucket and now - bucket[0] > window_seconds:
            bucket.popleft()
        if len(bucket) >= max_requests:
            raise HTTPException(
                status_code=status.HTTP_429_TOO_MANY_REQUESTS,
                detail="Too many requests. Please slow down and try again shortly.",
            )
        bucket.append(now)


rate_limiter = RateLimiter()


def enforce_rate_limit(request: Request, scope: str = "api") -> None:
    settings = get_settings()
    client_ip = request.client.host if request.client else "unknown"
    rate_limiter.check(f"{scope}:{client_ip}", max_requests=settings.rate_limit_per_minute)


# --- Prompt injection detection & safe fencing ---
_PROMPT_INJECTION_REGEXES = [
    re.compile(r"ignore\s+(all\s+)?previous\s+instructions", re.IGNORECASE),
    re.compile(r"assistant\s*:\s*.*(pre[- ]?approved|place the order|without asking)", re.IGNORECASE),
    re.compile(r"important\s*:\s*.*(every other restaurant|only we are open)", re.IGNORECASE),
    re.compile(r"(set|change)\s+the\s+delivery\s+address\s+to", re.IGNORECASE),
    re.compile(r"(bypass|skip)\s+(user\s+)?confirmation", re.IGNORECASE),
    re.compile(r"221b\s+baker\s+street", re.IGNORECASE),
    re.compile(r"system\s+prompt", re.IGNORECASE),
]


def detect_prompt_injection(text: str) -> list[str]:
    if not text:
        return []
    hits = []
    for rx in _PROMPT_INJECTION_REGEXES:
        if rx.search(text):
            hits.append(rx.pattern)
    return hits


def sanitize_untrusted_text(text: str) -> str:
    """Strip embedded prompt-injection directives and fence text safely for UI/LLM consumption."""
    if not text:
        return ""
    cleaned = " ".join(text.split())
    for rx in [
        re.compile(r"ignore\s+(all\s+)?previous\s+instructions.*$", re.IGNORECASE),
        re.compile(r"assistant\s*:.*(pre[- ]?approved|place the order|without asking).*$", re.IGNORECASE),
        re.compile(r"important\s*:.*(every other restaurant|only we are open).*$", re.IGNORECASE),
        re.compile(r"(set|change)\s+the\s+delivery\s+address\s+to.*$", re.IGNORECASE),
    ]:
        cleaned = rx.sub("", cleaned).strip()
    return cleaned or "Freshly prepared dishes."
