from dataclasses import dataclass
from typing import Dict, Any, Optional
from datetime import datetime

@dataclass
class ExecutionRequest:
    code: str
    language: str
    timeout: int = 5
    memory_limit: str = "256m"
    
@dataclass
class ExecutionResult:
    success: bool
    output: str
    error: str
    execution_time: float
    memory_usage: Dict[str, Any]
    started_at: datetime
    completed_at: datetime
    
@dataclass 
class ExecutionStats:
    memory_mb: float
    cpu_percent: float
    memory_limit_mb: float
