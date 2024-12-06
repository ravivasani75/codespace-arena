import json
from typing import Optional, Any
import redis.asyncio as redis
from application.interfaces.cache import Cache
from config import get_settings
import logging

logger = logging.getLogger(__name__)

class RedisCache(Cache):
    def __init__(self):
        self.settings = get_settings()
        self.client: Optional[redis.Redis] = None
        self.default_ttl = self.settings.cache_ttl
    
    async def connect(self):
        """Connect to Redis"""
        try:
            self.client = await redis.from_url(self.settings.redis_url)
            await self.client.ping()
            logger.info("Connected to Redis")
        except Exception as e:
            logger.warning(f"Redis connection failed: {e}")
            self.client = None
    
    async def disconnect(self):
        """Disconnect from Redis"""
        if self.client:
            await self.client.close()
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        if not self.client:
            return None
        
        try:
            value = await self.client.get(key)
            if value:
                return json.loads(value)
        except Exception as e:
            logger.error(f"Cache get error: {e}")
        
        return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set value in cache"""
        if not self.client:
            return
        
        try:
            ttl = ttl or self.default_ttl
            await self.client.set(
                key,
                json.dumps(value),
                ex=ttl
            )
        except Exception as e:
            logger.error(f"Cache set error: {e}")
    
    async def delete(self, key: str) -> None:
        """Delete value from cache"""
        if not self.client:
            return
        
        try:
            await self.client.delete(key)
        except Exception as e:
            logger.error(f"Cache delete error: {e}")
