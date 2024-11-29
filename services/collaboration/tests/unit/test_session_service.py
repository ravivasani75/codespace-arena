import pytest
from unittest.mock import Mock, AsyncMock
from datetime import datetime
from domain.services.session_service import SessionService
from domain.models.session import Session
from domain.events.session_events import SessionCreated, UserJoinedSession

@pytest.fixture
def mock_event_bus():
    mock = Mock()
    mock.publish = AsyncMock()
    return mock

@pytest.fixture
def session_service(mock_event_bus):
    return SessionService(mock_event_bus)

@pytest.mark.asyncio
async def test_create_session(session_service, mock_event_bus):
    # Act
    session = await session_service.create_session()
    
    # Assert
    assert session.id is not None
    assert session.version == 0
    assert session.code == ""
    assert session.language == "python"
    
    # Verify event was published
    mock_event_bus.publish.assert_called_once()
    event = mock_event_bus.publish.call_args[0][0]
    assert isinstance(event, SessionCreated)
    assert event.session_id == session.id

@pytest.mark.asyncio
async def test_add_user_to_session(session_service, mock_event_bus):
    # Arrange
    session = await session_service.create_session()
    user_data = {"name": "Test User"}
    
    # Act
    user = await session_service.add_user_to_session(session.id, user_data)
    
    # Assert
    assert user.name == "Test User"
    assert user.color in session_service.user_colors
    assert user.session_id == session.id
    
    # Verify event was published
    assert mock_event_bus.publish.call_count == 2  # SessionCreated + UserJoinedSession
    last_event = mock_event_bus.publish.call_args_list[-1][0][0]
    assert isinstance(last_event, UserJoinedSession)
    assert last_event.user_id == user.id
