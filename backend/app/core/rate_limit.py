"""Small in-memory per-IP limiter. Suitable for a single server instance."""

import time
from collections import defaultdict, deque

from starlette.requests import Request

from app.config import get_settings
from app.core.exceptions import AppError

_buckets: dict[str, deque[float]] = defaultdict(deque)


def _client_key(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for", "")
    if forwarded:
        return forwarded.split(",")[0].strip()
    if request.client:
        return request.client.host
    return "unknown"


def enforce_rate_limit(request: Request, bucket: str) -> None:
    settings = get_settings()
    limit = settings.rate_limit_per_minute
    if limit <= 0:
        return

    now = time.monotonic()
    key = f"{bucket}:{_client_key(request)}"
    hits = _buckets[key]
    window_start = now - 60
    while hits and hits[0] < window_start:
        hits.popleft()
    if len(hits) >= limit:
        raise AppError(
            "Too many requests. Please wait a minute and try again.",
            status_code=429,
            code="rate_limited",
        )
    hits.append(now)


def reset_rate_limits() -> None:
    _buckets.clear()
