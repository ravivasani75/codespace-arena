from dataclasses import dataclass, field
from datetime import datetime
from typing import Dict

@dataclass
class OperationHistory:
    operation: Dict  # TextOperation.to_dict()
    version: int
    user_id: str
    timestamp: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict:
        return {
            "operation": self.operation,
            "version": self.version,
            "user_id": self.user_id,
            "timestamp": self.timestamp.isoformat()
        }
