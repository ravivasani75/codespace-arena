import React, { useState, useEffect, useRef } from 'react';
import { useCollaboration } from './hooks/useCollaboration';
import { useAI } from './hooks/useAI';
import { executionAPI, collaborationAPI } from './services/api';
import SessionSetup from './components/Auth/SessionSetup';
import AppHeader from './components/Layout/AppHeader';
import CodeEditor from './components/Editor/CodeEditor';
import OutputPanel from './components/Execution/OutputPanel';
import AIAssistantPanel from './components/AI/AIAssistantPanel';
import FeaturePreview from './components/Layout/FeaturePreview';

function App() {
  // Session state
  const [sessionId, setSessionId] = useState(null);
  const [userName, setUserName] = useState('');
  const [isJoining, setIsJoining] = useState(false);
  const [shouldConnect, setShouldConnect] = useState(false);

  // Editor state
  const editorRef = useRef(null);

  const isSettingPositionRef = useRef(false);

  // Execution state
  const [output, setOutput] = useState('');
  const [error, setError] = useState('');
  const [isRunning, setIsRunning] = useState(false);
  const [stats, setStats] = useState(null);

  // Extract session ID from URL if present
  useEffect(() => {
    const urlParams = new URLSearchParams(window.location.search);
    const urlSessionId = urlParams.get('session');
    if (urlSessionId) {
      setSessionId(urlSessionId);
    }
  }, []);

  // Collaboration hook 
  const {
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
  } = useCollaboration(shouldConnect ? sessionId : null, userName);

  // AI hook
  const {
    isLoading: isAILoading,
    analysis,
    analyzeCode,
    naturalToCode
  } = useAI();

  // Handle session creation/joining
  const handleStartCollaboration = async () => {
    if (!userName.trim()) {
      alert('Please enter your name');
      return;
    }

    setIsJoining(true);

    try {
      if (!sessionId) {
        const data = await collaborationAPI.createSession();
        setSessionId(data.session_id);
        window.history.pushState({}, '', `?session=${data.session_id}`);
      }
      setShouldConnect(true);
    } catch (err) {
      alert('Failed to create session');
      console.error(err);
    } finally {
      setIsJoining(false);
    }
  };

  // Handle code execution
  const executeCode = async () => {
    setIsRunning(true);
    setOutput('');
    setError('');
    setStats(null);

    try {
      console.log('Executing code:', { code: code.substring(0, 50), language });
      const result = await executionAPI.executeCode(code, language);

      if (result.success) {
        setOutput(result.output);
        setStats({
          executionTime: result.execution_time,
          memoryUsage: result.memory_usage
        });
      } else {
        setError(result.error);
      }
    } catch (err) {
      console.error('Execution error:', err);
      setError(`Failed to execute: ${err.message}`);
    } finally {
      setIsRunning(false);
    }
  };

  // Handle share button click
  const copyShareLink = () => {
    const link = `${window.location.origin}?session=${sessionId}`;
    navigator.clipboard.writeText(link);
    alert('Share link copied to clipboard!');
  };

  // Handle editor mount
  const handleEditorDidMount = (editor, monaco) => {
    editorRef.current = editor;
    window.monaco = monaco;

    // Register editor with collaboration hook
    setEditorRef(editor);

    // Configure editor for better cursor handling
    editor.updateOptions({
      cursorSmoothCaretAnimation: true, // Changed to true for better UX
      cursorBlinking: 'smooth',
      smoothScrolling: true,
    });

    // Track cursor position changes with better debouncing
    let cursorTimeout;
    let lastSentPosition = null;

    const syncInterval = setInterval(() => {
      if (editor.getModel()) {
        const position = editor.getPosition();
        if (position) {
          const currentCursor = {
            lineNumber: position.lineNumber,
            column: position.column
          };
          
          // Check if position has drifted from what we think it should be
          if (lastSentPosition && 
              (Math.abs(lastSentPosition.lineNumber - currentCursor.lineNumber) > 0 ||
              Math.abs(lastSentPosition.column - currentCursor.column) > 1)) {
            updateLocalCursor(currentCursor);
            sendCursorUpdate(currentCursor);
            lastSentPosition = currentCursor;
          }
        }
      }
    }, 1000); // Sync every second

    
    editor.onDidChangeCursorPosition((e) => {
      // Skip if this is from a content change (we handle that in onChange)
      if (e.source === 'modelChange') {
        return;
      }
      
      // Check if this is a programmatic change
      if (e.reason === monaco.editor.CursorChangeReason.RecoverFromMarkers) {
        return;
      }
      
      const newPosition = {
        lineNumber: e.position.lineNumber,
        column: e.position.column
      };
      
      // Check if position actually changed
      if (lastSentPosition && 
          lastSentPosition.lineNumber === newPosition.lineNumber && 
          lastSentPosition.column === newPosition.column) {
        return;
      }

      clearTimeout(cursorTimeout);
      updateLocalCursor(newPosition);

      // Increase debounce time for better performance
      cursorTimeout = setTimeout(() => {
        sendCursorUpdate(newPosition);
        lastSentPosition = newPosition;
      }, 100); // Increased from 50ms
    });

    return () => {
      clearInterval(syncInterval);
      clearTimeout(cursorTimeout);
    };
  };

  const handleCodeChange = (value, event) => {
    if (isSettingPositionRef.current) {
      return;
    }

    // Always get the current cursor position
    let cursorPos = null;
    if (editorRef.current) {
      const position = editorRef.current.getPosition();
      if (position) {
        cursorPos = {
          lineNumber: position.lineNumber,
          column: position.column
        };
        
        // Update local cursor immediately
        updateLocalCursor(cursorPos);
      }
    }

    sendCodeChange(value || '', cursorPos);
  };
  
  // Handle accepting AI suggestion
  const handleAcceptSuggestion = (suggestion) => {
    if (!editorRef.current) return;

    const editor = editorRef.current;
    const position = editor.getPosition();
    if (position) {
      const model = editor.getModel();
      const currentLineNumber = position.lineNumber;

      // Insert a new line after current position
      editor.executeEdits('ai-newline', [{
        range: new window.monaco.Range(
          currentLineNumber,
          model.getLineMaxColumn(currentLineNumber),
          currentLineNumber,
          model.getLineMaxColumn(currentLineNumber)
        ),
        text: '\n',
        forceMoveMarkers: true
      }]);

      // Insert the generated code on the new line
      const range = new window.monaco.Range(
        currentLineNumber + 1,
        1,
        currentLineNumber + 1,
        1
      );

      editor.executeEdits('ai-suggestion', [{
        range: range,
        text: suggestion,
        forceMoveMarkers: true
      }]);

      // Update code in collaboration
      handleCodeChange(editor.getValue());
    }
  };

  // Update cursor decorations when cursors or users change
  useEffect(() => {
    if (!editorRef.current || !window.monaco) return;

    const editor = editorRef.current;
    const monaco = window.monaco;

    // Create decoration collection for better performance
    const decorationCollection = editor.createDecorationsCollection([]);

    const updateDecorations = () => {
      const newDecorations = [];
      const currentUserId = users.find(u => u.name === userName)?.id;

      Object.entries(cursors).forEach(([userId, cursor]) => {
        // Don't show decoration for current user
        if (cursor.user_id === currentUserId) return;

        const user = users.find(u => u.id === cursor.user_id);
        if (!user || !cursor.position) return;

        const position = cursor.position;
        if (!position.lineNumber || !position.column || 
            position.lineNumber < 1 || position.column < 1) {
          return;
        }

        const userIndex = users.findIndex(u => u.id === cursor.user_id);
        const colorIndex = userIndex % 5;

        // Create cursor decoration
        newDecorations.push({
          range: new monaco.Range(
            position.lineNumber,
            position.column,
            position.lineNumber,
            position.column
          ),
          options: {
            className: `other-user-cursor cursor-color-${colorIndex}`,
            hoverMessage: { value: `${user.name} is here` },
            stickiness: monaco.editor.TrackedRangeStickiness.NeverGrowsWhenTypingAtEdges,
            zIndex: 100 + userIndex,
            after: {
              content: ` ${user.name} `,
              inlineClassName: `cursor-name-label cursor-label-color-${colorIndex}`
            }
          }
        });
      });

      decorationCollection.set(newDecorations);
    };

    updateDecorations();

    return () => {
      decorationCollection.clear();
    };
  }, [cursors, users, userName]);

  // Show session setup if not connected
  if (!shouldConnect) {
    return (
      <SessionSetup
        sessionId={sessionId}
        userName={userName}
        setUserName={setUserName}
        isJoining={isJoining}
        onStartCollaboration={handleStartCollaboration}
      />
    );
  }

  return (
    <div className="min-h-screen bg-gray-900 text-gray-100 p-4">
      <div className="max-w-7xl mx-auto">
        <AppHeader
          users={users}
          connected={connected}
          onShareClick={copyShareLink}
        />

        <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
          <CodeEditor
            code={code}
            language={language}
            isRunning={isRunning}
            users={users}
            cursors={cursors}
            currentUserName={userName}
            onLanguageChange={sendLanguageChange}
            onExecute={executeCode}
            onCodeChange={handleCodeChange}
            onEditorMount={handleEditorDidMount}
          />

          <OutputPanel
            output={output}
            error={error}
            isRunning={isRunning}
            stats={stats}
          />

          <AIAssistantPanel
            code={code}
            language={language}
            analysis={analysis}
            isLoading={isAILoading}
            onAnalyze={analyzeCode}
            onNaturalToCode={naturalToCode}
            onAcceptSuggestion={handleAcceptSuggestion}
          />
        </div>

        <FeaturePreview />
      </div>
    </div>
  );
}

export default App;
