import pytest
from unittest.mock import Mock, AsyncMock, MagicMock
from application.handlers.code_handler import CodeChangeHandler
from domain.models.session import Session
from domain.ot_types import TextOperation

@pytest.fixture
def mock_dependencies():
    return {
        'session_service': Mock(),
        'cursor_service': Mock(),
        'storage': Mock(),
        'broadcaster': Mock(),
        'event_bus': Mock()
    }

@pytest.fixture
def code_handler(mock_dependencies):
    for mock in mock_dependencies.values():
        # Make all methods async
        for attr in dir(mock):
            if not attr.startswith('_'):
                setattr(mock, attr, AsyncMock())
    
    return CodeChangeHandler(**mock_dependencies)

@pytest.mark.asyncio
async def test_handle_code_change_success(code_handler, mock_dependencies):
    # Arrange
    session = Session(id="test-session", code="hello", version=1)
    mock_dependencies['session_service'].get_session.return_value = session
    mock_dependencies['session_service'].get_session_lock.return_value = AsyncMock()
    mock_dependencies['storage'].get_operations_since.return_value = []
    
    # Create a mock operation
    mock_op = MagicMock(spec=TextOperation)
    mock_op.base_length = 5  # len("hello")
    mock_op.apply.return_value = "hello world"
    mock_op.to_dict.return_value = {"type": "test"}
    
    data = {
        "change": {
            "operation": {"type": "test"}
        },
        "version": 1
    }
    
    # Mock TextOperation.from_dict
    import application.handlers.code_handler
    original_from_dict = TextOperation.from_dict
    TextOperation.from_dict = Mock(return_value=mock_op)
    
    try:
        # Act
        await code_handler.handle_code_change("test-session", "user1", data)
        
        # Assert
        assert session.code == "hello world"
        assert session.version == 2
        mock_dependencies['storage'].save_session.assert_called_once_with(session)
        mock_dependencies['broadcaster'].send_to_user.assert_called_once()
        mock_dependencies['broadcaster'].broadcast_to_session.assert_called_once()
        mock_dependencies['event_bus'].publish.assert_called_once()
    finally:
        TextOperation.from_dict = original_from_dict
