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
  const decorationIdsRef = useRef([]);
  const lastCursorsRef = useRef({});
  const [cursorPosition, setCursorPosition] = useState({ lineNumber: 1, column: 1 });
  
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
    sendLanguageChange
  } = useCollaboration(shouldConnect ? sessionId : null, userName);

  // AI hook
  const {
    suggestions,
    isLoading: isAILoading,
    analysis,
    getCompletions,
    analyzeCode,
    naturalToCode,
    clearSuggestions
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
    
    // Track cursor position changes with debouncing
    let cursorTimeout;
    editor.onDidChangeCursorPosition((e) => {
      clearTimeout(cursorTimeout);
      
      // Update local cursor position for AI
      setCursorPosition({
        lineNumber: e.position.lineNumber,
        column: e.position.column
      });
      
      // Send to other users
      cursorTimeout = setTimeout(() => {
        sendCursorUpdate({
          lineNumber: e.position.lineNumber,
          column: e.position.column
        });
      }, 50);
    });
    
    // Track content changes for AI suggestions
    let aiTimeout;
    editor.onDidChangeModelContent(() => {
      clearTimeout(aiTimeout);
      aiTimeout = setTimeout(() => {
        const position = editor.getPosition();
        if (position) {
          getCompletions(editor.getValue(), language, {
            lineNumber: position.lineNumber,
            column: position.column
          });
        }
      }, 1000); // Increased to 1 second delay
    });
  };

  // Handle accepting AI suggestion
  const handleAcceptSuggestion = (suggestion, isNaturalLanguage = false) => {
    if (!editorRef.current) return;
    
    const editor = editorRef.current;
    const position = editor.getPosition();
    if (position) {
      let range;
      
      if (isNaturalLanguage) {
        // For natural language to code - always insert on new line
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
        range = new window.monaco.Range(
          currentLineNumber + 1,
          1,
          currentLineNumber + 1,
          1
        );
      } else {
        // For code completion, insert at cursor
        range = new window.monaco.Range(
          position.lineNumber,
          position.column,
          position.lineNumber,
          position.column
        );
      }
      
      editor.executeEdits('ai-suggestion', [{
        range: range,
        text: suggestion,
        forceMoveMarkers: true
      }]);
      
      // Update code in collaboration
      sendCodeChange(editor.getValue());
      clearSuggestions();
    }
  };

  // Update cursor decorations when cursors or users change
  useEffect(() => {
    if (!editorRef.current || !window.monaco) return;
    
    const editor = editorRef.current;
    const monaco = window.monaco;
    
    // Check if cursors actually changed
    const cursorsChanged = JSON.stringify(cursors) !== JSON.stringify(lastCursorsRef.current);
    if (!cursorsChanged && decorationIdsRef.current.length > 0) {
      return;
    }
    lastCursorsRef.current = { ...cursors };
    
    // Remove old decorations
    if (decorationIdsRef.current.length > 0) {
      editor.deltaDecorations(decorationIdsRef.current, []);
    }
    
    // Create new decorations
    const newDecorations = [];
    const currentUserId = users.find(u => u.name === userName)?.id;
    
    Object.entries(cursors).forEach(([userId, cursor]) => {
      if (cursor.user_id === currentUserId) return;
      
      const user = users.find(u => u.id === cursor.user_id);
      if (!user || !cursor.position) return;
      
      const userIndex = users.findIndex(u => u.id === cursor.user_id);
      const colorIndex = userIndex % 5;
      
      newDecorations.push({
        range: new monaco.Range(
          cursor.position.lineNumber,
          cursor.position.column,
          cursor.position.lineNumber,
          cursor.position.column + 1
        ),
        options: {
          className: `other-user-cursor cursor-color-${colorIndex}`,
          hoverMessage: { value: `${user.name} is here` },
          stickiness: monaco.editor.TrackedRangeStickiness.AlwaysGrowsWhenTypingAtEdges,
          zIndex: 100 + userIndex
        }
      });
    });
    
    decorationIdsRef.current = editor.deltaDecorations([], newDecorations);
    
    return () => {
      if (editorRef.current && decorationIdsRef.current.length > 0) {
        editorRef.current.deltaDecorations(decorationIdsRef.current, []);
        decorationIdsRef.current = [];
      }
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
            onLanguageChange={sendLanguageChange}
            onExecute={executeCode}
            onCodeChange={(value) => sendCodeChange(value || '')}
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
            suggestions={suggestions}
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
