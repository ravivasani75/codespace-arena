from typing import List, Dict
from pydantic_settings import BaseSettings
from domain.models.language import LanguageConfig

class Settings(BaseSettings):
    # Docker settings
    docker_socket: str = "unix://var/run/docker.sock"
    docker_pool_size: int = 10
    docker_timeout: int = 30
    
    # Execution settings
    default_timeout: int = 5
    default_memory_limit: str = "256m"
    max_concurrent_executions: int = 50
    
    # Language configurations
    @property
    def language_configs(self) -> List[LanguageConfig]:
        return [
            LanguageConfig(
                name="python",
                image="python:3.11-slim",
                command="python",
                file_extension=".py",
                version="3.11"
            ),
            LanguageConfig(
                name="javascript",
                image="node:18-alpine",
                command="node",
                file_extension=".js",
                version="18"
            ),
            LanguageConfig(
                name="go",
                image="golang:1.21-alpine",
                command="go run",
                file_extension=".go",
                version="1.21"
            )
        ]
    
    class Config: 
        env_prefix = "EXECUTOR_"

settings = Settings()
