import React from 'react';
import { Play, Loader2 } from 'lucide-react';
import { LANGUAGES } from '../../config/constants';

const EditorToolbar = ({ language, isRunning, onLanguageChange, onExecute }) => {
  return (
    <div className="flex justify-between items-center mb-4">
      <select
        value={language}
        onChange={(e) => onLanguageChange(e.target.value)}
        className="bg-gray-700 text-white px-4 py-2 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
      >
        {LANGUAGES.map(lang => (
          <option key={lang.value} value={lang.value}>
            {lang.label}
          </option>
        ))}
      </select>
      
      <button
        onClick={onExecute}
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
  );
};

export default EditorToolbar;