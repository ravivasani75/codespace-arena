from pydantic_settings import BaseSettings
from functools import lru_cache
import os

class Settings(BaseSettings):
    # API Configuration
    api_host: str = "0.0.0.0"
    api_port: int = 8002
    api_title: str = "CodeSpace Arena AI Service"
    
    # OpenAI Configuration
    openai_api_key: str = ""
    openai_model: str = "gpt-4o-mini"
    openai_max_tokens: int = 800
    openai_temperature: float = 0.3
    
    # Redis Configuration
    redis_url: str = "redis://redis:6379"
    cache_ttl: int = 7200  # 2 hours
    
    # Service Configuration
    max_issues_per_analysis: int = 5
    request_timeout: int = 30
    
    def __init__(self, **kwargs):
        super().__init__(**kwargs)

        if not self.openai_api_key:
            self.openai_api_key = os.getenv("OPENAI_API_KEY", "")
        if self.redis_url == "redis://redis:6379":
            self.redis_url = os.getenv("REDIS_URL", "redis://redis:6379")
    
    class Config:
        env_file = ".env"
        env_prefix = "AI_"

@lru_cache()
def get_settings():
    return Settings()
