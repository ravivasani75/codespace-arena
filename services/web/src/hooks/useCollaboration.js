import { useState, useEffect, useCallback, useRef } from 'react';
import { WS_BASE_URL } from '../config/constants';

// Simple OT implementation for the frontend
class TextOperation {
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

// Create operation from text change
function createOperationFromChange(oldText, newText, cursorPos = 0) {
  const op = new TextOperation();
  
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

// Convert position to offset
function positionToOffset(text, lineNumber, column) {
  const lines = text.split('\n');
  let offset = 0;
  
  for (let i = 0; i < Math.min(lineNumber - 1, lines.length); i++) {
    offset += lines[i].length + 1; // +1 for newline
  }
  
  if (lineNumber <= lines.length) {
    offset += column - 1;
  }
  
  return offset;
}

// Convert offset to position
function offsetToPosition(text, offset) {
  const lines = text.split('\n');
  let currentOffset = 0;
  
  for (let i = 0; i < lines.length; i++) {
    if (currentOffset + lines[i].length >= offset) {
      return {
        lineNumber: i + 1,
        column: offset - currentOffset + 1
      };
    }
    currentOffset += lines[i].length + 1; // +1 for newline
  }
  
  // Beyond end of text
  return {
    lineNumber: lines.length,
    column: lines[lines.length - 1].length + 1
  };
}

export const useCollaboration = (sessionId, userName = 'Anonymous') => {
  const [connected, setConnected] = useState(false);
  const [users, setUsers] = useState([]);
  const [cursors, setCursors] = useState({});
  const [code, setCode] = useState('');
  const [language, setLanguage] = useState('python');
  const wsRef = useRef(null);
  const userIdRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);
  const lastCodeRef = useRef('');
  const pendingOperationRef = useRef(null);

  // Generate random user ID
  const getUserId = () => {
    if (!userIdRef.current) {
      userIdRef.current = `user-${Math.random().toString(36).substr(2, 9)}`;
    }
    return userIdRef.current;
  };

  // Connect to WebSocket
  const connect = useCallback(() => {
    if (!sessionId || wsRef.current?.readyState === WebSocket.OPEN) return;

    const ws = new WebSocket(`${WS_BASE_URL}/ws/${sessionId}`);
    wsRef.current = ws;

    ws.onopen = () => {
      console.log('WebSocket connected');
      setConnected(true);
      
      // Join session
      ws.send(JSON.stringify({
        type: 'join',
        user: {
          id: getUserId(),
          name: userName
        }
      }));
    };

    ws.onmessage = (event) => {
      const message = JSON.parse(event.data);
      
      // Handle message inline to avoid dependency issues
      switch (message.type) {
        case 'joined':
          // Initial state when joining
          console.log('Joined event received:', message.data);
          setUsers(message.data.users || []);
          const initialCode = message.data.session.code || '';
          setCode(initialCode);
          lastCodeRef.current = initialCode;
          setLanguage(message.data.session.language || 'python');
          break;
        
        case 'user_joined':
          console.log('User joined:', message.user);
          setUsers(prev => [...prev, message.user]);
          break;
        
        case 'user_left':
          setUsers(prev => prev.filter(u => u.id !== message.user_id));
          setCursors(prev => {
            const next = { ...prev };
            delete next[message.user_id];
            return next;
          });
          break;
        
        case 'code_change':
          // Apply code change from another user
          if (message.user_id !== getUserId()) {
            const newCode = message.change.code;
            setCode(newCode);
            lastCodeRef.current = newCode;
            
            // Update transformed cursors
            if (message.transformed_cursors) {
              setCursors(prev => ({
                ...prev,
                ...message.transformed_cursors
              }));
            }
          }
          break;
        
        case 'cursor_update':
          // Update cursor position for a user
          if (message.cursor.user_id !== getUserId()) {
            setCursors(prev => ({
              ...prev,
              [message.cursor.user_id]: message.cursor
            }));
          }
          break;
        
        case 'language_change':
          if (message.user_id !== getUserId()) {
            setLanguage(message.language);
          }
          break;
        
        default:
          console.log('Unknown message type:', message.type);
      }
    };

    ws.onclose = () => {
      console.log('WebSocket disconnected');
      setConnected(false);
      wsRef.current = null;
      
      // Attempt to reconnect after 3 seconds
      reconnectTimeoutRef.current = setTimeout(() => {
        connect();
      }, 3000);
    };

    ws.onerror = (error) => {
      console.error('WebSocket error:', error);
    };
  }, [sessionId, userName]);

  // Send code change with OT
  const sendCodeChange = useCallback((newCode, cursorPosition = null) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      const oldCode = lastCodeRef.current;
      
      // Create operation
      const operation = createOperationFromChange(oldCode, newCode, cursorPosition);
      
      wsRef.current.send(JSON.stringify({
        type: 'code_change',
        change: {
          code: newCode,
          operation: operation.toDict(),
          cursor_position: cursorPosition
        }
      }));
      
      setCode(newCode);
      lastCodeRef.current = newCode;
    }
  }, []);

  // Send cursor update
  const sendCursorUpdate = useCallback((position) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      const offset = positionToOffset(
        lastCodeRef.current,
        position.lineNumber,
        position.column
      );
      
      wsRef.current.send(JSON.stringify({
        type: 'cursor_update',
        cursor: {
          position,
          offset,
          user_id: getUserId()
        }
      }));
    }
  }, []);

  // Send language change
  const sendLanguageChange = useCallback((newLanguage) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        type: 'language_change',
        language: newLanguage
      }));
      setLanguage(newLanguage);
    }
  }, []);

  // Connect on mount
  useEffect(() => {
    connect();

    return () => {
      if (reconnectTimeoutRef.current) {
        clearTimeout(reconnectTimeoutRef.current);
      }
      if (wsRef.current) {
        wsRef.current.close();
      }
    };
  }, [connect]);

  return {
    connected,
    users,
    cursors,
    code,
    language,
    sendCodeChange,
    sendCursorUpdate,
    sendLanguageChange
  };
};
