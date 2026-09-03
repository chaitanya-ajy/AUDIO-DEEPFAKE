"""Rate limiting middleware for FastAPI.

Uses a fixed-window counter per IP/user. Falls back gracefully when
Redis or a dedicated store is unavailable (limit-checking just passes
through in that case so the service remains functional).
"""

import logging
import time
from typing import Callable, Optional, Dict, Any, Tuple

from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.types import ASGIApp

from config import Config

logger = logging.getLogger(__name__)


class RateLimiter:
    """Fixed-window rate limiter with per-IP and per-user counters."""

    def __init__(
        self,
        requests: int,
        window_seconds: int,
        key_func: Optional[Callable[[Request], str]] = None,
    ):
        self.requests = requests
        self.window_seconds = window_seconds
        self._store: Dict[str, Dict[str, Any]] = {}
        self.key_func = key_func or self._ip_key

    @staticmethod
    def _ip_key(request: Request) -> str:
        # Prefer real IP header (behind proxy/CDN)
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            ip = forwarded.split(",")[0].strip()
        else:
            # FastAPI/Starlette puts direct client IP here
            ip = request.client.host if request.client else "unknown"
        return ip

    @staticmethod
    def _user_key(request: Request) -> str:
        # Use JWT subject as the key if auth is present
        headers = request.headers
        auth = headers.get("Authorization", "")
        if auth.startswith("Bearer "):
            import jwt
            try:
                payload = jwt.decode(
                    auth.split(" ")[1],
                    os.environ.get(
                        "JWT_SECRET_KEY"
                    ),
                    algorithms=["HS256"],
                )
                sub = payload.get("sub", "unknown")
                return f"user:{sub}"
            except Exception:
                return RateLimiter._ip_key(request)
        return RateLimiter._ip_key(request)

    def check(self, key: str) -> Dict[str, Any]:
        """Check whether a request is allowed for *key*.

        Returns a dict with ``allowed``, ``remaining``, ``reset`` keys.
        """
        now = time.time()
        window_start = (now // self.window_seconds) * self.window_seconds
        entry = self._store.setdefault(key, {"count": 0, "window_start": window_start})

        # Reset if we've moved into a new window
        if entry["window_start"] < window_start:
            entry["count"] = 0
            entry["window_start"] = window_start

        entry["count"] += 1
        remaining = max(0, self.requests - entry["count"])
        reset_time = entry["window_start"] + self.window_seconds

        return {
            "allowed": entry["count"] <= self.requests,
            "remaining": remaining,
            "reset": reset_time,
            "count": entry["count"],
        }

    def check_request(self, request: Request) -> Optional[Dict[str, Any]]:
        """Run the check on an incoming request and return header info or None."""
        key = self.key_func(request)
        result = self.check(key)

        if not result["allowed"]:
            reset_timestamp = int(result["reset"])
            retry_after = max(
                1,
                reset_timestamp - int(time.time()),
            )
            return {
                "x-ratelimit-limit": self.requests,
                "x-ratelimit-remaining": result["remaining"],
                "x-ratelimit-reset": reset_timestamp,
                "x-ratelimit-retry-after": retry_after,
            }

        return {
            "x-ratelimit-limit": self.requests,
            "x-ratelimit-remaining": result["remaining"],
            "x-ratelimit-reset": result["reset"],
        }


class RateLimitMiddleware(BaseHTTPMiddleware):
    """FastAPI middleware that adds rate limit headers to responses."""

    def __init__(
        self,
        app: ASGIApp,
        global_limit: int = 100,
        global_window: int = 60,
        per_route: Optional[Dict[str, Tuple[int, int]]] = None,
    ):
        super().__init__(app)
        self.global_limiter = RateLimiter(global_limit, global_window)
        self.per_route = per_route or {}

    async def dispatch(self, request: Request, call_next) -> Response:
        # Determine per-route limits
        route_key = request.url.path
        route_limits = self.per_route.get(route_key)

        if route_limits:
            limit, window = route_limits
            limiter = RateLimiter(limit, window)
            result = limiter.check_request(request)
        else:
            result = self.global_limiter.check_request(request)

        response = await call_next(request)

        # Add rate limit headers to all responses
        if result:
            response.headers["X-RateLimit-Limit"] = str(
                result.get("x-ratelimit-limit", self.global_limiter.requests)
            )
            response.headers["X-RateLimit-Remaining"] = str(
                result.get("x-ratelimit-remaining", 0)
            )
            response.headers["X-RateLimit-Reset"] = str(
                int(result.get("x-ratelimit-reset", time.time() + self.global_limiter.window_seconds))
            )

        # Handle 429 Too Many Requests
        if not result.get("allowed", True):
            retry_after = result.get(
                "x-ratelimit-retry-after", 60
            )
            response.status_code = 429
            response.headers["Retry-After"] = str(retry_after)

        return response