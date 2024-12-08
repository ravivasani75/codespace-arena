export function positionToOffset(text, lineNumber, column) {
    if (!text) return 0;

    const lines = text.split('\n');
    let offset = 0;

    for (let i = 0; i < Math.min(lineNumber - 1, lines.length); i++) {
        if (i < lines.length) {
            offset += lines[i].length + 1; // +1 for newline
        }
    }

    if (lineNumber <= lines.length && lineNumber > 0) {
        const lineIdx = lineNumber - 1;
        if (lineIdx < lines.length) {
            const maxCol = lines[lineIdx].length + 1;
            offset += Math.min(column - 1, maxCol - 1);
        }
    }

    return Math.max(0, offset);
}

export function offsetToPosition(text, offset) {
    if (!text || offset <= 0) {
        return { lineNumber: 1, column: 1 };
    }

    if (offset >= text.length) {
        const lines = text.split('\n');
        return {
            lineNumber: lines.length,
            column: lines[lines.length - 1]?.length + 1 || 1
        };
    }

    const lines = text.split('\n');
    let currentOffset = 0;

    for (let i = 0; i < lines.length; i++) {
        if (currentOffset + lines[i].length >= offset) {
            return {
                lineNumber: i + 1,
                column: Math.max(1, offset - currentOffset + 1)
            };
        }
        currentOffset += lines[i].length + 1; // +1 for newline
    }

    // Beyond end of text
    return {
        lineNumber: lines.length,
        column: lines[lines.length - 1]?.length + 1 || 1
    };
}

export class CursorTransformer {
    static transformCursor(cursor, operation, isOwnOperation = false) {
        const offset = cursor.offset || 0;

        if (offset < 0) {
            return { offset: 0 };
        }

        let newOffset = offset;
        let currentPos = 0; // Position in original document

        for (const op of operation.ops) {
            if (op.type === 'retain') {
                currentPos += op.length;
            } else if (op.type === 'insert') {
                if (currentPos < offset || (isOwnOperation && currentPos === offset)) {
                    newOffset += op.text.length;
                } else if (currentPos === offset && !isOwnOperation) {
                    // No change to newOffset
                }
            } else if (op.type === 'delete') {
                if (currentPos < offset) {
                    if (currentPos + op.length <= offset) {
                        newOffset -= op.length;
                    } else {
                        newOffset = currentPos;
                    }
                } else if (currentPos === offset) {
                    // No change needed
                }
                // After delete, currentPos moves by the deleted length
                currentPos += op.length;
            }
        }

        return { offset: Math.max(0, newOffset) };
    }
}
