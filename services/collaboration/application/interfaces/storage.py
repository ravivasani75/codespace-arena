from abc import ABC, abstractmethod
from typing import Optional, List, Dict
from domain.models.session import Session
from domain.models.operation import OperationHistory

class SessionStorage(ABC):
    @abstractmethod
    async def save_session(self, session: Session) -> None:
        pass
    
    @abstractmethod
    async def get_session(self, session_id: str) -> Optional[Session]:
        pass
    
    @abstractmethod
    async def delete_session(self, session_id: str) -> None:
        pass
    
    @abstractmethod
    async def save_operation_history(self, session_id: str, operations: List[OperationHistory]) -> None:
        pass
    
    @abstractmethod
    async def get_operations_since(self, session_id: str, version: int) -> List[OperationHistory]:
        pass
