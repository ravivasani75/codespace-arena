from typing import Dict, List, Optional
from domain.models.session import Session
from domain.models.user import User
from domain.events.session_events import SessionCreated, UserJoinedSession, UserLeftSession
from application.interfaces.event_bus import EventBus
import asyncio

class SessionService:
    def __init__(self, event_bus: EventBus):
        self.event_bus = event_bus
        self.sessions: Dict[str, Session] = {}
        self.session_users: Dict[str, List[User]] = {}
        self.session_locks: Dict[str, asyncio.Lock] = {}
        self.user_colors = [
            "#4ECDC4", "#45B7D1", "#96CEB4", "#FECA57",
            "#DDA0DD", "#FF6B6B", "#F7DC6F", "#98D8C8"
        ]
    
    async def create_session(self, session_id: Optional[str] = None) -> Session:
        session = Session(id=session_id) if session_id else Session()
        self.sessions[session.id] = session
        self.session_users[session.id] = []
        
        await self.event_bus.publish(SessionCreated(
            session_id=session.id,
            created_at=session.created_at
        ))
        
        return session
    
    async def get_session(self, session_id: str) -> Optional[Session]:
        return self.sessions.get(session_id)
    
    def get_session_lock(self, session_id: str) -> asyncio.Lock:
        if session_id not in self.session_locks:
            self.session_locks[session_id] = asyncio.Lock()
        return self.session_locks[session_id]
    
    async def add_user_to_session(self, session_id: str, user_data: Dict) -> User:
        if session_id not in self.sessions:
            raise ValueError("Session not found")
        
        users = self.session_users.get(session_id, [])
        
        # Check for existing user
        user_id = user_data.get("id")
        existing_user = next((u for u in users if u.id == user_id), None)
        
        if existing_user:
            existing_user.name = user_data.get("name", existing_user.name)
            return existing_user
        
        # Create new user
        user = User(
            id=user_id or "",
            name=user_data.get("name", ""),
            color=self._get_user_color(len(users)),
            session_id=session_id
        )
        
        self.session_users[session_id].append(user)
        
        await self.event_bus.publish(UserJoinedSession(
            session_id=session_id,
            user_id=user.id,
            user_name=user.name,
            user_color=user.color
        ))
        
        return user
    
    async def remove_user_from_session(self, session_id: str, user_id: str) -> None:
        if session_id in self.session_users:
            self.session_users[session_id] = [
                u for u in self.session_users[session_id] if u.id != user_id
            ]
            
            await self.event_bus.publish(UserLeftSession(
                session_id=session_id,
                user_id=user_id
            ))
            
            # Clean up empty sessions
            if not self.session_users[session_id]:
                await self.cleanup_session(session_id)
    
    async def cleanup_session(self, session_id: str) -> None:
        self.sessions.pop(session_id, None)
        self.session_users.pop(session_id, None)
        self.session_locks.pop(session_id, None)
    
    def _get_user_color(self, index: int) -> str:
        return self.user_colors[index % len(self.user_colors)]
