export class TextOperation {
    constructor() {
        this.ops = [];
        this.baseLength = 0;
        this.targetLength = 0;
    }

    retain(n) {
        if (n <= 0) return this;
        this.baseLength += n;
        this.targetLength += n;
        if (this.ops.length > 0 && this.ops[this.ops.length - 1].type === 'retain') {
            this.ops[this.ops.length - 1].length += n;
        } else {
            this.ops.push({ type: 'retain', length: n });
        }
        return this;
    }

    insert(text, position) {
        if (!text) return this;
        this.targetLength += text.length;
        this.ops.push({ type: 'insert', text, position });
        return this;
    }

    delete(n, position) {
        if (n <= 0) return this;
        this.baseLength += n;
        this.ops.push({ type: 'delete', length: n, position });
        return this;
    }

    toDict() {
        return {
            ops: this.ops,
            base_length: this.baseLength,
            target_length: this.targetLength
        };
    }

    static fromDict(data) {
        const op = new TextOperation();
        op.ops = data.ops || [];
        op.baseLength = data.base_length || 0;
        op.targetLength = data.target_length || 0;
        return op;
    }
}

export function createOperationFromChange(oldText, newText, cursorPos = 0) {
    const op = new TextOperation();

    if (!oldText && !newText) {
        return op;
    }

    if (!oldText) {
        op.insert(newText, 0);
        return op;
    }

    if (!newText) {
        op.delete(oldText.length, 0);
        return op;
    }

    // Find common prefix
    let prefixLen = 0;
    const minLen = Math.min(oldText.length, newText.length);
    while (prefixLen < minLen && oldText[prefixLen] === newText[prefixLen]) {
        prefixLen++;
    }

    // Find common suffix
    let suffixLen = 0;
    while (suffixLen < minLen - prefixLen &&
        oldText[oldText.length - suffixLen - 1] === newText[newText.length - suffixLen - 1]) {
        suffixLen++;
    }

    // Build operation
    if (prefixLen > 0) {
        op.retain(prefixLen);
    }

    // Delete middle part of old text
    const deleteLen = oldText.length - prefixLen - suffixLen;
    if (deleteLen > 0) {
        op.delete(deleteLen, prefixLen);
    }

    // Insert middle part of new text
    const insertText = newText.substring(prefixLen, newText.length - suffixLen);
    if (insertText) {
        op.insert(insertText, prefixLen);
    }

    // Retain suffix
    if (suffixLen > 0) {
        op.retain(suffixLen);
    }

    return op;
}

export function applyOperation(text, operation) {
    const result = [];
    let index = 0;

    for (const op of operation.ops) {
        if (op.type === 'retain') {
            result.push(text.substring(index, index + op.length));
            index += op.length;
        } else if (op.type === 'insert') {
            result.push(op.text);
        } else if (op.type === 'delete') {
            index += op.length;
        }
    }

    result.push(text.substring(index));
    return result.join('');
}

export function transformOperations(op1, op2) {
    const op1Prime = new TextOperation();
    const op2Prime = new TextOperation();

    const ops1 = [...op1.ops];
    const ops2 = [...op2.ops];
    let i1 = 0, i2 = 0;

    while (i1 < ops1.length || i2 < ops2.length) {
        const o1 = i1 < ops1.length ? ops1[i1] : null;
        const o2 = i2 < ops2.length ? ops2[i2] : null;

        // Handle inserts first (they don't consume base text)
        if (o1 && o1.type === 'insert') {
            op1Prime.insert(o1.text, 0);
            op2Prime.retain(o1.text.length);
            i1++;
            continue;
        }

        if (o2 && o2.type === 'insert') {
            op1Prime.retain(o2.text.length);
            op2Prime.insert(o2.text, 0);
            i2++;
            continue;
        }

        if (!o1 || !o2) break;

        if (o1.type === 'retain' && o2.type === 'retain') {
            const length = Math.min(o1.length, o2.length);
            op1Prime.retain(length);
            op2Prime.retain(length);

            o1.length -= length;
            o2.length -= length;

            if (o1.length === 0) i1++;
            if (o2.length === 0) i2++;
        } else if (o1.type === 'delete' && o2.type === 'delete') {
            const length = Math.min(o1.length, o2.length);

            o1.length -= length;
            o2.length -= length;

            if (o1.length === 0) i1++;
            if (o2.length === 0) i2++;
        } else if (o1.type === 'delete' && o2.type === 'retain') {
            const length = Math.min(o1.length, o2.length);
            op1Prime.delete(length, 0);

            o1.length -= length;
            o2.length -= length;

            if (o1.length === 0) i1++;
            if (o2.length === 0) i2++;
        } else if (o1.type === 'retain' && o2.type === 'delete') {
            const length = Math.min(o1.length, o2.length);
            op2Prime.delete(length, 0);

            o1.length -= length;
            o2.length -= length;

            if (o1.length === 0) i1++;
            if (o2.length === 0) i2++;
        }
    }

    return [op1Prime, op2Prime];
}
