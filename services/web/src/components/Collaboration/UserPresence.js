import { Users } from 'lucide-react';

const UserPresence = ({ users, cursors, currentUserName, theme = 'dark' }) => {
  const isMobile = window.innerWidth < 768;

  // Mobile view - show as dots
  if (isMobile) {
    return (
      <div className="flex items-center gap-1">
        {users.map((user) => {
          const isCurrentUser = user.name === currentUserName;
          const userCursor = Object.values(cursors).find(c => c.user_id === user.id);
          const isIdle = !userCursor || !userCursor.position;

          return (
            <div
              key={user.id}
              className={`w-3 h-3 rounded-full ${isIdle ? 'opacity-50' : ''}`}
              style={{ backgroundColor: user.color }}
              title={`${user.name}${isCurrentUser ? ' (You)' : ''}${isIdle ? ' - Idle' : ''}`}
            />
          );
        })}
      </div>
    );
  }

  // Desktop view
  return (
    <div className={`backdrop-blur-sm p-3 rounded-lg shadow-xl border ${theme === 'dark'
      ? 'bg-gray-800 bg-opacity-95 border-gray-700'
      : 'bg-white bg-opacity-95 border-gray-200'}`}>
      <div className={`text-xs font-medium mb-2 ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>ACTIVE NOW</div>
      <div className="space-y-2">
        {users.map((user, index) => {
          const userCursor = Object.values(cursors).find(c => c.user_id === user.id) ||
            cursors[user.id];
          const isCurrentUser = user.name === currentUserName;
          const isIdle = !userCursor || !userCursor.position;

          return (
            <div key={user.id} className="flex items-center gap-2">
              <div className="relative">
                <div
                  className="w-8 h-8 rounded-full flex items-center justify-center text-xs font-bold text-white shadow-md"
                  style={{ backgroundColor: user.color }}
                >
                  {user.name[0].toUpperCase()}
                </div>
                {!isIdle && (
                  <div className={`absolute -bottom-1 -right-1 w-3 h-3 bg-green-500 rounded-full border-2 ${theme === 'dark' ? 'border-gray-800' : 'border-white'}`}></div>
                )}
              </div>
              <div className="flex-1">
                <div className={`text-sm font-medium ${theme === 'dark' ? 'text-gray-200' : 'text-gray-800'}`}>
                  {user.name}
                  {isCurrentUser && <span className={
                    theme === 'dark' ? 'text-gray-500 ml-1' : 'text-gray-600 ml-1'}>(You)</span>}
                </div>
                {userCursor?.position && !isIdle && (
                  <div className={`text-xs ${theme === 'dark' ? 'text-gray-500' : 'text-gray-600'}`}>
                    L{userCursor.position.lineNumber}:C{userCursor.position.column}
                  </div>
                )}
                {isIdle && (
                  <div className={`text-xs ${theme === 'dark' ? 'text-gray-600' : 'text-gray-500'}`}>idle</div>
                )}
              </div>
            </div>
          );
        })}

        {users.length === 0 && (
          <div className={`text-center p-4 ${theme === 'dark' ? 'text-gray-500' : 'text-gray-600'}`}>
            <Users className="w-8 h-8 mx-auto mb-2 opacity-50" />
            <p className="text-xs">No active users</p>
          </div>
        )}
      </div>
    </div>
  );
};

export default UserPresence;