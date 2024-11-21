import { useState, useEffect, useCallback, useRef } from 'react';
import { WS_BASE_URL } from '../config/constants';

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

class CursorTransformer {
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

// Create operation from text change
function createOperationFromChange(oldText, newText, cursorPos = 0) {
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

// Convert position to offset
function positionToOffset(text, lineNumber, column) {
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

// Convert offset to position
function offsetToPosition(text, offset) {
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
  const pendingOperationsRef = useRef([]); // Queue of operations sent but not acknowledged
  const serverCodeRef = useRef(''); // Last acknowledged server state
  const clientVersionRef = useRef(0); // Client's view of the version
  const monacoContentRef = useRef(''); 
  const lastReconciledPositionRef = useRef(null);
  const isTypingRef = useRef(false);
  const typingTimeoutRef = useRef(null);

  const localCursorRef = useRef({ lineNumber: 1, column: 1 });
  const editorRef = useRef(null);
  
  const isApplyingRemoteChangeRef = useRef(false);

  // Generate random user ID
  const getUserId = () => {
    if (!userIdRef.current) {
      userIdRef.current = `user-${Math.random().toString(36).substr(2, 9)}`;
    }
    return userIdRef.current;
  };

  const applyOperation = (text, operation) => {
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
  };

  const syncEditorContent = useCallback((content) => {
    if (editorRef.current && monacoContentRef.current !== content) {
      const model = editorRef.current.getModel();
      const position = editorRef.current.getPosition();
      
      // Only update if content is actually different
      if (model.getValue() !== content) {
        // Use a single edit operation to preserve undo stack
        model.pushEditOperations(
          [],
          [{
            range: model.getFullModelRange(),
            text: content
          }],
          () => null
        );
        
        // Restore cursor position
        if (position) {
          editorRef.current.setPosition(position);
        }
      }
      
      monacoContentRef.current = content;
    }
    setCode(content);
  }, []);

  const setEditorRef = useCallback((editor) => {
    editorRef.current = editor;
  }, []);

  const updateLocalCursor = useCallback((position) => {
    const offset = positionToOffset(lastCodeRef.current, position.lineNumber, position.column);
    const currentUserId = getUserId();

    // Update local cursor in state for UserPresence display
    setCursors(prev => ({
      ...prev,
      [currentUserId]: {
        user_id: currentUserId,
        position,
        offset
      }
    }));

    localCursorRef.current = position;
  }, []);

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

      switch (message.type) {
        case 'joined':
          console.log('Joined event received:', message.data);
          setUsers(message.data.users || []);
          const initialCode = message.data.session.code || '';
          
          // Sync initial content
          syncEditorContent(initialCode);
          lastCodeRef.current = initialCode;
          serverCodeRef.current = initialCode;
          monacoContentRef.current = initialCode;
          clientVersionRef.current = message.data.session.version || 0;
          setLanguage(message.data.session.language || 'python');
          
          if (message.data.cursors) {
            setCursors(message.data.cursors);
          }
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
            isApplyingRemoteChangeRef.current = true;
            
            const newCode = message.change.code;
            
            if (editorRef.current) {
              const model = editorRef.current.getModel();
              
              // Get full range of current content
              const fullRange = model.getFullModelRange();
              
              // Apply edit with executeEdits for better control
              editorRef.current.executeEdits('remote-change', [{
                range: fullRange,
                text: newCode,
                forceMoveMarkers: false
              }]);
              
              // Apply transformed cursors
              if (message.transformed_cursors) {
                setCursors(prev => ({
                  ...prev,
                  ...message.transformed_cursors
                }));
                
                const currentUserId = getUserId();
                const serverCursor = message.transformed_cursors[currentUserId];
                
                if (serverCursor?.position) {
                  localCursorRef.current = serverCursor.position;
                  
                  // Reveal position without jumping
                  try {
                    editorRef.current.setPosition(serverCursor.position);
                  } catch (error) {
                    console.error('Error setting cursor position:', error);
                  }
                }
              }
            } else {
              setCode(newCode);
              if (message.transformed_cursors) {
                setCursors(prev => ({
                  ...prev,
                  ...message.transformed_cursors
                }));
              }
            }
            
            lastCodeRef.current = newCode;
            isApplyingRemoteChangeRef.current = false;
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

        // Update the message handler for remote operations
        case 'remote_operation':
          if (message.user_id !== getUserId()) {
            isApplyingRemoteChangeRef.current = true;
            
            const serverOperation = TextOperation.fromDict(message.operation);
            
            // Transform all our pending operations against this server operation
            const transformedPending = [];
            let transformedServerOp = serverOperation;
            
            for (const pendingOp of pendingOperationsRef.current) {
              try {
                const [transformedPendingOp, newServerOp] = transformOperations(pendingOp, transformedServerOp);
                transformedPending.push(transformedPendingOp);
                transformedServerOp = newServerOp;
              } catch (error) {
                console.error('Failed to transform pending operation:', error);
                wsRef.current.send(JSON.stringify({ type: 'request_resync' }));
                isApplyingRemoteChangeRef.current = false;
                return;
              }
            }
            
            // Update pending operations with transformed versions
            pendingOperationsRef.current = transformedPending;
            
            // Apply the transformed server operation to our server state
            serverCodeRef.current = applyOperation(serverCodeRef.current, transformedServerOp);
            clientVersionRef.current = message.version;
            
            // Rebuild our local state: server state + pending operations
            let newLocalCode = serverCodeRef.current;
            for (const pendingOp of pendingOperationsRef.current) {
              newLocalCode = applyOperation(newLocalCode, pendingOp);
            }
            
            // Transform local cursor position against the server operation
            const currentUserId = getUserId();
            let newCursorPosition = localCursorRef.current;
            
            if (editorRef.current) {
              const currentPosition = editorRef.current.getPosition();
              if (currentPosition) {
                // Convert to offset for transformation
                const currentOffset = positionToOffset(
                  lastCodeRef.current,
                  currentPosition.lineNumber,
                  currentPosition.column
                );
                
                // Transform the cursor position
                const transformedCursor = CursorTransformer.transformCursor(
                  { offset: currentOffset },
                  transformedServerOp,
                  false // This is not our own operation
                );
                
                // Convert back to position
                newCursorPosition = offsetToPosition(newLocalCode, transformedCursor.offset);
              }
            }
            
            // Update editor
            if (editorRef.current && newLocalCode !== monacoContentRef.current) {
              const model = editorRef.current.getModel();
              
              model.pushEditOperations(
                [],
                [{
                  range: model.getFullModelRange(),
                  text: newLocalCode
                }],
                () => null
              );
              
              // Set the transformed cursor position
              editorRef.current.setPosition(newCursorPosition);
              
              monacoContentRef.current = newLocalCode;
            }
            
            lastCodeRef.current = newLocalCode;
            setCode(newLocalCode);
            
            // Update cursors (including our transformed local cursor)
            if (message.transformed_cursors) {
              setCursors(prev => ({
                ...prev,
                ...message.transformed_cursors,
                [currentUserId]: {
                  user_id: currentUserId,
                  position: newCursorPosition,
                  offset: positionToOffset(newLocalCode, newCursorPosition.lineNumber, newCursorPosition.column)
                }
              }));
            } else {
              // Even if no transformed cursors from server, update our local cursor
              setCursors(prev => ({
                ...prev,
                [currentUserId]: {
                  user_id: currentUserId,
                  position: newCursorPosition,
                  offset: positionToOffset(newLocalCode, newCursorPosition.lineNumber, newCursorPosition.column)
                }
              }));
            }
            
            // Update local cursor ref
            localCursorRef.current = newCursorPosition;
            
            isApplyingRemoteChangeRef.current = false;
          }
          break;

        case 'resync':
          console.warn('Resyncing with server state');
          
          // Clear all pending operations
          pendingOperationsRef.current = [];
          
          serverCodeRef.current = message.code;
          syncEditorContent(message.code);
          lastCodeRef.current = message.code;
          monacoContentRef.current = message.code;
          clientVersionRef.current = message.version;
          
          // If history is provided, we could replay it for smoother UX
          if (message.history && message.history.length > 0) {
            console.log(`Received ${message.history.length} historical operations`);
          }
          
          break;

        case 'operation_ack':
          const newVersion = message.version;
          
          if (pendingOperationsRef.current.length > 0) {
            // Remove the acknowledged operation
            const ackedOp = pendingOperationsRef.current.shift();
            
            // Update server state to include this operation
            serverCodeRef.current = applyOperation(serverCodeRef.current, ackedOp);
            clientVersionRef.current = newVersion;
          }
          
          // Update cursor position if provided by server
          if (message.your_cursor) {
            const position = message.your_cursor.position;
            if (position && editorRef.current) {
              localCursorRef.current = position;
              
              // Update editor position
              try {
                editorRef.current.setPosition(position);
              } catch (error) {
                console.error('Error setting cursor position:', error);
              }
              
              // Update cursor in state
              const currentUserId = getUserId();
              setCursors(prev => ({
                ...prev,
                [currentUserId]: {
                  user_id: currentUserId,
                  position: position,
                  offset: message.your_cursor.offset || positionToOffset(lastCodeRef.current, position.lineNumber, position.column)
                }
              }));
            }
          }

          setTimeout(reconcileCursorPosition, 50);
          break;

        case 'language_change':
          if (message.user_id !== getUserId()) {
            setLanguage(message.language);
          }
          break;

        case 'error':
          console.error('Server error:', message.message);
          if (message.code !== undefined && message.version !== undefined) {
            pendingOperationsRef.current = [];
            
            serverCodeRef.current = message.code;
            syncEditorContent(message.code);
            lastCodeRef.current = message.code;
            clientVersionRef.current = message.version;            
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
  }, [sessionId, userName, updateLocalCursor]);

  const reconcileCursorPosition = useCallback(() => {
    if (!editorRef.current || pendingOperationsRef.current.length > 0) {
      return;
    }
    
    const currentPosition = editorRef.current.getPosition();
    if (!currentPosition) return;
    
    const currentUserId = getUserId();
    const storedCursor = cursors[currentUserId];
    
    if (storedCursor && storedCursor.position) {
      const storedPos = storedCursor.position;
      
      // If positions don't match, trust the stored position
      if (currentPosition.lineNumber !== storedPos.lineNumber ||
          currentPosition.column !== storedPos.column) {
        
        // Only reconcile if we haven't just done so
        const reconcileKey = `${storedPos.lineNumber}:${storedPos.column}`;
        if (lastReconciledPositionRef.current !== reconcileKey) {
          lastReconciledPositionRef.current = reconcileKey;
          
          try {
            editorRef.current.setPosition(storedPos);
          } catch (error) {
            console.error('Failed to reconcile cursor position:', error);
          }
        }
      }
    }
  }, [cursors]);

    // Send cursor update
  const sendCursorUpdate = useCallback((position, force = false) => {
    if (isApplyingRemoteChangeRef.current) {
      return;
    }
    
    // Don't send cursor updates if we have pending operations
    // The cursor will be sent with the operation acknowledgment
    if (!force && pendingOperationsRef.current.length > 0) {
      return;
    }

    if (!force && isTypingRef.current) {
      return;
    }
    
    if (wsRef.current?.readyState === WebSocket.OPEN && lastCodeRef.current !== undefined) {
      const code = lastCodeRef.current;
      const lines = code.split('\n');
      
      const validatedPosition = {
        lineNumber: Math.max(1, Math.min(position.lineNumber || 1, lines.length || 1)),
        column: Math.max(1, position.column || 1)
      };
      
      // Validate column against line length
      if (validatedPosition.lineNumber <= lines.length) {
        const lineLength = lines[validatedPosition.lineNumber - 1]?.length || 0;
        validatedPosition.column = Math.min(validatedPosition.column, lineLength + 1);
      }
      
      const offset = positionToOffset(
        code,
        validatedPosition.lineNumber,
        validatedPosition.column
      );

      // Update local tracking
      updateLocalCursor(validatedPosition);

      wsRef.current.send(JSON.stringify({
        type: 'cursor_update',
        cursor: {
          position: validatedPosition,
          offset,
          user_id: getUserId()
        }
      }));
    }
  }, [updateLocalCursor]);

  // Send code change with OT
  const sendCodeChange = useCallback((newCode, cursorPosition = null) => {
    if (isApplyingRemoteChangeRef.current) {
      return; 
    }

    // Mark as typing
    isTypingRef.current = true;
    clearTimeout(typingTimeoutRef.current);
    typingTimeoutRef.current = setTimeout(() => {
      isTypingRef.current = false;
      
      // Send a cursor update after typing stops
      if (editorRef.current) {
        const pos = editorRef.current.getPosition();
        if (pos) {
          sendCursorUpdate(pos, true); // Force update after typing
        }
      }
    }, 300); // Consider typing stopped after 300ms of inactivity
  
    monacoContentRef.current = newCode;
    
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      let baseCode = serverCodeRef.current || '';
      
      // Apply any pending (unacknowledged) operations to get the expected base
      for (const pendingOp of pendingOperationsRef.current) {
        baseCode = applyOperation(baseCode, pendingOp);
      }
      
      // Now create the operation from this base to the new code
      const operation = createOperationFromChange(baseCode, newCode, cursorPosition);
      
      // Validate the operation
      if (operation.baseLength !== baseCode.length) {
        console.error('Operation base length mismatch:', operation.baseLength, 'vs', baseCode.length);
        wsRef.current.send(JSON.stringify({ type: 'request_resync' }));
        return;
      }
      
      // Add to pending operations immediately
      pendingOperationsRef.current.push(operation);
      
      // Update local state
      lastCodeRef.current = newCode;
      setCode(newCode);
      
      // Get current cursor position if not provided
      let actualCursorPos = cursorPosition;
      if (!actualCursorPos && editorRef.current) {
        const pos = editorRef.current.getPosition();
        if (pos) {
          actualCursorPos = {
            lineNumber: pos.lineNumber,
            column: pos.column
          };
        }
      }
      
      // Send the operation with the server version it's based on
      wsRef.current.send(JSON.stringify({
        type: 'code_change',
        version: clientVersionRef.current + pendingOperationsRef.current.length - 1,
        change: {
          operation: operation.toDict(),
          cursor_position: actualCursorPos
        }
      }));
      
      if (actualCursorPos) {
        updateLocalCursor(actualCursorPos);
      }
    }
  }, [updateLocalCursor, sendCursorUpdate]);
    
  const transformOperations = useCallback((op1, op2) => {
    // This is a simplified version - you should match the server's transform logic exactly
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
  }, []);

  const transformPendingOperations = useCallback((serverOperation) => {
    // Transform all pending operations against the server operation
    const transformed = [];
    let serverOp = serverOperation;
    
    for (const pendingOp of pendingOperationsRef.current) {
      // Transform the operations
      try {
        // We need to implement the transform function on the client side
        const [transformedPending, transformedServer] = transformOperations(pendingOp, serverOp);
        transformed.push(transformedPending);
        serverOp = transformedServer;
      } catch (error) {
        console.error('Failed to transform operations:', error);
        // If transformation fails, clear pending and resync
        pendingOperationsRef.current = [];
        return null;
      }
    }
    
    pendingOperationsRef.current = transformed;
    return serverOp;
  }, [transformOperations]);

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
    sendLanguageChange,
    setEditorRef,
    updateLocalCursor
  };
};
