import { Loader2, Terminal, CheckCircle, XCircle } from 'lucide-react';
import ExecutionStats from './ExecutionStats';

const OutputPanel = ({ output, error, isRunning, stats, theme = 'dark' }) => {
  return (
    <div className="h-full flex flex-col">
      {/* Output Header */}
      <div className={`px-2 sm:px-4 py-2 border-b flex items-center justify-between ${theme === 'dark'
        ? 'bg-gray-800 border-gray-700'
        : 'bg-white border-gray-300'
        }`}>
        <div className="flex items-center gap-2">
          <Terminal className={`w-4 h-4 ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`} />
          <span className={`text-sm font-medium ${theme === 'dark' ? 'text-gray-200' : 'text-gray-800'}`}>Output</span>
          {isRunning && (
            <div className="flex items-center gap-1 text-xs text-blue-500">
              <Loader2 className="w-3 h-3 animate-spin" />
              <span className="hidden sm:inline">Executing...</span>
            </div>
          )}
        </div>

        {stats && <ExecutionStats stats={stats} theme={theme} />}
      </div>

      {/* Output Content */}
      <div className={`flex-1 p-2 sm:p-4 overflow-auto font-mono text-xs sm:text-sm ${theme === 'dark' ? 'bg-gray-900' : 'bg-gray-50'
        }`}>
        {output && (
          <div className="flex items-start gap-2">
            <CheckCircle className={`w-4 h-4 mt-0.5 flex-shrink-0 ${theme === 'dark' ? 'text-green-500' : 'text-green-600'}`} />
            <pre className={`whitespace-pre-wrap break-words ${theme === 'dark' ? 'text-gray-200' : 'text-gray-800'}`}>{output}</pre>
          </div>
        )}

        {error && (
          <div className="flex items-start gap-2">
            <XCircle className={`w-4 h-4 mt-0.5 flex-shrink-0 ${theme === 'dark' ? 'text-red-500' : 'text-red-600'}`} />
            <pre className={`whitespace-pre-wrap break-words ${theme === 'dark' ? 'text-red-400' : 'text-red-700'}`}>{error}</pre>
          </div>
        )}

        {!isRunning && !output && !error && (
          <div className={`flex items-center justify-center h-full ${theme === 'dark' ? 'text-gray-600' : 'text-gray-500'}`}>
            <div className="text-center">
              <Terminal className="w-6 sm:w-8 h-6 sm:h-8 mx-auto mb-2 opacity-50" />
              <p className="text-xs sm:text-base">Ready to run your code</p>
            </div>
          </div>
        )}
      </div>
    </div>
  );
};

export default OutputPanel;
