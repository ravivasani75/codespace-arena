import React from 'react';
import { Code2, Users, Circle, Share2 } from 'lucide-react';

const AppHeader = ({ users, connected, onShareClick }) => {
  return (
    <div className="mb-6 flex justify-between items-center">
      <div>
        <h1 className="text-3xl font-bold flex items-center gap-2">
          <Code2 className="text-blue-500" />
          CodeSpace Arena
        </h1>
        <p className="text-gray-400 mt-1">Real-time collaborative code execution</p>
      </div>
      
      {/* Collaboration Info */}
      <div className="flex items-center gap-4">
        <div className="flex items-center gap-2">
          <Users className="w-5 h-5 text-gray-400" />
          <span className="text-sm">{users.length} users</span>
          <div className="flex -space-x-2">
            {users.slice(0, 3).map((user, i) => (
              <div
                key={user.id}
                className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold"
                style={{ backgroundColor: user.color }}
                title={user.name}
              >
                {(user.name || 'U')[0].toUpperCase()}
              </div>
            ))}
            {users.length > 3 && (
              <div className="w-8 h-8 rounded-full bg-gray-600 flex items-center justify-center text-xs">
                +{users.length - 3}
              </div>
            )}
          </div>
        </div>
        
        <button
          onClick={onShareClick}
          className="flex items-center gap-2 px-4 py-2 bg-gray-700 hover:bg-gray-600 rounded-lg text-sm"
        >
          <Share2 className="w-4 h-4" />
          Share
        </button>
        
        <div className="flex items-center gap-2">
          <Circle className={`w-3 h-3 ${connected ? 'text-green-500' : 'text-red-500'}`} fill="currentColor" />
          <span className="text-sm">{connected ? 'Connected' : 'Disconnected'}</span>
        </div>
      </div>
    </div>
  );
};

export default AppHeader;