from abc import ABC, abstractmethod
from domain.models.execution import ExecutionRequest, ExecutionResult

class LanguageExecutor(ABC):
    @abstractmethod 
    async def execute(self, request: ExecutionRequest) -> ExecutionResult:
        """Execute code and return result"""
        pass
