from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Dict, Optional
import uuid

@dataclass
class Session:
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    created_at: datetime = field(default_factory=datetime.utcnow)
    code: str = ""
    language: str = "python"
    version: int = 0
    
    def to_dict(self) -> Dict:
        return {
            "id": self.id,
            "created_at": self.created_at.isoformat(),
            "code": self.code,
            "language": self.language,
            "version": self.version
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'Session':
        return cls(
            id=data["id"],
            created_at=datetime.fromisoformat(data["created_at"]),
            code=data.get("code", ""),
            language=data.get("language", "python"),
            version=data.get("version", 0)
        )
