import os
from dataclasses import dataclass
import uuid 

@dataclass
class Config:
    redis_url: str = os.getenv("REDIS_URL", "redis://redis:6379")
    enable_redis: bool = os.getenv("ENABLE_REDIS", "true").lower() == "true"
    port: int = int(os.getenv("PORT", "8001"))
    host: str = os.getenv("HOST", "0.0.0.0")
    instance_id: str = os.getenv("INSTANCE_ID", f"instance-{uuid.uuid4().hex[:8]}")
    snapshot_interval: int = int(os.getenv("SNAPSHOT_INTERVAL", "100"))
    
    instance_id: str = os.getenv("INSTANCE_ID", f"instance-{uuid.uuid4().hex[:8]}")
    snapshot_interval: int = int(os.getenv("SNAPSHOT_INTERVAL", "100"))

    redis_pool_size: int = int(os.getenv("REDIS_POOL_SIZE", "20"))
    lock_ttl: int = int(os.getenv("LOCK_TTL", "30000"))  # milliseconds
    operation_history_limit: int = int(os.getenv("OPERATION_HISTORY_LIMIT", "1000"))