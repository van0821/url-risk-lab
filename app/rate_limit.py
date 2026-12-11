import math
import time

RATE_LIMIT_MAX_REQUESTS = 5
RATE_LIMIT_WINDOW_SECONDS = 60

# MVP 限流只在单个 Python 进程内生效；多进程部署需要共享存储或网关。
_buckets: dict[str, tuple[float, int]] = {}


def reset_rate_limit() -> None:
    _buckets.clear()


def check_rate_limit(client_key: str) -> tuple[bool, int]:
    now = time.monotonic()
    window_start, count = _buckets.get(client_key, (now, 0))

    if now - window_start >= RATE_LIMIT_WINDOW_SECONDS:
        window_start = now
        count = 0

    if count >= RATE_LIMIT_MAX_REQUESTS:
        retry_after = max(
            1,
            math.ceil(
                window_start + RATE_LIMIT_WINDOW_SECONDS - now
            ),
        )
        return False, retry_after

    count += 1
    _buckets[client_key] = (window_start, count)
    return True, 0
