import React, { useState, useEffect, useRef } from 'react';
import Editor from '@monaco-editor/react';
import { Play, Loader2, Code2, Clock, MemoryStick, Users, Circle, Share2, Copy } from 'lucide-react';
import axios from 'axios';
import { useCollaboration } from './hooks/useCollaboration';

function App() {
  const [sessionId, setSessionId] = useState(null);
  const [userName, setUserName] = useState('');
  const [isJoining, setIsJoining] = useState(false);
  const editorRef = useRef(null);
  
  // Extract session ID from URL if present
  useEffect(() => {
    const urlParams = new URLSearchParams(window.location.search);
    const urlSessionId = urlParams.get('session');
    if (urlSessionId) {
      setSessionId(urlSessionId);
    }
  }, []);

  // Only connect to collaboration after user enters name and clicks join
  const {
    connected,
    users,
    cursors,
    code,
    language,
    sendCodeChange,
    sendCursorUpdate,
    sendLanguageChange
  } = useCollaboration(sessionId && userName ? sessionId : null, userName);

  const [output, setOutput] = useState('');
  const [error, setError] = useState('');
  const [isRunning, setIsRunning] = useState(false);
  const [stats, setStats] = useState(null);

  // Create or join session
  const handleStartCollaboration = async () => {
    if (!userName.trim()) {
      alert('Please enter your name');
      return;
    }

    setIsJoining(true);
    
    try {
      if (!sessionId) {
        // Create new session
        const response = await axios.post('http://localhost:8001/sessions');
        const newSessionId = response.data.session_id;
        setSessionId(newSessionId);
        
        // Update URL
        window.history.pushState({}, '', `?session=${newSessionId}`);
      }
    } catch (err) {
      alert('Failed to create session');
      console.error(err);
    } finally {
      setIsJoining(false);
    }
  };

  const executeCode = async () => {
    setIsRunning(true);
    setOutput('');
    setError('');
    setStats(null);

    try {
      const response = await axios.post('http://127.0.0.1:8000/execute', {
        code,
        language,
        timeout: 5
      });

      const result = response.data;
      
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
      setError(`Failed to execute: ${err.message}`);
    } finally {
      setIsRunning(false);
    }
  };

  const copyShareLink = () => {
    const link = `${window.location.origin}?session=${sessionId}`;
    navigator.clipboard.writeText(link);
    alert('Share link copied to clipboard!');
  };

  const handleEditorDidMount = (editor, monaco) => {
    editorRef.current = editor;
    
    // Track cursor position
    editor.onDidChangeCursorPosition((e) => {
      sendCursorUpdate({
        lineNumber: e.position.lineNumber,
        column: e.position.column
      });
    });

    // Update cursor decorations whenever cursors change
    const updateCursorDecorations = () => {
      const decorations = [];
      
      Object.entries(cursors).forEach(([userId, cursor]) => {
        if (cursor.position && cursor.user_id !== getUserId()) {
          const user = users.find(u => u.id === cursor.user_id);
          if (user) {
            decorations.push({
              range: new monaco.Range(
                cursor.position.lineNumber,
                cursor.position.column,
                cursor.position.lineNumber,
                cursor.position.column + 1
              ),
              options: {
                className: `user-cursor user-cursor-${users.indexOf(user) % 4}`,
                hoverMessage: { value: user.name },
                beforeContentClassName: 'cursor-label',
                beforeContent: user.name
              }
            });
          }
        }
      });
      
      // Apply all decorations at once
      editor.deltaDecorations([], decorations);
    };

    // Watch for cursor updates
    setInterval(updateCursorDecorations, 100);
  };

  // Helper to get current user ID from the hook
  const getUserId = () => {
    // This should match the ID generation in useCollaboration hook
    return users.find(u => u.name === userName)?.id;
  };

  // Session setup screen
  if (!sessionId || !userName) {
    return (
      <div className="min-h-screen bg-gray-900 text-gray-100 flex items-center justify-center">
        <div className="bg-gray-800 p-8 rounded-lg shadow-xl max-w-md w-full">
          <h1 className="text-2xl font-bold mb-6 flex items-center gap-2">
            <Code2 className="text-blue-500" />
            CodeSpace Arena
          </h1>
          
          <div className="mb-6">
            <label className="block text-sm font-medium mb-2">Your Name</label>
            <input
              type="text"
              value={userName}
              onChange={(e) => setUserName(e.target.value)}
              className="w-full px-4 py-2 bg-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              placeholder="Enter your name"
              onKeyPress={(e) => e.key === 'Enter' && handleStartCollaboration()}
            />
          </div>

          {sessionId && (
            <div className="mb-4 p-3 bg-gray-700 rounded-lg">
              <p className="text-sm text-gray-300">Joining session:</p>
              <p className="text-xs font-mono">{sessionId}</p>
            </div>
          )}

          <button
            onClick={handleStartCollaboration}
            disabled={isJoining}
            className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white py-2 rounded-lg flex items-center justify-center gap-2"
          >
            {isJoining ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                {sessionId ? 'Joining Session...' : 'Creating Session...'}
              </>
            ) : (
              sessionId ? 'Join Session' : 'Start New Session'
            )}
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-gray-900 text-gray-100 p-4">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-6 flex justify-between items-center">
          <div>
            <h1 className="text-3xl font-bold flex items-center gap-2">
              <Code2 className="text-blue-500" />
              CodeSpace Arena
            </h1>
            <p className="text-gray-400 mt-1">Real-time collaborative code execution</p>
          </div>
          
          {/* Collaboration Info */}
          <div className="flex items-center gap-4">
            <div className="flex items-center gap-2">
              <Users className="w-5 h-5 text-gray-400" />
              <span className="text-sm">{users.length} users</span>
              <div className="flex -space-x-2">
                {users.slice(0, 3).map((user, i) => (
                  <div
                    key={user.id}
                    className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold"
                    style={{ backgroundColor: user.color }}
                    title={user.name}
                  >
                    {(user.name || 'U')[0].toUpperCase()}
                  </div>
                ))}
                {users.length > 3 && (
                  <div className="w-8 h-8 rounded-full bg-gray-600 flex items-center justify-center text-xs">
                    +{users.length - 3}
                  </div>
                )}
              </div>
            </div>
            
            <button
              onClick={copyShareLink}
              className="flex items-center gap-2 px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded-lg text-sm"
            >
              <Share2 className="w-4 h-4" />
              Share
            </button>
            
            <div className="flex items-center gap-2">
              <Circle className={`w-3 h-3 ${connected ? 'text-green-500' : 'text-red-500'}`} fill="currentColor" />
              <span className="text-sm">{connected ? 'Connected' : 'Disconnected'}</span>
            </div>
          </div>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* Code Editor Panel */}
          <div className="bg-gray-800 rounded-lg p-4">
            <div className="flex justify-between items-center mb-4">
              <select
                value={language}
                onChange={(e) => sendLanguageChange(e.target.value)}
                className="bg-gray-700 text-white px-4 py-2 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <option value="python">Python</option>
                <option value="javascript">JavaScript</option>
                <option value="go">Go</option>
              </select>
              
              <button
                onClick={executeCode}
                disabled={isRunning}
                className="bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white px-4 py-2 rounded-lg flex items-center gap-2 transition-colors"
              >
                {isRunning ? (
                  <>
                    <Loader2 className="w-4 h-4 animate-spin" />
                    Running...
                  </>
                ) : (
                  <>
                    <Play className="w-4 h-4" />
                    Execute
                  </>
                )}
              </button>
            </div>
            
            <div className="h-96 border border-gray-700 rounded-lg overflow-hidden relative">
              <Editor
                height="100%"
                language={language}
                value={code}
                onChange={(value) => sendCodeChange(value || '')}
                onMount={handleEditorDidMount}
                theme="vs-dark"
                options={{
                  minimap: { enabled: false },
                  fontSize: 14,
                  padding: { top: 10 }
                }}
              />
              
              {/* User list on the side */}
              <div className="absolute top-2 right-2 bg-gray-900 bg-opacity-90 p-2 rounded-lg">
                {users.map(user => (
                  <div key={user.id} className="flex items-center gap-2 text-xs mb-1">
                    <div
                      className="w-2 h-2 rounded-full"
                      style={{ backgroundColor: user.color }}
                    />
                    <span>{user.name}</span>
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Output Panel */}
          <div className="bg-gray-800 rounded-lg p-4">
            <h2 className="text-lg font-semibold mb-4">Output</h2>
            
            {/* Stats */}
            {stats && (
              <div className="bg-gray-700 rounded-lg p-3 mb-4 grid grid-cols-2 gap-4">
                <div className="flex items-center gap-2">
                  <Clock className="w-4 h-4 text-green-500" />
                  <span className="text-sm">
                    Execution: {stats.executionTime.toFixed(3)}s
                  </span>
                </div>
                <div className="flex items-center gap-2">
                  <MemoryStick className="w-4 h-4 text-purple-500" />
                  <span className="text-sm">
                    Memory: {stats.memoryUsage.memory_mb}MB
                  </span>
                </div>
              </div>
            )}
            
            {/* Output/Error Display */}
            <div className="bg-gray-900 rounded-lg p-4 h-80 overflow-auto font-mono text-sm">
              {isRunning && (
                <div className="flex items-center gap-2 text-gray-400">
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Executing code...
                </div>
              )}
              
              {output && (
                <pre className="text-green-400 whitespace-pre-wrap">{output}</pre>
              )}
              
              {error && (
                <pre className="text-red-400 whitespace-pre-wrap">{error}</pre>
              )}
              
              {!isRunning && !output && !error && (
                <div className="text-gray-500">
                  Click "Execute" to run your code
                </div>
              )}
            </div>
          </div>
        </div>

        {/* Feature Preview - Updated */}
        <div className="mt-8 bg-gray-800 rounded-lg p-6">
          <h3 className="text-xl font-semibold mb-4">Coming Soon</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
            <div className="bg-gray-700 p-4 rounded-lg">
              <h4 className="font-semibold text-green-400 mb-2">🤖 AI Code Analysis</h4>
              <p className="text-gray-400">Get intelligent suggestions and optimization tips powered by AI</p>
            </div>
            <div className="bg-gray-700 p-4 rounded-lg">
              <h4 className="font-semibold text-purple-400 mb-2">📊 Performance Profiling</h4>
              <p className="text-gray-400">Visualize execution bottlenecks and memory usage patterns</p>
            </div>
            <div className="bg-gray-700 p-4 rounded-lg">
              <h4 className="font-semibold text-orange-400 mb-2">🎯 Code Challenges</h4>
              <p className="text-gray-400">Compete in real-time coding challenges with leaderboards</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;