import { Clock, MemoryStick } from 'lucide-react';

const ExecutionStats = ({ stats, theme = 'dark' }) => {
  return (
    <div className={`rounded-lg p-1 grid grid-cols-2 gap-4 ${theme === 'dark' ? 'bg-gray-700' : 'bg-gray-200'
      }`}>
      <div className="flex items-center gap-2">
        <Clock className={`w-4 h-4 ${theme === 'dark' ? 'text-green-500' : 'text-green-600'}`} />
        <span className={`text-sm ${theme === 'dark' ? 'text-gray-200' : 'text-gray-800'}`}>
          Execution: {stats.executionTime.toFixed(3)}s
        </span>
      </div>
      <div className="flex items-center gap-2">
        <MemoryStick className={`w-4 h-4 ${theme === 'dark' ? 'text-purple-500' : 'text-purple-600'}`} />
        <span className={`text-sm ${theme === 'dark' ? 'text-gray-200' : 'text-gray-800'}`}>
          Memory: {stats.memoryUsage.memory_mb}MB
        </span>
      </div>
    </div>
  );
};

export default ExecutionStats;
