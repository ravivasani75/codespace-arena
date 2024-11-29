from dataclasses import dataclass
from typing import Dict, Optional
from datetime import datetime
from application.interfaces.event_bus import Event

@dataclass
class SessionCreated(Event):
    session_id: str
    created_at: datetime
    
@dataclass
class UserJoinedSession(Event):
    session_id: str
    user_id: str
    user_name: str
    user_color: str
    
@dataclass
class UserLeftSession(Event):
    session_id: str
    user_id: str
    
@dataclass
class CodeChanged(Event):
    session_id: str
    user_id: str
    operation: Dict  # TextOperation.to_dict()
    version: int
    
@dataclass
class CursorUpdated(Event):
    session_id: str
    user_id: str
    cursor_data: Dict
    
@dataclass
class LanguageChanged(Event):
    session_id: str
    user_id: str
    language: str
