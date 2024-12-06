from typing import Optional, Any, Dict
from datetime import datetime, timedelta
from application.interfaces.cache import Cache
import asyncio

class MemoryCache(Cache):
    """In-memory cache for development/testing"""
    
    def __init__(self):
        self.cache: Dict[str, tuple[Any, datetime]] = {}
        self.lock = asyncio.Lock()
    
    async def get(self, key: str) -> Optional[Any]:
        """Get value from cache"""
        async with self.lock:
            if key in self.cache:
                value, expiry = self.cache[key]
                if expiry > datetime.now():
                    return value
                else:
                    del self.cache[key]
        return None
    
    async def set(self, key: str, value: Any, ttl: Optional[int] = None) -> None:
        """Set value in cache"""
        async with self.lock:
            expiry = datetime.now() + timedelta(seconds=ttl or 3600)
            self.cache[key] = (value, expiry)
    
    async def delete(self, key: str) -> None:
        """Delete value from cache"""
        async with self.lock:
            self.cache.pop(key, None)
