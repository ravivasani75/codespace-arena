import React from 'react';
import { Loader2 } from 'lucide-react';
import ExecutionStats from './ExecutionStats';

const OutputPanel = ({ output, error, isRunning, stats }) => {
  return (
    <div className="bg-gray-800 rounded-lg p-4">
      <h2 className="text-lg font-semibold mb-4">Output</h2>
      
      {stats && <ExecutionStats stats={stats} />}
      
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
  );
};

export default OutputPanel;