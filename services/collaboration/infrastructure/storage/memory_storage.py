from typing import Optional, List, Dict
from application.interfaces.storage import SessionStorage
from domain.models.session import Session
from domain.models.operation import OperationHistory

class InMemorySessionStorage(SessionStorage):
    def __init__(self):
        self.sessions: Dict[str, Session] = {}
        self.operations: Dict[str, List[OperationHistory]] = {}
    
    async def save_session(self, session: Session) -> None:
        self.sessions[session.id] = session
    
    async def get_session(self, session_id: str) -> Optional[Session]:
        return self.sessions.get(session_id)
    
    async def delete_session(self, session_id: str) -> None:
        self.sessions.pop(session_id, None)
        self.operations.pop(session_id, None)
    
    async def save_operation_history(self, session_id: str, operations: List[OperationHistory]) -> None:
        if session_id not in self.operations:
            self.operations[session_id] = []
        self.operations[session_id].extend(operations)
        # Keep only last 1000
        self.operations[session_id] = self.operations[session_id][-1000:]
    
    async def get_operations_since(self, session_id: str, version: int) -> List[OperationHistory]:
        ops = self.operations.get(session_id, [])
        return [op for op in ops if op.version > version]
