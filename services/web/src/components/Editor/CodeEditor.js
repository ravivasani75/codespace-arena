import Editor from '@monaco-editor/react';
import { Play, Loader2, Terminal, ChevronDown } from 'lucide-react';
import UserPresence from '../Collaboration/UserPresence';
import { EDITOR_OPTIONS, LANGUAGES } from '../../config/constants';

const CodeEditor = ({
  code,
  language,
  isRunning,
  users,
  cursors,
  currentUserName,
  onLanguageChange,
  onExecute,
  onCodeChange,
  onEditorMount,
  showOutputPanel,
  onToggleOutput,
  theme = 'dark'
}) => {
  return (
    <div className={`h-full flex flex-col ${theme === 'dark' ? 'bg-gray-900' : 'bg-white'}`}>
      {/* Editor Header */}
      <div className={`${theme === 'dark' ? 'bg-gray-800 border-gray-700' : 'bg-gray-100 border-gray-300'} border-b px-2 sm:px-4 py-2 flex items-center justify-between gap-2`}>
        {/* Left side - Language selector and Run button */}
        <div className="flex items-center gap-2 flex-1">
          {/* Language Selector - Compact on mobile */}
          <select
            value={language}
            onChange={(e) => onLanguageChange(e.target.value)}
            className={`px-2 sm:px-3 py-1.5 rounded-md text-xs sm:text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 cursor-pointer ${theme === 'dark'
              ? 'bg-gray-700 text-white border border-gray-600'
              : 'bg-white text-gray-900 border border-gray-300'
              }`}
          >
            {LANGUAGES.map(lang => (
              <option key={lang.value} value={lang.value}>
                {lang.label}
              </option>
            ))}
          </select>

          {/* Run Button - Icon only on mobile */}
          <button
            onClick={onExecute}
            disabled={isRunning}
            className="bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 disabled:from-gray-600 disabled:to-gray-700 text-white px-3 sm:px-4 py-1.5 rounded-md flex items-center gap-2 text-xs sm:text-sm font-medium shadow-sm"
          >
            {isRunning ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                <span className="hidden sm:inline">Running...</span>
              </>
            ) : (
              <>
                <Play className="w-4 h-4" />
                <span className="hidden sm:inline">Run Code</span>
                <span className="sm:hidden">Run</span>
              </>
            )}
          </button>
        </div>

        {/* Right side - Output Toggle */}
        <button
          onClick={onToggleOutput}
          className={`p-1.5 rounded transition-colors flex items-center gap-1 text-xs sm:text-sm whitespace-nowrap ${theme === 'dark'
            ? 'hover:bg-gray-700 text-gray-300'
            : 'hover:bg-gray-200 text-gray-700'
            }`}
          title={showOutputPanel ? 'Hide output panel' : 'Show output panel'}
        >
          {showOutputPanel ? (
            <>
              <ChevronDown className="w-4 h-4" />
              <span className="hidden sm:inline">Hide Output</span>
            </>
          ) : (
            <>
              <Terminal className="w-4 h-4" />
              <span className="hidden sm:inline">Show Output</span>
            </>
          )}
        </button>
      </div>

      {/* Editor Container */}
      <div className="flex-1 relative">
        <Editor
          height="100%"
          language={language}
          defaultValue={code}
          onChange={(value, event) => onCodeChange(value, event)}
          onMount={onEditorMount}
          theme={theme === 'dark' ? 'vs-dark' : 'vs'}
          options={{
            ...EDITOR_OPTIONS,
            fontSize: window.innerWidth < 640 ? 12 : 14, // Smaller font on mobile
            lineHeight: window.innerWidth < 640 ? 20 : 22,
            padding: { top: 16, bottom: 16 },
            cursorBlinking: 'smooth',
            cursorSmoothCaretAnimation: true,
            smoothScrolling: true,
            minimap: { enabled: window.innerWidth >= 768 }, // Hide minimap on mobile
          }}
        />

        {/* Floating User Presence - Hide on very small screens */}
        <div className="absolute top-4 right-4 z-10 hidden sm:block">
          <UserPresence
            users={users}
            cursors={cursors}
            currentUserName={currentUserName}
            theme={theme}
          />
        </div>
      </div>
    </div>
  );
};

export default CodeEditor;
