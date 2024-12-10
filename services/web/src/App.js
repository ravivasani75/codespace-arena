import { useState, useEffect, useRef } from 'react';
import { ChevronLeft, ChevronRight, Bot } from 'lucide-react';
import { useCollaboration } from './hooks/useCollaboration';
import { useAI } from './hooks/useAI';
import { useCodeExecution } from './hooks/useCodeExecution';
import { collaborationAPI } from './services/api';
import { ToastProvider, useToast } from './contexts/ToastContext';
import SessionSetup from './components/Auth/SessionSetup';
import AppHeader from './components/Layout/AppHeader';
import CodeEditor from './components/Editor/CodeEditor';
import OutputPanel from './components/Execution/OutputPanel';
import AIAssistantPanel from './components/AI/AIAssistantPanel';
import ErrorBoundary from './components/Layout/ErrorBoundary';
import StatusBar from './components/Layout/StatusBar';

function App() {
  // Session state
  const [sessionId, setSessionId] = useState(null);
  const [userName, setUserName] = useState('');
  const [isJoining, setIsJoining] = useState(false);
  const [shouldConnect, setShouldConnect] = useState(false);

  // UI state
  const [showAIPanel, setShowAIPanel] = useState(() => window.innerWidth >= 768);
  const [showOutputPanel, setShowOutputPanel] = useState(true);
  const [isDraggingOutputPanel, setIsDraggingOutputPanel] = useState(false);
  const [outputPanelHeight, setOutputPanelHeight] = useState(200);
  const [theme, setTheme] = useState(() => {
    // Check system preference if no saved theme
    const savedTheme = localStorage.getItem('codespace-theme');
    if (savedTheme) return savedTheme;

    if (window.matchMedia && window.matchMedia('(prefers-color-scheme: dark)').matches) {
      return 'dark';
    }
    return 'light';
  });

  // Refs
  const editorRef = useRef(null);
  const isSettingPositionRef = useRef(false);
  const mainContainerRef = useRef(null);

  const toast = useToast();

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
  } = useCollaboration(shouldConnect ? sessionId : null, userName, toast);

  // Code execution hook
  const { output, error, isRunning, stats, executeCode } = useCodeExecution();

  // AI hook
  const {
    isLoading: isAILoading,
    analysis,
    analyzeCode,
    naturalToCode
  } = useAI();

  // Get current user cursor
  const currentUserId = users.find(u => u.name === userName)?.id;
  const currentUserCursor = cursors[currentUserId];
  const cursorPosition = currentUserCursor?.position || { lineNumber: 1, column: 1 };

  useEffect(() => {
    if (connected && shouldConnect) {
      toast.success('Connected to session! 🔗', 2000);
    }
  }, [connected, shouldConnect]);

  // Handle session creation/joining
  const handleStartCollaboration = async () => {
    if (!userName.trim()) {
      toast.warning('Please enter your name to continue', 4000);
      return;
    }

    setIsJoining(true);

    try {
      if (!sessionId) {
        const data = await collaborationAPI.createSession();
        setSessionId(data.session_id);
        window.history.pushState({}, '', `?session=${data.session_id}`);
        toast.success('Session created successfully! 🎉', 3000);
      } else {
        toast.info('Joining session...', 2000);
      }
      setShouldConnect(true);
    } catch (err) {
      toast.error('Failed to create session. Please try again.', 5000);
      console.error(err);
    } finally {
      setIsJoining(false);
    }
  };

  // Handle code execution
  const handleExecuteCode = async () => {
    try {
      await executeCode(code, language);
    } catch (error) {
      toast.error('Execution failed. Check output for details.', 4000);
    }
  };

  // Handle share button click - with fallback
  const copyShareLink = async () => {
    const link = `${window.location.origin}?session=${sessionId}`;

    try {
      if (navigator.clipboard && navigator.clipboard.writeText) {
        await navigator.clipboard.writeText(link);
        toast.success('Share link copied to clipboard! 📋', 3000);
      } else {
        // Fallback method
        const textArea = document.createElement('textarea');
        textArea.value = link;
        textArea.style.position = 'fixed';
        textArea.style.left = '-999999px';
        document.body.appendChild(textArea);
        textArea.focus();
        textArea.select();

        try {
          document.execCommand('copy');
          toast.success('Share link copied to clipboard! 📋', 3000);
        } catch (err) {
          // Show link in toast with copy button
          toast.info(
            <div className="flex items-center gap-2">
              <span className="text-xs truncate">{link}</span>
              <button
                onClick={() => {
                  navigator.clipboard.writeText(link);
                  toast.success('Copied!', 1500);
                }}
                className="px-2 py-1 bg-blue-600 hover:bg-blue-700 rounded text-xs"
              >
                Copy
              </button>
            </div>,
            10000
          );
        } finally {
          document.body.removeChild(textArea);
        }
      }
    } catch (err) {
      console.error('Failed to copy:', err);
      toast.error('Failed to copy link.', 5000);
    }
  };

  // Handle editor mount
  const handleEditorDidMount = (editor, monaco) => {
    editorRef.current = editor;
    window.monaco = monaco;

    // Register editor with collaboration hook
    setEditorRef(editor);

    // Configure editor for better cursor handling
    editor.updateOptions({
      cursorSmoothCaretAnimation: true,
      cursorBlinking: 'smooth',
      smoothScrolling: true,
    });

    // Update theme
    monaco.editor.setTheme(theme === 'dark' ? 'vs-dark' : 'vs');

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

          if (!lastSentPosition ||
            lastSentPosition.lineNumber !== currentCursor.lineNumber ||
            lastSentPosition.column !== currentCursor.column) {
            sendCursorUpdate(currentCursor);
            lastSentPosition = currentCursor;
          }
        }
      }
    }, 500);

    editor.onDidChangeCursorPosition((e) => {
      if (e.source === 'modelChange') {
        return;
      }

      if (e.reason === monaco.editor.CursorChangeReason.RecoverFromMarkers) {
        return;
      }

      const newPosition = {
        lineNumber: e.position.lineNumber,
        column: e.position.column
      };

      if (lastSentPosition &&
        lastSentPosition.lineNumber === newPosition.lineNumber &&
        lastSentPosition.column === newPosition.column) {
        return;
      }

      clearTimeout(cursorTimeout);
      updateLocalCursor(newPosition);

      cursorTimeout = setTimeout(() => {
        sendCursorUpdate(newPosition);
        lastSentPosition = newPosition;
      }, 100);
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

    let cursorPos = null;
    if (editorRef.current) {
      const position = editorRef.current.getPosition();
      if (position) {
        cursorPos = {
          lineNumber: position.lineNumber,
          column: position.column
        };

        updateLocalCursor(cursorPos);
      }
    }

    sendCodeChange(value || '', cursorPos);
  };

  // Handle accepting AI suggestion
  const handleAcceptSuggestion = (suggestion) => {
    if (!editorRef.current) {
      toast.error('Editor not ready. Please try again.', 3000);
      return;
    }

    const editor = editorRef.current;
    const position = editor.getPosition();
    if (position) {
      const model = editor.getModel();
      const currentLineNumber = position.lineNumber;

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

      handleCodeChange(editor.getValue());
    }

    toast.success('AI suggestion added to editor! 🤖', 2000);
  };

  // Update cursor decorations when cursors or users change
  useEffect(() => {
    if (!editorRef.current || !window.monaco) return;

    const editor = editorRef.current;
    const monaco = window.monaco;

    // Update editor theme
    monaco.editor.setTheme(theme === 'dark' ? 'vs-dark' : 'vs');

    const decorationCollection = editor.createDecorationsCollection([]);

    const updateDecorations = () => {
      const newDecorations = [];
      const currentUserId = users.find(u => u.name === userName)?.id;

      Object.entries(cursors).forEach(([userId, cursor]) => {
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
  }, [cursors, users, userName, theme]);

  const handleThemeToggle = () => {
    const newTheme = theme === 'dark' ? 'light' : 'dark';
    setTheme(newTheme);
    localStorage.setItem('codespace-theme', newTheme);
  };

  useEffect(() => {
    const handleKeyPress = (e) => {
      // Ctrl/Cmd + Enter to run code
      if ((e.ctrlKey || e.metaKey) && e.key === 'Enter') {
        e.preventDefault();
        handleExecuteCode();
      }

      // Ctrl/Cmd + S to share
      if ((e.ctrlKey || e.metaKey) && e.key === 's') {
        e.preventDefault();
        copyShareLink();
      }
    };

    window.addEventListener('keydown', handleKeyPress);
    return () => window.removeEventListener('keydown', handleKeyPress);
  }, [handleExecuteCode, copyShareLink]);

  // Show session setup if not connected
  if (!shouldConnect) {
    return (
      <SessionSetup
        sessionId={sessionId}
        userName={userName}
        setUserName={setUserName}
        isJoining={isJoining}
        onStartCollaboration={handleStartCollaboration}
        theme={theme}
        onThemeToggle={handleThemeToggle}
      />
    );
  }

  const outputHandleHoverClass =
    theme === 'dark' ? 'hover:bg-blue-600' : 'hover:bg-blue-500';

  const outputHandleBGClass = isDraggingOutputPanel
    ? (theme === 'dark' ? 'bg-blue-600' : 'bg-blue-500')
    : (theme === 'dark' ? 'bg-gray-700' : 'bg-gray-300');

  return (
    <div className={`min-h-screen ${theme === 'dark' ? 'bg-gray-900 text-gray-100' : 'bg-white text-gray-900'} flex flex-col h-screen overflow-hidden relative`}>
      {/* App Header */}
      <AppHeader
        users={users}
        cursors={cursors}
        connected={connected}
        sessionId={sessionId}
        currentUserName={userName}
        theme={theme}
        onShareClick={copyShareLink}
        onThemeToggle={handleThemeToggle}
      />

      {/* Main Content Area */}
      <div className="flex-1 flex overflow-hidden">
        {/* AI Side Panel */}
        <div
          className={`
            ${theme === 'dark'
              ? 'bg-gray-800 border-gray-700'
              : 'bg-gray-100 border-gray-300'}
              border-r flex-shrink-0 overflow-hidden
              ${showAIPanel
              ? 'w-full md:w-80 fixed md:relative inset-0 md:inset-auto z-30 md:z-auto'
              : 'w-12'
            }`}
        >
          {showAIPanel ? (
            <div className="h-full flex flex-col w-full md:w-80">
              <div className={`p-4 border-b ${theme === 'dark' ? 'border-gray-700' : 'border-gray-300'} flex items-center justify-between flex-shrink-0`}>
                <div className="flex items-center gap-2">
                  <Bot className="w-5 h-5 text-blue-500" />
                  <h2 className="font-semibold">AI Assistant</h2>
                </div>
                <button
                  onClick={() => setShowAIPanel(false)}
                  className={`p-1 ${theme === 'dark' ? 'hover:bg-gray-700' : 'hover:bg-gray-200'} rounded transition-colors`}
                >
                  <ChevronLeft className="w-4 h-4" />
                </button>
              </div>
              <div className="flex-1 overflow-y-auto">
                <AIAssistantPanel
                  code={code}
                  language={language}
                  analysis={analysis}
                  isLoading={isAILoading}
                  onAnalyze={analyzeCode}
                  onNaturalToCode={naturalToCode}
                  onAcceptSuggestion={handleAcceptSuggestion}
                  theme={theme}
                />
              </div>
            </div>
          ) : (
            <div className="h-full flex items-center justify-center w-12">
              <button
                onClick={() => setShowAIPanel(true)}
                className={`p-2 ${theme === 'dark' ? 'hover:bg-gray-700' : 'hover:bg-gray-200'} rounded transition-colors`}
                title="Show AI Assistant"
              >
                <ChevronRight className="w-4 h-4" />
              </button>
            </div>
          )}
        </div>

        {/* Editor and Output Container */}
        <div className={`flex-1 flex flex-col min-w-0 overflow-hidden ${showAIPanel ? 'hidden md:flex' : 'flex'}`} ref={mainContainerRef}>
          {/* Code Editor */}
          <div className="flex-1 min-h-[200px] overflow-hidden">
            <CodeEditor
              code={code}
              language={language}
              isRunning={isRunning}
              users={users}
              cursors={cursors}
              currentUserName={userName}
              onLanguageChange={sendLanguageChange}
              onExecute={handleExecuteCode}
              onCodeChange={handleCodeChange}
              onEditorMount={handleEditorDidMount}
              showOutputPanel={showOutputPanel}
              onToggleOutput={() => setShowOutputPanel(!showOutputPanel)}
              theme={theme}
            />
          </div>

          {/* Output Panel */}
          {showOutputPanel && (
            <>
              {/* Resize Handle */}
              <div
                className={`h-1 cursor-ns-resize flex-shrink-0 ${outputHandleHoverClass} ${outputHandleBGClass}`}
                onMouseDown={(e) => {
                  e.preventDefault();
                  setIsDraggingOutputPanel(true);
                  const startY = e.clientY;
                  const startHeight = outputPanelHeight;

                  const handleMouseMove = (e) => {
                    if (mainContainerRef.current) {
                      const containerHeight = mainContainerRef.current.offsetHeight;
                      const deltaY = startY - e.clientY;
                      const newHeight = Math.max(100, Math.min(containerHeight - 250, startHeight + deltaY));
                      setOutputPanelHeight(newHeight);
                    }
                  };

                  const handleMouseUp = () => {
                    document.removeEventListener('mousemove', handleMouseMove);
                    document.removeEventListener('mouseup', handleMouseUp);
                    document.body.style.cursor = '';
                  };

                  document.body.style.cursor = 'ns-resize';
                  document.addEventListener('mousemove', handleMouseMove);
                  document.addEventListener('mouseup', handleMouseUp);
                }}

                onMouseUp={() => setIsDraggingOutputPanel(false)}
              />

              <div
                style={{ height: `${outputPanelHeight}px` }}
                className={`flex-shrink-0 overflow-hidden border-t ${theme === 'dark'
                  ? 'bg-gray-800 border-gray-700'
                  : 'bg-gray-50 border-gray-300'
                  }`}
              >
                <OutputPanel
                  output={output}
                  error={error}
                  isRunning={isRunning}
                  stats={stats}
                  theme={theme}
                />
              </div>
            </>
          )}
        </div>

        {/* Floating AI Button - Mobile only, shown when panel is closed */}
        {!showAIPanel && (
          <button
            onClick={() => setShowAIPanel(true)}
            className={`md:hidden fixed bottom-20 right-4 p-3 rounded-full shadow-lg z-20 
      bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 
      text-white transform transition-all hover:scale-110 active:scale-95`}
            title="Open AI Assistant"
          >
            <Bot className="w-6 h-6" />
          </button>
        )}
      </div>

      {/* Status Bar */}
      <StatusBar
        sessionId={sessionId}
        language={language}
        cursorPosition={cursorPosition}
        isRunning={isRunning}
        theme={theme}
      />
    </div>
  );
}

function AppWithErrorBoundary() {
  return (
    <ErrorBoundary>
      <ToastProvider>
        <App />
      </ToastProvider>
    </ErrorBoundary>
  );
}

export default AppWithErrorBoundary;
