from typing import Dict
from fastapi import HTTPException
from domain.services.executor_service import ExecutorService
from domain.models.execution import ExecutionRequest
from domain.exceptions import ExecutorException
from infrastructure.docker.client_pool import DockerClientPool
from infrastructure.docker.container_manager import ContainerManager
from infrastructure.executors import PythonExecutor, JavaScriptExecutor, GoExecutor
from application.interfaces.executor import LanguageExecutor

class ExecutionHandler:
    def __init__(self, executor_service: ExecutorService, docker_pool: DockerClientPool):
        self.executor_service = executor_service
        self.docker_pool = docker_pool
    
    async def handle_execution(self, request: ExecutionRequest):
        """Handle code execution request"""
        try: 
            # Create executors with a dedicated container manager
            async with self.docker_pool.get_client() as client:
                container_manager = ContainerManager(client)
                executors = self._create_executors(container_manager)
                
                # Execute with dedicated resources
                result = await self.executor_service.execute_code(request, executors)
                
                return {
                    'success': result.success,
                    'output': result.output,
                    'error': result.error,
                    'execution_time': result.execution_time,
                    'memory_usage': result.memory_usage
                }
        except ExecutorException as e:
            raise HTTPException(status_code=400, detail=str(e))
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Internal error: {e}")
    
    def _create_executors(self, container_manager: ContainerManager) -> Dict[str, LanguageExecutor]:
        """Create language executors"""
        from config import settings
        
        executors = {}
        for lang_config in settings.language_configs:
            if lang_config.name == "python":
                executors["python"] = PythonExecutor(container_manager, lang_config.image)
            elif lang_config.name == "javascript":
                executors["javascript"] = JavaScriptExecutor(container_manager, lang_config.image)
            elif lang_config.name == "go":
                executors["go"] = GoExecutor(container_manager, lang_config.image)
        
        return executors
    
    async def get_languages(self):
        """Get supported languages"""
        return {
            'languages': self.executor_service.get_supported_languages()
        }
