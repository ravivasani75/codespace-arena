from dataclasses import dataclass
from typing import Dict

@dataclass
class CursorPosition:
    line_number: int = 1
    column: int = 1
    offset: int = 0
    
@dataclass
class Cursor:
    user_id: str
    position: CursorPosition
    
    def to_dict(self) -> Dict:
        return {
            "user_id": self.user_id,
            "position": {
                "lineNumber": self.position.line_number,
                "column": self.position.column
            },
            "offset": self.position.offset
        }
