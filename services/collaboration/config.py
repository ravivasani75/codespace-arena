import os
from dataclasses import dataclass

@dataclass
class Config:
    redis_url: str = os.getenv("REDIS_URL", "redis://redis:6379")
    enable_redis: bool = os.getenv("ENABLE_REDIS", "true").lower() == "true"
    port: int = int(os.getenv("PORT", "8001"))
    host: str = os.getenv("HOST", "0.0.0.0")
