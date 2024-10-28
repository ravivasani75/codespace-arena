from typing import List, Dict, Tuple, Optional
from dataclasses import dataclass
import json


@dataclass
class Operation:
    """Represents a single operation in the document"""
    type: str  # 'retain', 'insert', 'delete'
    length: int = 0  # for retain and delete
    text: str = ""  # for insert
    position: int = 0  # absolute position in document

    def to_dict(self):
        return {
            'type': self.type,
            'length': self.length,
            'text': self.text,
            'position': self.position
        }

    @classmethod
    def from_dict(cls, data):
        return cls(
            type=data['type'],
            length=data.get('length', 0),
            text=data.get('text', ''),
            position=data.get('position', 0)
        )


class TextOperation:
    """Represents a sequence of operations that transform a document"""
    
    def __init__(self, ops: List[Operation] = None): 
        self.ops = ops or []
        self.base_length = 0
        self.target_length = 0
    
    def retain(self, n: int):
        """Skip n characters"""
        if n <= 0:
            return self
        self.base_length += n
        self.target_length += n
        if self.ops and self.ops[-1].type == 'retain':
            self.ops[-1].length += n
        else:
            self.ops.append(Operation(type='retain', length=n))
        return self
    
    def insert(self, text: str, position: int):
        """Insert text at position"""
        if not text:
            return self
        self.target_length += len(text)
        self.ops.append(Operation(type='insert', text=text, position=position))
        return self
    
    def delete(self, n: int, position: int):
        """Delete n characters"""
        if n <= 0:
            return self
        self.base_length += n
        self.ops.append(Operation(type='delete', length=n, position=position))
        return self
    
    def apply(self, text: str) -> str:
        """Apply this operation to a document"""
        result = []
        index = 0
        
        for op in self.ops:
            if op.type == 'retain':
                result.append(text[index:index + op.length])
                index += op.length
            elif op.type == 'insert':
                result.append(op.text)
            elif op.type == 'delete':
                index += op.length
        
        # Append any remaining text
        result.append(text[index:])
        return ''.join(result)
    
    def compose(self, other: 'TextOperation') -> 'TextOperation':
        """Compose this operation with another operation"""
        if self.target_length != other.base_length:
            raise ValueError("Cannot compose operations: length mismatch")
        
        result = TextOperation()
        ia, ib = 0, 0
        
        while ia < len(self.ops) or ib < len(other.ops):
            op1 = self.ops[ia] if ia < len(self.ops) else None
            op2 = other.ops[ib] if ib < len(other.ops) else None
            
            if op1 and op1.type == 'delete':
                result.delete(op1.length, op1.position)
                ia += 1
            elif op2 and op2.type == 'insert':
                result.insert(op2.text, op2.position)
                ib += 1
            elif op1 and op2:
                if op1.type == 'retain' and op2.type == 'retain':
                    length = min(op1.length, op2.length)
                    result.retain(length)
                    op1.length -= length
                    op2.length -= length
                    if op1.length == 0:
                        ia += 1
                    if op2.length == 0:
                        ib += 1
                elif op1.type == 'insert' and op2.type == 'delete':
                    length = min(len(op1.text), op2.length)
                    op1.text = op1.text[length:]
                    op2.length -= length
                    if not op1.text:
                        ia += 1
                    if op2.length == 0:
                        ib += 1
                elif op1.type == 'insert' and op2.type == 'retain':
                    length = min(len(op1.text), op2.length)
                    result.insert(op1.text[:length], op1.position)
                    op1.text = op1.text[length:]
                    op2.length -= length
                    if not op1.text:
                        ia += 1
                    if op2.length == 0:
                        ib += 1
                elif op1.type == 'retain' and op2.type == 'delete':
                    length = min(op1.length, op2.length)
                    result.delete(length, op2.position)
                    op1.length -= length
                    op2.length -= length
                    if op1.length == 0:
                        ia += 1
                    if op2.length == 0:
                        ib += 1
        
        return result
    
    @staticmethod
    def transform(op1: 'TextOperation', op2: 'TextOperation') -> Tuple['TextOperation', 'TextOperation']:
        """Transform op1 and op2 to produce op1' and op2' such that:
        apply(apply(doc, op1), op2') = apply(apply(doc, op2), op1')
        """
        if op1.base_length != op2.base_length:
            raise ValueError("Cannot transform operations with different base lengths")
        
        op1_prime = TextOperation()
        op2_prime = TextOperation()
        
        i1, i2 = 0, 0
        
        while i1 < len(op1.ops) or i2 < len(op2.ops):
            o1 = op1.ops[i1] if i1 < len(op1.ops) else None
            o2 = op2.ops[i2] if i2 < len(op2.ops) else None
            
            if o1 and o1.type == 'insert':
                op1_prime.insert(o1.text, o1.position)
                op2_prime.retain(len(o1.text))
                i1 += 1
            elif o2 and o2.type == 'insert':
                op1_prime.retain(len(o2.text))
                op2_prime.insert(o2.text, o2.position)
                i2 += 1
            elif o1 and o2:
                if o1.type == 'retain' and o2.type == 'retain':
                    length = min(o1.length, o2.length)
                    op1_prime.retain(length)
                    op2_prime.retain(length)
                    o1.length -= length
                    o2.length -= length
                    if o1.length == 0:
                        i1 += 1
                    if o2.length == 0:
                        i2 += 1
                elif o1.type == 'delete' and o2.type == 'delete':
                    length = min(o1.length, o2.length)
                    o1.length -= length
                    o2.length -= length
                    if o1.length == 0:
                        i1 += 1
                    if o2.length == 0:
                        i2 += 1
                elif o1.type == 'delete' and o2.type == 'retain':
                    length = min(o1.length, o2.length)
                    op1_prime.delete(length, o1.position)
                    o1.length -= length
                    o2.length -= length
                    if o1.length == 0:
                        i1 += 1
                    if o2.length == 0:
                        i2 += 1
                elif o1.type == 'retain' and o2.type == 'delete':
                    length = min(o1.length, o2.length)
                    op2_prime.delete(length, o2.position)
                    o1.length -= length
                    o2.length -= length
                    if o1.length == 0:
                        i1 += 1
                    if o2.length == 0:
                        i2 += 1
        
        return op1_prime, op2_prime
    
    def to_dict(self) -> Dict:
        """Convert to dictionary for JSON serialization"""
        return {
            'ops': [op.to_dict() for op in self.ops],
            'base_length': self.base_length,
            'target_length': self.target_length
        }
    
    @classmethod
    def from_dict(cls, data: Dict) -> 'TextOperation':
        """Create from dictionary"""
        op = cls()
        op.ops = [Operation.from_dict(op_data) for op_data in data['ops']]
        op.base_length = data['base_length']
        op.target_length = data['target_length']
        return op


class CursorTransformer:
    """Handles cursor position transformations"""
    
    @staticmethod
    def transform_cursor(cursor: Dict[str, int], operation: TextOperation, is_own_operation: bool = False) -> Dict[str, int]:
        """Transform a cursor position based on an operation
        
        Args:
            cursor: Dict with 'lineNumber' and 'column'
            operation: The text operation to apply
            is_own_operation: True if this is the user's own operation
        
        Returns:
            Transformed cursor position
        """
        # Convert cursor to offset
        offset = cursor.get('offset', 0)
        
        # Transform based on operations
        new_offset = offset
        current_pos = 0
        
        for op in operation.ops:
            if op.type == 'retain':
                current_pos += op.length
            elif op.type == 'insert':
                if current_pos <= offset or (is_own_operation and current_pos == offset):
                    new_offset += len(op.text)
                current_pos += len(op.text)
            elif op.type == 'delete':
                if current_pos < offset:
                    # Deletion before cursor
                    if current_pos + op.length <= offset:
                        # Entire deletion is before cursor
                        new_offset -= op.length
                    else:
                        # Deletion spans cursor position
                        new_offset = current_pos
                # Note: current_pos doesn't move for deletions
        
        return {'offset': new_offset}
    
    @staticmethod
    def transform_selection(selection: Dict, operation: TextOperation) -> Dict:
        """Transform a selection range based on an operation"""
        start = CursorTransformer.transform_cursor(
            {'offset': selection.get('start_offset', 0)}, 
            operation
        )
        end = CursorTransformer.transform_cursor(
            {'offset': selection.get('end_offset', 0)}, 
            operation
        )
        
        return {
            'start_offset': start['offset'],
            'end_offset': end['offset']
        }


def create_operation_from_change(old_text: str, new_text: str, cursor_pos: int = 0) -> TextOperation:
    """Create an operation from text change
    
    This is a simplified version that handles common cases.
    A full implementation would use a diff algorithm.
    """
    op = TextOperation()
    
    # Find common prefix
    prefix_len = 0
    min_len = min(len(old_text), len(new_text))
    while prefix_len < min_len and old_text[prefix_len] == new_text[prefix_len]:
        prefix_len += 1
    
    # Find common suffix
    suffix_len = 0
    while (suffix_len < min_len - prefix_len and 
           old_text[len(old_text) - suffix_len - 1] == new_text[len(new_text) - suffix_len - 1]):
        suffix_len += 1
    
    # Build operation
    if prefix_len > 0:
        op.retain(prefix_len)
    
    # Delete middle part of old text
    delete_len = len(old_text) - prefix_len - suffix_len
    if delete_len > 0:
        op.delete(delete_len, prefix_len)
    
    # Insert middle part of new text
    insert_text = new_text[prefix_len:len(new_text) - suffix_len]
    if insert_text:
        op.insert(insert_text, prefix_len)
    
    # Retain suffix
    if suffix_len > 0:
        op.retain(suffix_len)
    
    return op


# Helper functions for offset/position conversion
def position_to_offset(text: str, line_number: int, column: int) -> int:
    """Convert line/column position to character offset"""
    lines = text.split('\n')
    offset = 0
    
    for i in range(min(line_number - 1, len(lines))):
        offset += len(lines[i]) + 1  # +1 for newline
    
    if line_number <= len(lines):
        offset += column - 1
    
    return offset


def offset_to_position(text: str, offset: int) -> Dict[str, int]:
    """Convert character offset to line/column position"""
    lines = text.split('\n')
    current_offset = 0
    
    for i, line in enumerate(lines):
        if current_offset + len(line) >= offset:
            return {
                'lineNumber': i + 1,
                'column': offset - current_offset + 1
            }
        current_offset += len(line) + 1  # +1 for newline
    
    # Beyond end of text
    return {
        'lineNumber': len(lines),
        'column': len(lines[-1]) + 1 if lines else 1
    }
