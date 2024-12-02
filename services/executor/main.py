from contextlib import asynccontextmanager
from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, Dict

from config import settings
from domain.models.language import LanguageSupport
from domain.models.execution import ExecutionRequest
from domain.services.executor_service import ExecutorService
from infrastructure.docker.client_pool import DockerClientPool
from infrastructure.docker.container_manager import ContainerManager
from infrastructure.executors.python_executor import PythonExecutor
from infrastructure.executors.javascript_executor import JavaScriptExecutor
from infrastructure.executors.go_executor import GoExecutor
from application.handlers.execution_handler import ExecutionHandler
from application.interfaces.executor import LanguageExecutor

# Global instances
docker_pool: Optional[DockerClientPool] = None
execution_handler: Optional[ExecutionHandler] = None

@asynccontextmanager 
async def lifespan(app: FastAPI):
    """Application lifespan manager"""
    global docker_pool, execution_handler
    
    # Initialize Docker client pool
    docker_pool = DockerClientPool(
        size=settings.docker_pool_size,
        socket_path=settings.docker_socket
    )
    await docker_pool.initialize()
    
    # Initialize language support
    language_support = LanguageSupport(languages=settings.language_configs)
    
    # Create executor service
    executor_service = ExecutorService(language_support)
    
    # Create execution handler
    execution_handler = ExecutionHandler(executor_service, docker_pool)
    
    yield
    
    # Cleanup
    if docker_pool:
        await docker_pool.close()

# Create FastAPI app
app = FastAPI(
    title="CodeSpace Arena Executor API",
    lifespan=lifespan
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request/Response models
class CodeExecutionRequest(BaseModel):
    code: str = Field(..., description="Code to execute")
    language: str = Field(..., description="Programming language")
    timeout: Optional[int] = Field(5, description="Execution timeout in seconds")

class CodeExecutionResponse(BaseModel):
    success: bool
    output: str
    error: str
    execution_time: float
    memory_usage: dict

# Dependency injection
def get_execution_handler() -> ExecutionHandler:
    """Get execution handler dependency"""
    if not execution_handler:
        raise RuntimeError("Execution handler not initialized")
    return execution_handler

# Endpoints
@app.post("/execute", response_model=CodeExecutionResponse)
async def execute_code(
    request: CodeExecutionRequest,
    handler: ExecutionHandler = Depends(get_execution_handler)
):
    """Execute code in a sandboxed environment"""
    execution_request = ExecutionRequest(
        code=request.code,
        language=request.language,
        timeout=request.timeout or settings.default_timeout,
        memory_limit=settings.default_memory_limit
    )
    return await handler.handle_execution(execution_request)

@app.get("/languages")
async def get_supported_languages(
    handler: ExecutionHandler = Depends(get_execution_handler)
):
    """Get list of supported programming languages"""
    return await handler.get_languages()

@app.get("/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy", 
        "docker_pool_initialized": docker_pool is not None,
        "pool_size": docker_pool.size if docker_pool else 0
    }

# This is important for uvicorn to find the app
if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
