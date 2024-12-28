import asyncio
import uuid
import time
from typing import Optional
import redis.asyncio as redis
import logging

logger = logging.getLogger(__name__)

class DistributedLock:
    """Redis-based distributed lock implementation using Redlock algorithm"""
    
    def __init__(self, redis_client: redis.Redis, key: str, 
                 ttl: int = 30000, retry_delay: float = 0.01):
        self.redis = redis_client
        self.key = f"lock:{key}"
        self.ttl = ttl  # milliseconds
        self.retry_delay = retry_delay
        self.identifier = str(uuid.uuid4())
        self._acquired = False
        self._lock_extension_task: Optional[asyncio.Task] = None
    
    async def __aenter__(self):
        await self.acquire() 
        return self
    
    async def __aexit__(self, exc_type, exc_val, exc_tb):
        await self.release()
    
    async def acquire(self, timeout: float = 10.0) -> bool:
        """Acquire the lock with timeout"""
        start_time = time.time()
        
        while time.time() - start_time < timeout:
            try:
                # Try to set lock with NX (only if not exists) and PX (expire time)
                acquired = await self.redis.set(
                    self.key, 
                    self.identifier, 
                    nx=True, 
                    px=self.ttl
                )
                
                if acquired:
                    self._acquired = True
                    # Start lock extension task to prevent expiry during long operations
                    self._lock_extension_task = asyncio.create_task(
                        self._extend_lock_periodically()
                    )
                    return True
                
            except Exception as e:
                logger.error(f"Error acquiring lock {self.key}: {e}")
            
            await asyncio.sleep(self.retry_delay)
        
        return False
    
    async def release(self):
        """Release the lock if we own it"""
        if not self._acquired:
            return
        
        # Cancel lock extension task
        if self._lock_extension_task:
            self._lock_extension_task.cancel()
            try:
                await self._lock_extension_task
            except asyncio.CancelledError:
                pass
        
        # Lua script to ensure we only delete our own lock
        lua_script = """
        if redis.call("get", KEYS[1]) == ARGV[1] then
            return redis.call("del", KEYS[1])
        else
            return 0
        end
        """
        
        try:
            await self.redis.eval(lua_script, 1, self.key, self.identifier)
            self._acquired = False
        except Exception as e:
            logger.error(f"Error releasing lock {self.key}: {e}")
    
    async def _extend_lock_periodically(self):
        """Extend lock TTL periodically to prevent expiry during long operations"""
        extension_interval = self.ttl / 3 / 1000  # Extend every 1/3 of TTL
        
        while self._acquired:
            try:
                await asyncio.sleep(extension_interval)
                
                # Only extend if we still own the lock
                lua_script = """
                if redis.call("get", KEYS[1]) == ARGV[1] then
                    return redis.call("pexpire", KEYS[1], ARGV[2])
                else
                    return 0
                end
                """
                
                extended = await self.redis.eval(
                    lua_script, 1, self.key, self.identifier, self.ttl
                )
                
                if not extended:
                    logger.warning(f"Failed to extend lock {self.key}")
                    self._acquired = False
                    break
                    
            except asyncio.CancelledError:
                break
            except Exception as e:
                logger.error(f"Error extending lock {self.key}: {e}")
                break


class LockManager:
    """Manages distributed locks for sessions"""
    
    def __init__(self, redis_client: redis.Redis):
        self.redis = redis_client
        self._locks = {}
    
    def get_lock(self, resource_id: str, ttl: int = 30000) -> DistributedLock:
        """Get or create a distributed lock for a resource"""
        if resource_id not in self._locks:
            self._locks[resource_id] = DistributedLock(
                self.redis, resource_id, ttl=ttl
            )
        return self._locks[resource_id]
    
    async def cleanup(self):
        """Cleanup all locks"""
        for lock in self._locks.values():
            if lock._acquired:
                await lock.release()
        self._locks.clear()
