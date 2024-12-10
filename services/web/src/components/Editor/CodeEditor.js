import Editor from '@monaco-editor/react';
import { Play, Loader2, Terminal, ChevronUp } from 'lucide-react';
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
      <div className={`${theme === 'dark' ? 'bg-gray-800 border-gray-700' : 'bg-gray-100 border-gray-300'} border-b px-4 py-2 flex items-center justify-between`}>
        <div className="flex items-center gap-3">
          {/* Language Selector */}
          <select
            value={language}
            onChange={(e) => onLanguageChange(e.target.value)}
            className={`px-3 py-1.5 rounded-md text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 cursor-pointer ${theme === 'dark'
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

          {/* Run Button */}
          <button
            onClick={onExecute}
            disabled={isRunning}
            className="bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 disabled:from-gray-600 disabled:to-gray-700 text-white px-4 py-1.5 rounded-md flex items-center gap-2 transition-all text-sm font-medium shadow-sm"
          >
            {isRunning ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                Running...
              </>
            ) : (
              <>
                <Play className="w-4 h-4" />
                Run Code
              </>
            )}
          </button>
        </div>

        {/* Output Toggle */}
        <button
          onClick={onToggleOutput}
          className={`p-1.5 rounded transition-colors flex items-center gap-2 text-sm ${theme === 'dark'
            ? 'hover:bg-gray-700 text-gray-300'
            : 'hover:bg-gray-200 text-gray-700'
            }`}
        >
          {showOutputPanel ? (
            <>
              <ChevronUp className="w-4 h-4" />
              <span>Hide Output</span>
            </>
          ) : (
            <>
              <Terminal className="w-4 h-4" />
              <span>Show Output</span>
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
            fontSize: 14,
            lineHeight: 22,
            padding: { top: 16, bottom: 16 },
            cursorBlinking: 'smooth',
            cursorSmoothCaretAnimation: true,
            smoothScrolling: true,
            minimap: { enabled: true, maxColumn: 80 },
          }}
        />

        {/* Floating User Presence */}
        <div className="absolute top-4 right-4 z-10">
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
