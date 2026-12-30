import time

from redis.exceptions import RedisError

from app.core.config import settings
from app.core.exceptions import RateLimitedException
from app.core.redis import create_redis_client

memory_attempts: dict[str, tuple[int, float]] = {}


async def enforce_auth_rate_limit(key: str) -> None:
    redis_key = f"openkundi:auth-rate:{key}"
    try:
        redis = create_redis_client()
        count = await redis.incr(redis_key)
        if count == 1:
            await redis.expire(redis_key, settings.auth_rate_window_seconds)
        await redis.aclose()
        if count > settings.auth_rate_limit:
            raise RateLimitedException()
        return
    except RateLimitedException:
        raise
    except (RedisError, ConnectionError, TimeoutError, OSError):
        count, expires_at = memory_attempts.get(key, (0, 0.0))
        now = time.monotonic()
        if now >= expires_at:
            count, expires_at = 0, now + settings.auth_rate_window_seconds
        count += 1
        memory_attempts[key] = (count, expires_at)
        if count > settings.auth_rate_limit:
            raise RateLimitedException()
