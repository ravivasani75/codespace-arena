import React from 'react';

const UserPresence = ({ users, cursors, currentUserName }) => {
  return (
    <div className="absolute top-2 right-2 bg-gray-900 bg-opacity-90 p-2 rounded-lg max-w-xs z-50">
      <div className="text-xs font-semibold mb-1 text-gray-400">Active Users:</div>
      {users.map((user, index) => {
        // Find cursor data for this user
        const userCursor = Object.values(cursors).find(c => c.user_id === user.id) || 
                          cursors[user.id]; // Support both formats

        const isCurrentUser = user.name === currentUserName;

        return (
          <div key={user.id} className="flex items-center gap-2 text-xs mb-1">
            <div
              className="w-2 h-2 rounded-full flex-shrink-0"
              style={{ backgroundColor: user.color }}
            />
            <span className={isCurrentUser ? "font-semibold" : ""}>
              {user.name}
              {isCurrentUser && " (You)"} 
            </span>
            {userCursor && userCursor.position && (
              <span className="text-gray-500 flex-shrink-0">
                (L{userCursor.position.lineNumber}:C{userCursor.position.column})
              </span>
            )}
            {/* Show status if no cursor data */}
            {!userCursor && (
              <span className="text-gray-600 flex-shrink-0">
                (idle)
              </span>
            )}
          </div>
        );
      })}
      {users.length === 0 && (
        <div className="text-xs text-gray-500">No active users</div>
      )}
    </div>
  );
};

export default UserPresence;
