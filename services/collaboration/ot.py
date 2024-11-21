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

    def insert(self, text: str, position: int = 0):
        """Insert text at position"""
        if not text:
            return self
        self.target_length += len(text)
        # Merge consecutive inserts
        if self.ops and self.ops[-1].type == 'insert':
            self.ops[-1].text += text
        else:
            self.ops.append(Operation(type='insert', text=text, position=position))
        return self

    def delete(self, n: int, position: int = 0):
        """Delete n characters""" 
        if n <= 0:
            return self
        self.base_length += n
        # Merge consecutive deletes
        if self.ops and self.ops[-1].type == 'delete':
            self.ops[-1].length += n
        else:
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
            raise ValueError("Cannot compose incompatible operations")
        
        result = TextOperation()
        ia, ib = 0, 0
        opa = self.ops[ia] if ia < len(self.ops) else None
        opb = other.ops[ib] if ib < len(other.ops) else None
        
        while opa or opb:
            if opa and opa.type == 'delete':
                result.delete(opa.length, 0)
                ia += 1
                opa = self.ops[ia] if ia < len(self.ops) else None
            elif opb and opb.type == 'insert':
                result.insert(opb.text, 0)
                ib += 1
                opb = other.ops[ib] if ib < len(other.ops) else None
            elif opa and opb:
                if opa.type == 'retain' and opb.type == 'retain':
                    length = min(opa.length, opb.length)
                    result.retain(length)
                    opa.length -= length
                    opb.length -= length
                elif opa.type == 'insert' and opb.type == 'delete':
                    length = min(len(opa.text), opb.length)
                    opa.text = opa.text[length:]
                    opb.length -= length
                elif opa.type == 'insert' and opb.type == 'retain':
                    length = min(len(opa.text), opb.length)
                    result.insert(opa.text[:length], 0)
                    opa.text = opa.text[length:]
                    opb.length -= length
                elif opa.type == 'retain' and opb.type == 'delete':
                    length = min(opa.length, opb.length)
                    result.delete(length, 0)
                    opa.length -= length
                    opb.length -= length
                    
                if opa and (opa.length == 0 or not opa.text):
                    ia += 1
                    opa = self.ops[ia] if ia < len(self.ops) else None
                if opb and (opb.length == 0 or not opb.text):
                    ib += 1
                    opb = other.ops[ib] if ib < len(other.ops) else None
            else:
                break
        
        return result

    @staticmethod
    def transform(op1: 'TextOperation', op2: 'TextOperation') -> Tuple['TextOperation', 'TextOperation']:
        """Transform op1 and op2 to produce op1' and op2' such that:
        apply(apply(doc, op1), op2') = apply(apply(doc, op2), op1')
        """
        if op1.base_length != op2.base_length:
            raise ValueError(f"Cannot transform operations with different base lengths: {op1.base_length} != {op2.base_length}")

        op1_prime = TextOperation()
        op2_prime = TextOperation()

        # Create mutable copies of operations
        ops1 = []
        for op in op1.ops:
            ops1.append({
                'type': op.type,
                'length': getattr(op, 'length', 0),
                'text': getattr(op, 'text', ''),
                'position': getattr(op, 'position', 0)
            })
        
        ops2 = []
        for op in op2.ops:
            ops2.append({
                'type': op.type,
                'length': getattr(op, 'length', 0),
                'text': getattr(op, 'text', ''),
                'position': getattr(op, 'position', 0)
            })

        i1 = i2 = 0

        while i1 < len(ops1) or i2 < len(ops2):
            # Process inserts first (they have priority)
            if i1 < len(ops1) and ops1[i1]['type'] == 'insert':
                op1_prime.insert(ops1[i1]['text'], 0)
                op2_prime.retain(len(ops1[i1]['text']))
                i1 += 1
                continue

            if i2 < len(ops2) and ops2[i2]['type'] == 'insert':
                op1_prime.retain(len(ops2[i2]['text']))
                op2_prime.insert(ops2[i2]['text'], 0)
                i2 += 1
                continue

            if i1 >= len(ops1) or i2 >= len(ops2):
                break

            o1 = ops1[i1]
            o2 = ops2[i2]

            if o1['type'] == 'retain' and o2['type'] == 'retain':
                length = min(o1['length'], o2['length'])
                op1_prime.retain(length)
                op2_prime.retain(length)
                
                o1['length'] -= length
                o2['length'] -= length
                
                if o1['length'] == 0:
                    i1 += 1
                if o2['length'] == 0:
                    i2 += 1

            elif o1['type'] == 'delete' and o2['type'] == 'delete':
                # Both delete same content - skip in both primes
                length = min(o1['length'], o2['length'])
                
                o1['length'] -= length
                o2['length'] -= length
                
                if o1['length'] == 0:
                    i1 += 1
                if o2['length'] == 0:
                    i2 += 1

            elif o1['type'] == 'delete' and o2['type'] == 'retain':
                length = min(o1['length'], o2['length'])
                op1_prime.delete(length, 0)
                
                o1['length'] -= length
                o2['length'] -= length
                
                if o1['length'] == 0:
                    i1 += 1
                if o2['length'] == 0:
                    i2 += 1

            elif o1['type'] == 'retain' and o2['type'] == 'delete':
                length = min(o1['length'], o2['length'])
                op2_prime.delete(length, 0)
                
                o1['length'] -= length
                o2['length'] -= length
                
                if o1['length'] == 0:
                    i1 += 1
                if o2['length'] == 0:
                    i2 += 1
            else:
                raise ValueError(f"Unexpected operation combination: {o1['type']} and {o2['type']}")

        # Ensure we've consumed all operations
        if i1 < len(ops1) or i2 < len(ops2):
            raise ValueError("Failed to fully transform operations")

        return op1_prime, op2_prime

    def is_noop(self) -> bool:
        """Check if this operation does nothing"""
        for op in self.ops:
            if op.type != 'retain':
                return False
        return True

    def validate(self) -> bool:
        """Validate that this operation is well-formed"""
        computed_base = 0
        computed_target = 0
        
        for op in self.ops:
            if op.type == 'retain':
                if op.length <= 0:
                    return False
                computed_base += op.length
                computed_target += op.length
            elif op.type == 'insert':
                if not op.text:
                    return False
                computed_target += len(op.text)
            elif op.type == 'delete':
                if op.length <= 0:
                    return False
                computed_base += op.length
            else:
                return False
        
        return computed_base == self.base_length and computed_target == self.target_length
    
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

        if offset < 0:
            offset = 0

        # Transform based on operations
        new_offset = offset
        current_pos = 0
        
        for op in operation.ops:
            if op.type == 'retain':
                current_pos += op.length
                
            elif op.type == 'insert':
                # Insert operations add text at current_pos
                if current_pos < offset:
                    # Insert is before cursor, move cursor right
                    new_offset += len(op.text)
                elif current_pos == offset:
                    # Insert at cursor position
                    if is_own_operation:
                        new_offset += len(op.text)
                    else:
                        pass
                
            elif op.type == 'delete':
                if current_pos < offset:
                    # Deletion before cursor
                    if current_pos + op.length <= offset:
                        # Entire deletion is before cursor
                        new_offset -= op.length
                    else:
                        # Deletion spans cursor position
                        new_offset = current_pos
                elif current_pos == offset:
                    # Deletion starts exactly at cursor - cursor stays at same position
                    pass
                # After delete, current_pos moves by the deleted length
                current_pos += op.length

        return {'offset': max(0, new_offset)}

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
    """Create an operation from text change"""
    op = TextOperation()
    
    # Set base length to the length of the original text
    op.base_length = len(old_text)
    op.target_length = len(new_text)

    if not old_text and not new_text:
        return op
    
    if not old_text:
        # Pure insertion
        op.insert(new_text, 0)
        # Don't manually set lengths - let insert handle it
        op.base_length = 0
        return op
    
    if not new_text:
        # Pure deletion
        op.delete(len(old_text), 0)
        # Don't manually set lengths - let delete handle it
        op.target_length = 0
        return op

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

    # Reset lengths before building operation
    op.base_length = 0
    op.target_length = 0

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
    if not text:
        return 0
        
    lines = text.split('\n')
    offset = 0

    for i in range(min(line_number - 1, len(lines))):
        if i < len(lines):
            offset += len(lines[i]) + 1  # +1 for newline
        else:
            break

    if line_number <= len(lines) and line_number > 0:
        line_idx = line_number - 1
        if line_idx < len(lines):
            max_col = len(lines[line_idx]) + 1
            offset += min(column - 1, max_col - 1)

    return max(0, offset)


def offset_to_position(text: str, offset: int) -> Dict[str, int]:
    """Convert character offset to line/column position"""
    if not text or offset <= 0:
        return {'lineNumber': 1, 'column': 1}
    
    lines = text.split('\n')
    current_offset = 0
    
    if offset >= len(text):
        return {
            'lineNumber': len(lines),
            'column': len(lines[-1]) + 1 if lines else 1
        }

    for i, line in enumerate(lines):
        if current_offset + len(line) >= offset:
            return {
                'lineNumber': i + 1,
                'column': max(1, offset - current_offset + 1)
            }
        current_offset += len(line) + 1  # +1 for newline

    # Beyond end of text
    return {
        'lineNumber': len(lines),
        'column': len(lines[-1]) + 1 if lines else 1
    }
