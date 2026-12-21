"""Single-administrator authentication, CSRF tokens and login throttling."""

import hmac
import secrets
import threading
import time
from collections import deque
from urllib.parse import urlparse

from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerificationError, VerifyMismatchError
from fastapi import Request

_hasher = PasswordHasher()  # Argon2id with the library's recommended parameters
# Verified against when the username is wrong, so timing does not reveal valid usernames.
_DUMMY_HASH = _hasher.hash(secrets.token_urlsafe(16))

SESSION_ADMIN_KEY = "admin"
SESSION_CSRF_KEY = "csrf"
SESSION_FLASH_KEY = "flash"
CSRF_FIELD = "csrf_token"


def hash_password(password: str) -> str:
    return _hasher.hash(password)


def verify_credentials(username: str, password: str, expected_username: str, password_hash: str | None) -> bool:
    if not password_hash:
        return False
    username_ok = hmac.compare_digest(username.encode(), expected_username.encode())
    try:
        password_ok = _hasher.verify(password_hash if username_ok else _DUMMY_HASH, password)
    except (VerifyMismatchError, VerificationError, InvalidHashError):
        password_ok = False
    return username_ok and password_ok


class LoginThrottle:
    """Locks login for a key after too many recent failures (in-memory, single process)."""

    def __init__(self, max_failures: int, window_seconds: int):
        self.max_failures = max_failures
        self.window = window_seconds
        self._failures: dict[str, deque[float]] = {}
        self._lock = threading.Lock()

    def _recent(self, key: str, now: float) -> deque[float]:
        q = self._failures.setdefault(key, deque())
        while q and now - q[0] > self.window:
            q.popleft()
        return q

    def retry_after(self, key: str, now: float | None = None) -> int:
        """Seconds until login is allowed again (0 = allowed)."""
        now = time.monotonic() if now is None else now
        with self._lock:
            q = self._recent(key, now)
            if len(q) < self.max_failures:
                return 0
            return max(1, int(self.window - (now - q[0])))

    def record_failure(self, key: str, now: float | None = None) -> None:
        now = time.monotonic() if now is None else now
        with self._lock:
            self._recent(key, now).append(now)

    def reset(self, key: str) -> None:
        with self._lock:
            self._failures.pop(key, None)


def client_key(request: Request) -> str:
    return request.client.host if request.client else "unknown"


# ---------------------------------------------------------------- session helpers


def current_admin(request: Request) -> str | None:
    return request.session.get(SESSION_ADMIN_KEY)


def csrf_token(request: Request) -> str:
    token = request.session.get(SESSION_CSRF_KEY)
    if not token:
        token = secrets.token_urlsafe(32)
        request.session[SESSION_CSRF_KEY] = token
    return token


def csrf_valid(request: Request, submitted: str | None) -> bool:
    expected = request.session.get(SESSION_CSRF_KEY)
    return bool(expected and submitted) and hmac.compare_digest(expected, submitted)


def flash(request: Request, message: str) -> None:
    request.session[SESSION_FLASH_KEY] = message


def pop_flash(request: Request) -> str | None:
    return request.session.pop(SESSION_FLASH_KEY, None)


def safe_next(target: str | None) -> str:
    """Only allow local redirect targets (prevents open redirects such as //evil.example)."""
    if not target or not target.startswith("/") or target.startswith("//") or "\\" in target:
        return "/"
    parsed = urlparse(target)
    if parsed.scheme or parsed.netloc:
        return "/"
    return target


class LoginRequired(Exception):
    """Raised by require_admin; handled in main (redirect for GET, 403 otherwise)."""


def require_admin(request: Request) -> str:
    admin = current_admin(request)
    if not admin:
        raise LoginRequired()
    return admin
