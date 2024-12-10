import { useState } from 'react';
import { Code2, Loader2, Sun, Moon, Users } from 'lucide-react';

const SessionSetup = ({
  sessionId,
  userName,
  setUserName,
  isJoining,
  onStartCollaboration,
  theme = 'dark',
  onThemeToggle
}) => {
  const [error, setError] = useState('');

  const handleSubmit = (e) => {
    e.preventDefault();
    setError('');

    if (!userName.trim()) {
      setError('Please enter your name');
      return;
    }

    if (userName.trim().length < 2) {
      setError('Name must be at least 2 characters');
      return;
    }

    if (userName.trim().length > 20) {
      setError('Name must be less than 20 characters');
      return;
    }

    onStartCollaboration();
  };

  return (
    <div className={`min-h-screen ${theme === 'dark' ? 'bg-gray-900 text-gray-100' : 'bg-gray-50 text-gray-900'} flex items-center justify-center p-4`}>
      {/* Theme Toggle - Floating */}
      <button
        onClick={onThemeToggle}
        className={`absolute top-4 right-4 p-2 rounded-lg transition-colors ${theme === 'dark' ? 'hover:bg-gray-800' : 'hover:bg-gray-200'
          }`}
        title="Toggle theme"
      >
        {theme === 'dark' ? <Sun className="w-5 h-5" /> : <Moon className="w-5 h-5" />}
      </button>

      <div className={`${theme === 'dark' ? 'bg-gray-800 border-gray-700' : 'bg-white border-gray-200'} border p-8 rounded-lg shadow-xl max-w-md w-full`}>
        <h1 className="text-3xl font-bold mb-2 flex items-center gap-3">
          <Code2 className="text-blue-500" />
          CodeSpace Arena
        </h1>
        <p className={`mb-6 ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
          Real-time collaborative code execution
        </p>

        <form onSubmit={handleSubmit}>
          <div className="mb-6">
            <label className={`block text-sm font-medium mb-2 ${theme === 'dark' ? 'text-gray-300' : 'text-gray-700'}`}>
              Your Name
            </label>
            <input
              type="text"
              value={userName}
              onChange={(e) => {
                setUserName(e.target.value);
                setError('');
              }}
              className={`w-full px-4 py-3 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500 ${theme === 'dark'
                ? 'bg-gray-700 text-white border border-gray-600 focus:border-blue-500'
                : 'bg-gray-50 text-gray-900 border border-gray-300 focus:border-blue-500'
                } ${error ? 'border-red-500' : ''}`}
              placeholder="Enter your name"
              autoFocus
              maxLength={20}
            />
            {error && (
              <p className="mt-1 text-sm text-red-500">{error}</p>
            )}
          </div>

          {sessionId && (
            <div className={`mb-6 p-4 rounded-lg ${theme === 'dark' ? 'bg-gray-700' : 'bg-gray-100'}`}>
              <div className="flex items-center gap-2 mb-1">
                <Users className="w-4 h-4 text-blue-500" />
                <p className={`text-sm font-medium ${theme === 'dark' ? 'text-gray-300' : 'text-gray-700'}`}>
                  Joining existing session
                </p>
              </div>
              <p className="text-xs font-mono opacity-75">{sessionId}</p>
            </div>
          )}

          <button
            type="submit"
            disabled={isJoining}
            className="w-full bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 disabled:from-gray-600 disabled:to-gray-700 text-white py-3 rounded-lg flex items-center justify-center gap-2 font-medium transition-all transform hover:scale-[1.02] active:scale-[0.98]"
          >
            {isJoining ? (
              <>
                <Loader2 className="w-4 h-4 animate-spin" />
                {sessionId ? 'Joining Session...' : 'Creating Session...'}
              </>
            ) : (
              <>
                {sessionId ? 'Join Session' : 'Start New Session'}
              </>
            )}
          </button>
        </form>
      </div>
    </div>
  );
};

export default SessionSetup;
