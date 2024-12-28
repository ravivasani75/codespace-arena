from typing import Dict, List, Optional
import sys
from pathlib import Path
sys.path.append(str(Path(__file__).parent.parent.parent))

from domain.models.session import Session
from domain.models.user import User
from domain.events.session_events import SessionCreated, UserJoinedSession, UserLeftSession
from application.interfaces.event_bus import EventBus
from infrastructure.distributed_lock import LockManager
from infrastructure.storage.distributed_redis_storage import DistributedRedisStorage
import logging

logger = logging.getLogger(__name__)

class DistributedSessionService:
    """Session service that works across multiple instances using Redis"""
    
    def __init__(self, event_bus: EventBus, storage: DistributedRedisStorage, 
                 lock_manager: LockManager):
        self.event_bus = event_bus
        self.storage = storage
        self.lock_manager = lock_manager
        self.user_colors = [
            "#4ECDC4", "#45B7D1", "#96CEB4", "#FECA57",
            "#DDA0DD", "#FF6B6B", "#F7DC6F", "#98D8C8"
        ]
    
    async def create_session(self, session_id: Optional[str] = None) -> Session:
        """Create a new session"""
        session = Session(id=session_id) if session_id else Session()
        
        # Save to Redis immediately
        await self.storage.save_session(session)
        
        # Publish event
        await self.event_bus.publish(SessionCreated(
            session_id=session.id,
            created_at=session.created_at
        ))
        
        logger.info(f"Created session {session.id}")
        return session
    
    async def get_session(self, session_id: str) -> Optional[Session]:
        """Get session from Redis"""
        return await self.storage.get_session(session_id)
    
    def get_session_lock(self, session_id: str):
        """Get distributed lock for session"""
        return self.lock_manager.get_lock(f"session:{session_id}")
    
    async def add_user_to_session(self, session_id: str, user_data: Dict) -> User:
        """Add user to session with distributed state"""
        # Verify session exists
        session = await self.get_session(session_id)
        if not session:
            raise ValueError("Session not found")
        
        # Get current users to check for duplicates and assign color
        current_users = await self.storage.get_session_users(session_id)
        
        # Check for existing user
        user_id = user_data.get("id")
        existing_user = next((u for u in current_users if u.id == user_id), None)
        
        if existing_user:
            # Update existing user
            existing_user.name = user_data.get("name", existing_user.name)
            await self.storage.add_user_to_session(session_id, existing_user)
            return existing_user
        
        # Create new user
        user = User(
            id=user_id or "",
            name=user_data.get("name", ""),
            color=self._get_user_color(len(current_users)),
            session_id=session_id
        )
        
        # Save to Redis
        await self.storage.add_user_to_session(session_id, user)
        
        # Publish event
        await self.event_bus.publish(UserJoinedSession(
            session_id=session_id,
            user_id=user.id,
            user_name=user.name,
            user_color=user.color
        ))
        
        logger.info(f"User {user.id} joined session {session_id}")
        return user
    
    async def remove_user_from_session(self, session_id: str, user_id: str) -> None:
        """Remove user from session"""
        # Remove from Redis
        await self.storage.remove_user_from_session(session_id, user_id)
        
        # Remove cursor
        await self.storage.remove_cursor(session_id, user_id)
        
        # Publish event
        await self.event_bus.publish(UserLeftSession(
            session_id=session_id,
            user_id=user_id
        ))
        
        # Check if session is empty
        remaining_users = await self.storage.get_session_users(session_id)
        if not remaining_users:
            # Schedule cleanup (don't delete immediately in case of reconnection)
            logger.info(f"Session {session_id} has no users, scheduling cleanup")
            # In production, you might want to use a task queue for delayed cleanup
    
    async def get_session_users(self, session_id: str) -> List[User]:
        """Get all users in a session"""
        return await self.storage.get_session_users(session_id)
    
    def _get_user_color(self, index: int) -> str:
        """Get color for user based on index"""
        return self.user_colors[index % len(self.user_colors)]
    
    # Recovery methods
    async def recover_session_state(self, session_id: str) -> Optional[Session]:
        """Recover session state from Redis/snapshots"""
        return await self.storage.get_session_with_snapshot(session_id)
    
    async def get_active_sessions(self) -> List[str]:
        """Get all active session IDs"""
        session_ids = await self.storage.get_active_sessions()
        return list(session_ids)
