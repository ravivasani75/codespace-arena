import { useState, useEffect, useCallback, useRef } from 'react';
import { WS_BASE_URL } from '../config/constants';

export const useCollaboration = (sessionId, userName = 'Anonymous') => {
  const [connected, setConnected] = useState(false);
  const [users, setUsers] = useState([]);
  const [cursors, setCursors] = useState({});
  const [code, setCode] = useState('');
  const [language, setLanguage] = useState('python');
  const wsRef = useRef(null);
  const userIdRef = useRef(null);
  const reconnectTimeoutRef = useRef(null);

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
          setCode(message.data.session.code || '');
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
            setCode(message.change.code);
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

  // Send code change with operation details
  const sendCodeChange = useCallback((newCode, changes = null) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      // Calculate the change operation for cursor transformation
      let operation = null;
      if (changes && changes.length > 0) {
        const change = changes[0]; // Handle first change for simplicity
        operation = {
          rangeOffset: change.rangeOffset,
          rangeLength: change.rangeLength,
          text: change.text,
          forceMoveMarkers: false
        };
      }
      
      wsRef.current.send(JSON.stringify({
        type: 'code_change',
        change: {
          code: newCode,
          operation: operation
        }
      }));
      setCode(newCode);
    }
  }, []);

  // Send cursor update
  const sendCursorUpdate = useCallback((position) => {
    if (wsRef.current?.readyState === WebSocket.OPEN) {
      wsRef.current.send(JSON.stringify({
        type: 'cursor_update',
        cursor: {
          position,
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
