"""Redis connection manager."""

from redis.asyncio import Redis, ConnectionPool
from app.config import settings
import logging

logger = logging.getLogger(__name__)


class RedisManager:
    """Redis connection manager."""

    def __init__(self):
        """Initialize Redis manager."""
        self.pool: ConnectionPool = None
        self.client: Redis = None

    async def connect(self):
        """Connect to Redis."""
        self.pool = ConnectionPool.from_url(
            settings.REDIS_URL,
            decode_responses=True,
            max_connections=10
        )
        self.client = Redis(connection_pool=self.pool)
        
        # Test connection
        await self.client.ping()
        logger.info("Redis connected")

    async def close(self):
        """Close Redis connection."""
        if self.client:
            await self.client.close()
            await self.pool.disconnect()
            logger.info("Redis connection closed")

    def get_client(self) -> Redis:
        """Get Redis client."""
        return self.client


# Global Redis manager
redis_manager = RedisManager()
