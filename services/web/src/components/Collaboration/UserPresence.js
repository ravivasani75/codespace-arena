import React from 'react';

const UserPresence = ({ users, cursors }) => {
  return (
    <div className="absolute top-2 right-2 bg-gray-900 bg-opacity-90 p-2 rounded-lg max-w-xs">
      <div className="text-xs font-semibold mb-1 text-gray-400">Active Users:</div>
      {users.map((user, index) => {
        const userCursor = Object.values(cursors).find(c => c.user_id === user.id);
        return (
          <div key={user.id} className="flex items-center gap-2 text-xs mb-1">
            <div
              className="w-2 h-2 rounded-full"
              style={{ backgroundColor: user.color }}
            />
            <span>{user.name}</span>
            {userCursor && userCursor.position && (
              <span className="text-gray-500">
                (L{userCursor.position.lineNumber}:C{userCursor.position.column})
              </span>
            )}
          </div>
        );
      })}
    </div>
  );
};

export default UserPresence;