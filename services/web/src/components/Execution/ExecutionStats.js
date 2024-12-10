import { Clock, MemoryStick } from 'lucide-react';

const ExecutionStats = ({ stats, theme = 'dark' }) => {
  return (
    <div className="flex items-center gap-2 sm:gap-4 text-xs">
      {/* Mobile: Compact view */}
      <div className="sm:hidden flex items-center gap-2">
        <span className={theme === 'dark' ? 'text-green-400' : 'text-green-600'}>{stats.executionTime.toFixed(1)}s</span>
        <span className={theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}>•</span>
        <span className={theme === 'dark' ? 'text-purple-400' : 'text-purple-600'}>{stats.memoryUsage.memory_mb}MB</span>
      </div>

      {/* Desktop: Full view */}
      <div className="hidden sm:flex items-center gap-4">
        <div className={`flex items-center gap-1 ${theme === 'dark' ? 'text-green-400' : 'text-green-600'}`}>
          <Clock className="w-3 h-3" />
          <span>{stats.executionTime.toFixed(3)}s</span>
        </div>
        <div className={`flex items-center gap-1 ${theme === 'dark' ? 'text-purple-400' : 'text-purple-600'}`}>
          <MemoryStick className="w-3 h-3" />
          <span>{stats.memoryUsage.memory_mb}MB</span>
        </div>
      </div>
    </div>
  );
};

export default ExecutionStats;
