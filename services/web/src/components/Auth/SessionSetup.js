import React from 'react';
import { Code2, Loader2 } from 'lucide-react';

const SessionSetup = ({ 
  sessionId, 
  userName, 
  setUserName, 
  isJoining, 
  onStartCollaboration 
}) => {
  return (
    <div className="min-h-screen bg-gray-900 text-gray-100 flex items-center justify-center">
      <div className="bg-gray-800 p-8 rounded-lg shadow-xl max-w-md w-full">
        <h1 className="text-2xl font-bold mb-6 flex items-center gap-2">
          <Code2 className="text-blue-500" />
          CodeSpace Arena
        </h1>
        
        <div className="mb-6">
          <label className="block text-sm font-medium mb-2">Your Name</label>
          <input
            type="text"
            value={userName}
            onChange={(e) => setUserName(e.target.value)}
            className="w-full px-4 py-2 bg-gray-700 rounded-lg focus:outline-none focus:ring-2 focus:ring-blue-500"
            placeholder="Enter your name"
            onKeyPress={(e) => e.key === 'Enter' && onStartCollaboration()}
          />
        </div>

        {sessionId && (
          <div className="mb-4 p-3 bg-gray-700 rounded-lg">
            <p className="text-sm text-gray-300">Joining session:</p>
            <p className="text-xs font-mono">{sessionId}</p>
          </div>
        )}

        <button
          onClick={onStartCollaboration}
          disabled={isJoining}
          className="w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white py-2 rounded-lg flex items-center justify-center gap-2"
        >
          {isJoining ? (
            <>
              <Loader2 className="w-4 h-4 animate-spin" />
              {sessionId ? 'Joining Session...' : 'Creating Session...'}
            </>
          ) : (
            sessionId ? 'Join Session' : 'Start New Session'
          )}
        </button>
      </div>
    </div>
  );
};

export default SessionSetup;