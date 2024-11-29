import pytest
from domain.services.cursor_service import CursorService
from domain.models.cursor import Cursor, CursorPosition

@pytest.fixture
def cursor_service():
    return CursorService()

def test_update_cursor(cursor_service):
    # Arrange
    cursor_data = {
        "position": {"lineNumber": 5, "column": 10},
        "offset": 50
    }
    
    # Act
    cursor = cursor_service.update_cursor("session1", "user1", cursor_data)
    
    # Assert
    assert cursor.user_id == "user1"
    assert cursor.position.line_number == 5
    assert cursor.position.column == 10
    assert cursor.position.offset == 50
    
    # Verify it's stored
    retrieved = cursor_service.get_cursor("session1", "user1")
    assert retrieved == cursor

def test_remove_user_cursor(cursor_service):
    # Arrange
    cursor_data = {"position": {"lineNumber": 1, "column": 1}, "offset": 0}
    cursor_service.update_cursor("session1", "user1", cursor_data)
    
    # Act
    cursor_service.remove_user_cursor("session1", "user1")
    
    # Assert
    assert cursor_service.get_cursor("session1", "user1") is None
