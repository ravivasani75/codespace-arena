from typing import Dict, Optional
from domain.models.cursor import Cursor, CursorPosition
from domain.ot_types import CursorTransformer, TextOperation, offset_to_position, position_to_offset

class CursorService:
    def __init__(self):
        self.user_cursors: Dict[str, Dict[str, Cursor]] = {}
    
    def get_cursor(self, session_id: str, user_id: str) -> Optional[Cursor]:
        session_cursors = self.user_cursors.get(session_id, {})
        return session_cursors.get(user_id)
    
    def update_cursor(self, session_id: str, user_id: str, cursor_data: Dict) -> Cursor:
        position = cursor_data.get("position", {})
        cursor = Cursor(
            user_id=user_id,
            position=CursorPosition(
                line_number=position.get("lineNumber", 1),
                column=position.get("column", 1),
                offset=cursor_data.get("offset", 0)
            )
        )
        
        if session_id not in self.user_cursors:
            self.user_cursors[session_id] = {}
        
        self.user_cursors[session_id][user_id] = cursor
        return cursor
    
    def transform_cursors(self, session_id: str, operation: TextOperation, 
                         operating_user_id: str, new_code: str) -> Dict[str, Dict]:
        transformed_cursors = {}
        session_cursors = self.user_cursors.get(session_id, {})
        
        for user_id, cursor in session_cursors.items():
            try:
                transformed = CursorTransformer.transform_cursor(
                    {"offset": cursor.position.offset},
                    operation,
                    is_own_operation=(user_id == operating_user_id)
                )
                
                new_offset = max(0, min(transformed["offset"], len(new_code)))
                position = offset_to_position(new_code, new_offset)
                
                # Update stored cursor
                cursor.position.offset = new_offset
                cursor.position.line_number = position["lineNumber"]
                cursor.position.column = position["column"]
                
                transformed_cursors[user_id] = cursor.to_dict()
                
            except Exception:
                # Log error but don't fail the operation
                pass
        
        return transformed_cursors
    
    def remove_user_cursor(self, session_id: str, user_id: str) -> None:
        if session_id in self.user_cursors:
            self.user_cursors[session_id].pop(user_id, None)
