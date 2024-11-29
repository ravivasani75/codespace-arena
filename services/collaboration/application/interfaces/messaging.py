from abc import ABC, abstractmethod
from typing import Dict, Set, Optional

class MessageBroadcaster(ABC):
    @abstractmethod
    async def broadcast_to_session(self, session_id: str, message: Dict, exclude_user_id: Optional[str] = None) -> None:
        pass
    
    @abstractmethod
    async def send_to_user(self, session_id: str, user_id: str, message: Dict) -> None:
        pass
    
    @abstractmethod
    async def add_connection(self, session_id: str, user_id: str, connection: any) -> None:
        pass
    
    @abstractmethod
    async def remove_connection(self, session_id: str, user_id: str) -> None:
        pass
