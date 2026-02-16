"""Rate limiting system using Redis."""

import time
from typing import Optional
from redis.asyncio import Redis


class RateLimiter:
    """Rate limiter using sliding window in Redis."""

    def __init__(self, redis: Redis):
        """Initialize rate limiter with Redis connection."""
        self.redis = redis

    async def check_rate_limit(
        self,
        key: str,
        limit: int = 5,
        window: int = 60
    ) -> tuple[bool, Optional[int]]:
        """
        Check if action is rate limited.
        
        Args:
            key: Unique key for this rate limit (e.g., "user:123:message")
            limit: Maximum number of actions allowed
            window: Time window in seconds
        
        Returns:
            Tuple of (is_allowed, seconds_to_wait)
        """
        now = time.time()
        window_start = now - window
        
        # Redis key for this rate limit
        redis_key = f"ratelimit:{key}"
        
        pipe = self.redis.pipeline()
        
        # Remove old entries outside the window
        pipe.zremrangebyscore(redis_key, 0, window_start)
        
        # Count current entries in window
        pipe.zcard(redis_key)
        
        # Add current timestamp
        pipe.zadd(redis_key, {str(now): now})
        
        # Set expiry
        pipe.expire(redis_key, window + 10)
        
        results = await pipe.execute()
        current_count = results[1]
        
        if current_count >= limit:
            # Get oldest entry to calculate wait time
            oldest = await self.redis.zrange(redis_key, 0, 0, withscores=True)
            if oldest:
                wait_time = int(window - (now - oldest[0][1])) + 1
                return False, wait_time
            return False, window
        
        return True, None

    async def reset_rate_limit(self, key: str):
        """Reset rate limit for a key."""
        redis_key = f"ratelimit:{key}"
        await self.redis.delete(redis_key)
