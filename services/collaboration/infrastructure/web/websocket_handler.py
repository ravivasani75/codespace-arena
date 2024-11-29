from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict, Optional
from domain.services.session_service import SessionService
from domain.services.cursor_service import CursorService
from application.handlers.code_handler import CodeChangeHandler
from application.handlers.cursor_handler import CursorHandler
from application.interfaces.messaging import MessageBroadcaster
import logging

logger = logging.getLogger(__name__)

class WebSocketHandler:
    def __init__(self, session_service: SessionService, code_handler: CodeChangeHandler,
                 cursor_handler: CursorHandler, broadcaster: MessageBroadcaster,
                 cursor_service: CursorService):
        self.session_service = session_service
        self.code_handler = code_handler
        self.cursor_handler = cursor_handler
        self.broadcaster = broadcaster
        self.cursor_service = cursor_service
        self.message_handlers = {
            "code_change": self._handle_code_change,
            "cursor_update": self._handle_cursor_update,
            "selection_update": self._handle_selection_update,
            "language_change": self._handle_language_change
        }
    
    async def handle_connection(self, websocket: WebSocket, session_id: str):
        await websocket.accept()
        user_id = None
        
        try:
            # Wait for join message
            data = await websocket.receive_json()
            if data.get("type") != "join":
                await websocket.close()
                return
            
            # Handle join
            user_data = data.get("user", {})
            user = await self.session_service.add_user_to_session(session_id, user_data)
            user_id = user.id
            
            # Add connection
            await self.broadcaster.add_connection(session_id, user_id, websocket)
            
            # Initialize cursor if needed
            if not self.cursor_service.get_cursor(session_id, user_id):
                self.cursor_service.update_cursor(session_id, user_id, {
                    "position": {"lineNumber": 1, "column": 1},
                    "offset": 0
                })
            
            # Get all cursors for this session
            all_cursors = {}
            if session_id in self.cursor_service.user_cursors:
                all_cursors = {
                    uid: cursor.to_dict() 
                    for uid, cursor in self.cursor_service.user_cursors[session_id].items()
                }
            
            # Send initial state
            session = await self.session_service.get_session(session_id)
            await websocket.send_json({
                "type": "joined",
                "data": {
                    "session": session.to_dict() if session else None,
                    "user": user.to_dict(),
                    "users": [u.to_dict() for u in self.session_service.session_users.get(session_id, [])],
                    "cursors": all_cursors
                }
            })
            
            # Notify others
            await self.broadcaster.broadcast_to_session(
                session_id,
                {
                    "type": "user_joined",
                    "user": user.to_dict()
                },
                exclude_user_id=user_id
            )
            
            # Message loop
            while True:
                data = await websocket.receive_json()
                await self._route_message(session_id, user_id, data)
                
        except WebSocketDisconnect:
            logger.info(f"User {user_id} disconnected from session {session_id}")
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
        finally:
            if user_id:
                await self.broadcaster.remove_connection(session_id, user_id)
                await self.session_service.remove_user_from_session(session_id, user_id)
                self.cursor_service.remove_user_cursor(session_id, user_id)
                
                # Notify others about disconnect
                await self.broadcaster.broadcast_to_session(
                    session_id,
                    {
                        "type": "user_left",
                        "user_id": user_id
                    }
                )
    
    async def _route_message(self, session_id: str, user_id: str, data: Dict):
        msg_type = data.get("type")
        handler = self.message_handlers.get(msg_type)
        
        if handler:
            await handler(session_id, user_id, data)
        else:
            logger.warning(f"Unknown message type: {msg_type}")
    
    async def _handle_code_change(self, session_id: str, user_id: str, data: Dict):
        await self.code_handler.handle_code_change(session_id, user_id, data)
    
    async def _handle_cursor_update(self, session_id: str, user_id: str, data: Dict):
        session = await self.session_service.get_session(session_id)
        if session:
            await self.cursor_handler.handle_cursor_update(
                session_id, user_id, data.get("cursor", {}), session.code
            )
    
    async def _handle_selection_update(self, session_id: str, user_id: str, data: Dict):
        await self.broadcaster.broadcast_to_session(
            session_id,
            {
                "type": "selection_update",
                "user_id": user_id,
                "selection": data.get("selection", {})
            },
            exclude_user_id=user_id
        )
    
    async def _handle_language_change(self, session_id: str, user_id: str, data: Dict):
        session = await self.session_service.get_session(session_id)
        if session:
            session.language = data.get("language", session.language)
            await self.broadcaster.broadcast_to_session(
                session_id,
                {
                    "type": "language_change",
                    "language": session.language,
                    "user_id": user_id
                },
                exclude_user_id=user_id
            )
