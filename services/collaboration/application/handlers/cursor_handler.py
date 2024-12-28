from typing import Dict
from domain.events.session_events import CursorUpdated
from application.interfaces.messaging import MessageBroadcaster
from application.interfaces.event_bus import EventBus
from domain.ot_types import position_to_offset

class CursorHandler: 
    def __init__(self, cursor_service, broadcaster: MessageBroadcaster, 
                 event_bus: EventBus):
        self.cursor_service = cursor_service
        self.broadcaster = broadcaster
        self.event_bus = event_bus
    
    async def handle_cursor_update(self, session_id: str, user_id: str, 
                                 cursor_data: Dict, current_code: str) -> None:
        # Convert position to offset
        if "position" in cursor_data:
            pos = cursor_data["position"]
            cursor_data["offset"] = position_to_offset(
                current_code,
                max(1, pos.get("lineNumber", 1)),
                max(1, pos.get("column", 1))
            )
        
        # Update cursor
        if hasattr(self.cursor_service, 'update_cursor'):
            # Check if it's async
            import asyncio
            import inspect
            
            if inspect.iscoroutinefunction(self.cursor_service.update_cursor):
                cursor = await self.cursor_service.update_cursor(session_id, user_id, cursor_data)
            else:
                cursor = self.cursor_service.update_cursor(session_id, user_id, cursor_data)
        else:
            raise AttributeError("Cursor service missing update_cursor method")
        
        # Broadcast update
        await self.broadcaster.broadcast_to_session(session_id, {
            "type": "cursor_update",
            "cursor": cursor.to_dict()
        }, exclude_user_id=user_id)
        
        # Publish event
        await self.event_bus.publish(CursorUpdated(
            session_id=session_id,
            user_id=user_id,
            cursor_data=cursor.to_dict()
        ))

# Async-compatible cursor handler
class AsyncCursorHandler(CursorHandler):
    """Cursor handler that works with async cursor service"""
    
    async def handle_cursor_update(self, session_id: str, user_id: str, 
                                 cursor_data: Dict, current_code: str) -> None:
        # Convert position to offset
        if "position" in cursor_data:
            pos = cursor_data["position"]
            cursor_data["offset"] = position_to_offset(
                current_code,
                max(1, pos.get("lineNumber", 1)),
                max(1, pos.get("column", 1))
            )
        
        # Update cursor (async)
        cursor = await self.cursor_service.update_cursor(session_id, user_id, cursor_data)
        
        # Broadcast update
        await self.broadcaster.broadcast_to_session(session_id, {
            "type": "cursor_update",
            "cursor": cursor.to_dict()
        }, exclude_user_id=user_id)
        
        # Publish event
        await self.event_bus.publish(CursorUpdated(
            session_id=session_id,
            user_id=user_id,
            cursor_data=cursor.to_dict()
        ))
