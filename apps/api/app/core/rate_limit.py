"""Simple in-memory login rate limiter."""

from __future__ import annotations

from collections import defaultdict, deque
from datetime import UTC, datetime, timedelta


class LoginRateLimiter:
    """Track failed login attempts per normalized email."""

    def __init__(self, *, max_attempts: int, window_seconds: int) -> None:
        self.max_attempts = max_attempts
        self.window = timedelta(seconds=window_seconds)
        self._attempts: dict[str, deque[datetime]] = defaultdict(deque)

    def check_allowed(self, key: str) -> bool:
        """Return whether another attempt is allowed."""
        now = datetime.now(UTC)
        attempts = self._attempts[key]
        while attempts and now - attempts[0] > self.window:
            attempts.popleft()
        return len(attempts) < self.max_attempts

    def record_failure(self, key: str) -> None:
        """Record a failed login attempt."""
        self._attempts[key].append(datetime.now(UTC))

    def reset(self, key: str) -> None:
        """Reset attempts after successful login."""
        self._attempts.pop(key, None)


_login_rate_limiter: LoginRateLimiter | None = None


def get_login_rate_limiter(*, max_attempts: int, window_seconds: int) -> LoginRateLimiter:
    global _login_rate_limiter
    if _login_rate_limiter is None:
        _login_rate_limiter = LoginRateLimiter(
            max_attempts=max_attempts,
            window_seconds=window_seconds,
        )
    return _login_rate_limiter


def reset_login_rate_limiter() -> None:
    global _login_rate_limiter
    _login_rate_limiter = None
