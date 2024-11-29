from typing import Dict, Optional
from fastapi import WebSocket
from application.interfaces.messaging import MessageBroadcaster

class WebSocketBroadcaster(MessageBroadcaster):
    def __init__(self):
        # session_id -> {user_id -> WebSocket}
        self.connections: Dict[str, Dict[str, WebSocket]] = {}
    
    async def broadcast_to_session(self, session_id: str, message: Dict, 
                                 exclude_user_id: Optional[str] = None) -> None:
        if session_id not in self.connections:
            return
        
        disconnected = []
        for user_id, ws in self.connections[session_id].items():
            if user_id != exclude_user_id:
                try:
                    await ws.send_json(message)
                except:
                    disconnected.append(user_id)
        
        # Clean up disconnected
        for user_id in disconnected:
            del self.connections[session_id][user_id]
    
    async def send_to_user(self, session_id: str, user_id: str, message: Dict) -> None:
        if session_id in self.connections and user_id in self.connections[session_id]:
            try:
                await self.connections[session_id][user_id].send_json(message)
            except:
                del self.connections[session_id][user_id]
    
    async def add_connection(self, session_id: str, user_id: str, connection: WebSocket) -> None:
        if session_id not in self.connections:
            self.connections[session_id] = {}
        self.connections[session_id][user_id] = connection
    
    async def remove_connection(self, session_id: str, user_id: str) -> None:
        if session_id in self.connections:
            self.connections[session_id].pop(user_id, None)
            if not self.connections[session_id]:
                del self.connections[session_id]
