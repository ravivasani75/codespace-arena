from typing import Dict, Optional
from domain.models.cursor import Cursor, CursorPosition
from domain.ot_types import CursorTransformer, TextOperation, offset_to_position
from infrastructure.storage.distributed_redis_storage import DistributedRedisStorage
import logging

logger = logging.getLogger(__name__)

class DistributedCursorService:
    """Cursor service that uses Redis for distributed state"""
    
    def __init__(self, storage: DistributedRedisStorage):
        self.storage = storage
    
    async def get_cursor(self, session_id: str, user_id: str) -> Optional[Cursor]:
        """Get cursor from Redis"""
        return await self.storage.get_cursor(session_id, user_id)
    
    async def update_cursor(self, session_id: str, user_id: str, 
                          cursor_data: Dict) -> Cursor:
        """Update cursor position in Redis"""
        position = cursor_data.get("position", {})
        cursor = Cursor(
            user_id=user_id,
            position=CursorPosition(
                line_number=position.get("lineNumber", 1),
                column=position.get("column", 1),
                offset=cursor_data.get("offset", 0)
            )
        )
        
        # Save to Redis
        await self.storage.save_cursor(session_id, cursor)
        
        return cursor
    
    async def transform_cursors(self, session_id: str, operation: TextOperation,
                              operating_user_id: str, new_code: str) -> Dict[str, Dict]:
        """Transform all cursors for a session based on operation"""
        transformed_cursors = {}
        
        # Get all cursors from Redis
        cursors = await self.storage.get_all_cursors(session_id)
        
        for user_id, cursor in cursors.items():
            try:
                # Transform cursor position
                transformed = CursorTransformer.transform_cursor(
                    {"offset": cursor.position.offset},
                    operation,
                    is_own_operation=(user_id == operating_user_id)
                )
                
                # Ensure cursor stays within document bounds
                new_offset = max(0, min(transformed["offset"], len(new_code)))
                position = offset_to_position(new_code, new_offset)
                
                # Update cursor position
                cursor.position.offset = new_offset
                cursor.position.line_number = position["lineNumber"]
                cursor.position.column = position["column"]
                
                # Save updated cursor back to Redis
                await self.storage.save_cursor(session_id, cursor)
                
                transformed_cursors[user_id] = cursor.to_dict()
                
            except Exception as e:
                logger.error(f"Error transforming cursor for user {user_id}: {e}")
        
        return transformed_cursors
    
    async def remove_user_cursor(self, session_id: str, user_id: str) -> None:
        """Remove user cursor from Redis"""
        await self.storage.remove_cursor(session_id, user_id)
    
    async def get_all_cursors(self, session_id: str) -> Dict[str, Cursor]:
        """Get all cursors for a session"""
        return await self.storage.get_all_cursors(session_id)
    
    async def initialize_cursor(self, session_id: str, user_id: str) -> Cursor:
        """Initialize cursor at document start"""
        cursor = Cursor(
            user_id=user_id,
            position=CursorPosition(line_number=1, column=1, offset=0)
        )
        await self.storage.save_cursor(session_id, cursor)
        return cursor
