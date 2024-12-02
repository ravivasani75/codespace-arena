import pytest
from unittest.mock import Mock, AsyncMock
from domain.services.executor_service import ExecutorService
from domain.models.execution import ExecutionRequest, ExecutionResult
from domain.models.language import LanguageSupport, LanguageConfig
from domain.exceptions import UnsupportedLanguageError

@pytest.fixture
def language_support():
    return LanguageSupport(languages=[
        LanguageConfig(
            name="python",
            image="python:3.11",
            command="python",
            file_extension=".py",
            version="3.11"
        )
    ])

@pytest.fixture
def mock_executor():
    executor = Mock()
    executor.execute = AsyncMock()
    return executor

@pytest.fixture
def executor_service(language_support, mock_executor):
    return ExecutorService(
        language_support=language_support,
        executors={"python": mock_executor}
    )

@pytest.mark.asyncio 
async def test_execute_code_success(executor_service, mock_executor):
    # Arrange
    request = ExecutionRequest(code="print('hello')", language="python")
    expected_result = ExecutionResult(
        success=True,
        output="hello\n",
        error="",
        execution_time=0.1,
        memory_usage={},
        started_at=None,
        completed_at=None
    )
    mock_executor.execute.return_value = expected_result
    
    # Act
    result = await executor_service.execute_code(request)
    
    # Assert
    assert result == expected_result
    mock_executor.execute.assert_called_once_with(request)

@pytest.mark.asyncio
async def test_execute_code_unsupported_language(executor_service):
    # Arrange
    request = ExecutionRequest(code="console.log('hello')", language="javascript")
    
    # Act & Assert
    with pytest.raises(UnsupportedLanguageError):
        await executor_service.execute_code(request)
