import React, { useState } from 'react';
import Editor from '@monaco-editor/react';
import { Play, Loader2, Code2, Clock, MemoryStick } from 'lucide-react';
import axios from 'axios';

function App() {
  const [code, setCode] = useState(`# Welcome to CodeSpace Arena!
print("Hello, World!")

# Try some computation
for i in range(5):
    print(f"Number {i}: {i ** 2}")`);
  
  const [language, setLanguage] = useState('python');
  const [output, setOutput] = useState('');
  const [error, setError] = useState('');
  const [isRunning, setIsRunning] = useState(false);
  const [stats, setStats] = useState(null);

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

  return (
    <div className="min-h-screen bg-gray-900 text-gray-100 p-4">
      <div className="max-w-7xl mx-auto">
        {/* Header */}
        <div className="mb-6">
          <h1 className="text-3xl font-bold flex items-center gap-2">
            <Code2 className="text-blue-500" />
            CodeSpace Arena
          </h1>
          <p className="text-gray-400 mt-1">Execute code in real-time sandboxed environments</p>
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
          {/* Code Editor Panel */}
          <div className="bg-gray-800 rounded-lg p-4">
            <div className="flex justify-between items-center mb-4">
              <select
                value={language}
                onChange={(e) => setLanguage(e.target.value)}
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
            
            <div className="h-96 border border-gray-700 rounded-lg overflow-hidden">
              <Editor
                height="100%"
                language={language}
                value={code}
                onChange={setCode}
                theme="vs-dark"
                options={{
                  minimap: { enabled: false },
                  fontSize: 14,
                  padding: { top: 10 }
                }}
              />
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

        {/* Feature Preview */}
        <div className="mt-8 bg-gray-800 rounded-lg p-6">
          <h3 className="text-xl font-semibold mb-4">Coming Soon</h3>
          <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
            <div className="bg-gray-700 p-4 rounded-lg">
              <h4 className="font-semibold text-blue-400 mb-2">🤝 Real-time Collaboration</h4>
              <p className="text-gray-400">Code together with live cursors and instant sync</p>
            </div>
            <div className="bg-gray-700 p-4 rounded-lg">
              <h4 className="font-semibold text-green-400 mb-2">🤖 AI Analysis</h4>
              <p className="text-gray-400">Get performance tips and optimization suggestions</p>
            </div>
            <div className="bg-gray-700 p-4 rounded-lg">
              <h4 className="font-semibold text-purple-400 mb-2">📊 Performance Profiling</h4>
              <p className="text-gray-400">Visualize execution bottlenecks and memory usage</p>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

export default App;
