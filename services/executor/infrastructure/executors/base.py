from abc import abstractmethod
from datetime import datetime
from typing import List
from application.interfaces.executor import LanguageExecutor
from domain.models.execution import ExecutionRequest, ExecutionResult
from infrastructure.docker.container_manager import ContainerManager

class BaseLanguageExecutor(LanguageExecutor):
    def __init__(self, container_manager: ContainerManager, image: str):
        self.container_manager = container_manager
        self.image = image
    
    @abstractmethod
    def prepare_command(self, code: str) -> List[str]:
        """Prepare command for execution"""
        pass
    
    async def execute(self, request: ExecutionRequest) -> ExecutionResult:
        """Execute code in container"""
        started_at = datetime.utcnow()
        
        try:
            command = self.prepare_command(request.code)
            result = await self.container_manager.run_container(
                image=self.image,
                command=command,
                timeout=request.timeout,
                memory_limit=request.memory_limit
            )
            
            completed_at = datetime.utcnow()
            execution_time = (completed_at - started_at).total_seconds()
            
            return ExecutionResult(
                success=result['exit_code'] == 0,
                output=result['output'] if result['exit_code'] == 0 else '',
                error=result['output'] if result['exit_code'] != 0 else '',
                execution_time=execution_time,
                memory_usage={ 
                    'memory_mb': result['stats'].memory_mb,
                    'cpu_percent': result['stats'].cpu_percent
                },
                started_at=started_at,
                completed_at=completed_at
            )
        except Exception as e:
            completed_at = datetime.utcnow()
            execution_time = (completed_at - started_at).total_seconds()
            
            return ExecutionResult(
                success=False,
                output='',
                error=str(e),
                execution_time=execution_time,
                memory_usage={'memory_mb': 0, 'cpu_percent': 0},
                started_at=started_at,
                completed_at=completed_at
            )
