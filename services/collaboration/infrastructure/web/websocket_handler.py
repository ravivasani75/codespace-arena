from fastapi import WebSocket, WebSocketDisconnect
from typing import Dict
import logging

logger = logging.getLogger(__name__)

# Base class for backward compatibility
class WebSocketHandler:
    """Base WebSocket handler - kept for backward compatibility"""
    pass

# Distributed WebSocket handler
class DistributedWebSocketHandler(WebSocketHandler):
    """WebSocket handler for distributed collaboration"""
    
    def __init__(self, session_service, code_handler, cursor_handler, 
                 broadcaster, cursor_service):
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
        """Handle WebSocket connection for a user"""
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
            
            # Add connection to broadcaster
            await self.broadcaster.add_connection(session_id, user_id, websocket)
            
            # Initialize cursor if not exists
            existing_cursor = await self.cursor_service.get_cursor(session_id, user_id)
            if not existing_cursor:
                await self.cursor_service.initialize_cursor(session_id, user_id)
            
            # Get all cursors for this session
            all_cursors = await self.cursor_service.get_all_cursors(session_id)
            cursors_dict = {uid: cursor.to_dict() for uid, cursor in all_cursors.items()}
            
            # Get session and users
            session = await self.session_service.get_session(session_id)
            users = await self.session_service.get_session_users(session_id)
            
            # Send initial state
            await websocket.send_json({
                "type": "joined",
                "data": {
                    "session": session.to_dict() if session else None,
                    "user": user.to_dict(),
                    "users": [u.to_dict() for u in users],
                    "cursors": cursors_dict,
                    "instance_id": self.broadcaster.instance_id
                }
            })
            
            # Notify others about new user
            await self.broadcaster.broadcast_to_session(
                session_id,
                {
                    "type": "user_joined",
                    "user": user.to_dict()
                },
                exclude_user_id=user_id
            )
            
            logger.info(f"User {user_id} joined session {session_id} on instance {self.broadcaster.instance_id}")
            
            # Message loop
            while True:
                data = await websocket.receive_json()
                await self._route_message(session_id, user_id, data)
                
        except WebSocketDisconnect:
            logger.info(f"User {user_id} disconnected from session {session_id}")
        except Exception as e:
            logger.error(f"WebSocket error for user {user_id}: {e}", exc_info=True)
        finally:
            if user_id:
                # Clean up user connection
                await self.broadcaster.remove_connection(session_id, user_id)
                await self.session_service.remove_user_from_session(session_id, user_id)
                await self.cursor_service.remove_user_cursor(session_id, user_id)
                
                # Notify others about disconnect
                await self.broadcaster.broadcast_to_session(
                    session_id,
                    {
                        "type": "user_left",
                        "user_id": user_id
                    }
                )
                
                logger.info(f"Cleaned up user {user_id} from session {session_id}")
    
    async def _route_message(self, session_id: str, user_id: str, data: Dict):
        """Route incoming message to appropriate handler"""
        msg_type = data.get("type")
        handler = self.message_handlers.get(msg_type)
        
        if handler:
            try:
                await handler(session_id, user_id, data)
            except Exception as e:
                logger.error(f"Error handling {msg_type} message: {e}", exc_info=True)
                await self.broadcaster.send_to_user(session_id, user_id, {
                    "type": "error",
                    "message": f"Error processing {msg_type}: {str(e)}"
                })
        else:
            logger.warning(f"Unknown message type: {msg_type}")
    
    async def _handle_code_change(self, session_id: str, user_id: str, data: Dict):
        """Handle code change message"""
        await self.code_handler.handle_code_change(session_id, user_id, data)
    
    async def _handle_cursor_update(self, session_id: str, user_id: str, data: Dict):
        """Handle cursor update message"""
        session = await self.session_service.get_session(session_id)
        if session:
            await self.cursor_handler.handle_cursor_update(
                session_id, user_id, data.get("cursor", {}), session.code
            )
    
    async def _handle_selection_update(self, session_id: str, user_id: str, data: Dict):
        """Handle selection update message"""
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
        """Handle language change message"""
        session = await self.session_service.get_session(session_id)
        if session:
            new_language = data.get("language", session.language)
            
            # Update session language
            session.language = new_language
            await self.session_service.storage.save_session(session)
            
            # Broadcast to all users
            await self.broadcaster.broadcast_to_session(
                session_id,
                {
                    "type": "language_change",
                    "language": new_language,
                    "user_id": user_id
                },
                exclude_user_id=user_id
            ) 
