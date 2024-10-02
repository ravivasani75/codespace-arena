import React from 'react';
import { Clock, MemoryStick } from 'lucide-react';

const ExecutionStats = ({ stats }) => {
  return (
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
  );
};

export default ExecutionStats;