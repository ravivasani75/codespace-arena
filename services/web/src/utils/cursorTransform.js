/**
 * Transform cursor position based on text change
 * This is a simplified version - full OT would be more complex
 */
export function transformCursorPosition(cursor, change, isAfterChange = false) {
  if (!cursor || !change || !change.range) return cursor;
  
  const cursorOffset = positionToOffset(cursor, change.oldText);
  const changeStartOffset = positionToOffset(change.range[0], change.oldText);
  const changeEndOffset = positionToOffset(change.range[1], change.oldText);
  
  let newOffset = cursorOffset;
  
  if (cursorOffset <= changeStartOffset) {
    // Cursor is before the change - no transformation needed
    newOffset = cursorOffset;
  } else if (cursorOffset >= changeEndOffset) {
    // Cursor is after the change - adjust by the length difference
    const lengthDiff = change.text.length - (changeEndOffset - changeStartOffset);
    newOffset = cursorOffset + lengthDiff;
  } else {
    // Cursor is within the change - move to end of change
    newOffset = changeStartOffset + change.text.length;
  }
  
  return offsetToPosition(newOffset, isAfterChange ? change.newText : change.oldText);
}

function positionToOffset(position, text) {
  const lines = text.split('\n');
  let offset = 0;
  
  for (let i = 0; i < position.lineNumber - 1 && i < lines.length; i++) {
    offset += lines[i].length + 1; // +1 for newline
  }
  
  return offset + position.column - 1;
}

function offsetToPosition(offset, text) {
  const lines = text.split('\n');
  let currentOffset = 0;
  
  for (let i = 0; i < lines.length; i++) {
    const lineLength = lines[i].length;
    
    if (currentOffset + lineLength >= offset) {
      return {
        lineNumber: i + 1,
        column: offset - currentOffset + 1
      };
    }
    
    currentOffset += lineLength + 1; // +1 for newline
  }
  
  // If offset is beyond text, return end position
  return {
    lineNumber: lines.length,
    column: lines[lines.length - 1].length + 1
  };
}
