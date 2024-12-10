import { useState } from 'react';
import { Circle, Share2, Sun, Moon, Menu, X, Users } from 'lucide-react';

const AppHeader = ({
  users,
  cursors,
  connected,
  sessionId,
  currentUserName,
  theme,
  onShareClick,
  onThemeToggle
}) => {
  const [showMobileMenu, setShowMobileMenu] = useState(false);

  return (
    <div className={`${theme === 'dark' ? 'bg-gray-800 border-gray-700' : 'bg-gray-100 border-gray-300'} border-b px-4 py-2 flex-shrink-0 relative z-20`}>
      <div className="flex items-center justify-between">
        {/* Left side - Logo and Desktop Users */}
        <div className="flex items-center gap-4">
          <div className="flex items-center gap-2">
            <div
              className={`w-2 h-2 ${connected ? 'bg-green-500' : 'bg-red-500'} rounded-full ${connected ? 'animate-pulse' : ''}`}
              title={connected ? 'Connected to session' : 'Disconnected'}
            />
            <span className="text-sm font-medium">CodeSpace Arena</span>
          </div>

          {/* Desktop Active Users Pills */}
          <div className="hidden md:flex items-center gap-2">
            {users.map((user) => {
              const userCursor = Object.values(cursors).find(c => c.user_id === user.id);
              const isCurrentUser = user.name === currentUserName;
              const isIdle = !userCursor || !userCursor.position;

              return (
                <div
                  key={user.id}
                  className={`flex items-center gap-1 px-2 py-1 ${theme === 'dark' ? 'bg-gray-700' : 'bg-gray-200'
                    } rounded-full text-xs hover:scale-105`}
                  style={{
                    borderColor: user.color,
                    borderWidth: '2px',
                    borderStyle: 'solid'
                  }}
                  title={`${user.name}${isCurrentUser ? ' (You)' : ''}${isIdle ? ' - Idle' : ''}`}
                >
                  <div
                    className={`w-2 h-2 rounded-full ${isIdle ? 'opacity-50' : ''} transition-opacity`}
                    style={{ backgroundColor: user.color }}
                  />
                  <span className={`${isIdle ? 'opacity-50' : ''} max-w-[100px] truncate`}>
                    {user.name}
                  </span>
                  {isIdle && <span className={`ml-1 ${theme === 'dark' ? 'text-gray-500' : 'text-gray-600'}`}>(idle)</span>}
                </div>
              );
            })}
            {users.length === 0 && (
              <span className={`text-xs ${theme === 'dark' ? 'text-gray-500' : 'text-gray-600'}`}>
                No users connected
              </span>
            )}
          </div>
        </div>

        {/* Right side - Desktop Actions */}
        <div className="hidden md:flex items-center gap-2">
          {/* Theme Toggle */}
          <button
            onClick={onThemeToggle}
            className={`p-2 ${theme === 'dark' ? 'hover:bg-gray-700' : 'hover:bg-gray-200'} rounded focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2 ${theme === 'dark' ? 'focus:ring-offset-gray-800' : 'focus:ring-offset-gray-100'}`}
            title={`Switch to ${theme === 'dark' ? 'light' : 'dark'} theme`}
            aria-label="Toggle theme"
          >
            {theme === 'dark' ? (
              <Sun className="w-4 h-4" />
            ) : (
              <Moon className="w-4 h-4" />
            )}
          </button>

          {/* Share Button */}
          <button
            onClick={onShareClick}
            className={`px-3 py-1 text-sm rounded-md transition-all flex items-center gap-2 
              focus:outline-none focus:ring-2 focus:ring-blue-500 focus:ring-offset-2
              transform hover:scale-105 active:scale-95 ${theme === 'dark'
                ? 'bg-gray-700 hover:bg-gray-600 text-gray-100 focus:ring-offset-gray-800'
                : 'bg-gray-800 hover:bg-gray-900 text-white focus:ring-offset-gray-100'
              }`}
            title="Copy session link to share"
          >
            <Share2 className="w-4 h-4" />
            <span>Share Session</span>
          </button>
        </div>

        {/* Mobile Menu Button */}
        <div className="md:hidden flex items-center gap-2">
          {/* Mobile connection indicator */}
          <div className="flex items-center gap-1">
            <Circle
              className={`w-2 h-2 ${connected ? 'text-green-500' : 'text-red-500'}`}
              fill="currentColor"
            />
            <span className={`text-xs ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
              {users.length} user{users.length !== 1 ? 's' : ''}
            </span>
          </div>

          <button
            onClick={() => setShowMobileMenu(!showMobileMenu)}
            className={`p-2 rounded transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500 ${theme === 'dark' ? 'hover:bg-gray-700' : 'hover:bg-gray-200'}`}
            aria-label="Toggle menu"
          >
            {showMobileMenu ? (
              <X className="w-5 h-5" />
            ) : (
              <Menu className="w-5 h-5" />
            )}
          </button>
        </div>
      </div>

      {/* Mobile Dropdown Menu */}
      {showMobileMenu && (
        <div className={`md:hidden absolute top-full left-0 right-0 mt-px ${theme === 'dark' ? 'bg-gray-800 border-gray-700' : 'bg-gray-100 border-gray-300'
          } border-b shadow-lg z-30`}>
          <div className="p-4 space-y-4">
            {/* Active Users Section */}
            <div>
              <div className="flex items-center gap-2 mb-2">
                <Users className="w-4 h-4 text-gray-400" />
                <span className={`text-sm font-medium ${theme === 'dark' ? 'text-gray-300' : 'text-gray-700'}`}>Active Users</span>
              </div>
              <div className="space-y-2">
                {users.length > 0 ? users.map((user) => {
                  const userCursor = Object.values(cursors).find(c => c.user_id === user.id);
                  const isCurrentUser = user.name === currentUserName;
                  const isIdle = !userCursor || !userCursor.position;

                  return (
                    <div
                      key={user.id}
                      className={`flex items-center gap-2 p-2 rounded ${theme === 'dark' ? 'bg-gray-700' : 'bg-gray-200'}`}
                    >
                      <div
                        className={`w-3 h-3 rounded-full ${isIdle ? 'opacity-50' : ''}`}
                        style={{ backgroundColor: user.color }}
                      />
                      <span className={`text-sm flex-1 ${isIdle ? 'opacity-50' : ''}`}>
                        {user.name}
                        {isCurrentUser && ' (You)'}
                      </span>
                      {isIdle && (
                        <span className={`text-xs ${theme === 'dark' ? 'text-gray-500' : 'text-gray-600'}`}>idle</span>
                      )}
                    </div>
                  );
                }) : (
                  <p className={`text-sm ${theme === 'dark' ? 'text-gray-500' : 'text-gray-600'}`}>No users connected</p>
                )}
              </div>
            </div>

            {/* Actions */}
            <div className="space-y-2">
              <button
                onClick={() => {
                  onShareClick();
                  setShowMobileMenu(false);
                }}
                className={`w-full px-4 py-2 text-sm rounded-md transition-colors flex items-center justify-center gap-2 ${theme === 'dark'
                  ? 'bg-gray-700 hover:bg-gray-600 text-gray-100'
                  : 'bg-gray-800 hover:bg-gray-900 text-white'
                  }`}
              >
                <Share2 className="w-4 h-4" />
                Share Session
              </button>

              <button
                onClick={() => {
                  onThemeToggle();
                  setShowMobileMenu(false);
                }}
                className={`w-full px-4 py-2 text-sm rounded-md transition-colors flex items-center justify-center gap-2 ${theme === 'dark'
                  ? 'bg-gray-700 hover:bg-gray-600'
                  : 'bg-gray-200 hover:bg-gray-300'
                  }`}
              >
                {theme === 'dark' ? (
                  <>
                    <Sun className="w-4 h-4" />
                    Light Theme
                  </>
                ) : (
                  <>
                    <Moon className="w-4 h-4" />
                    Dark Theme
                  </>
                )}
              </button>
            </div>

            {/* Session Info */}
            <div className={`pt-2 border-t ${theme === 'dark' ? 'border-gray-700' : 'border-gray-300'}`}>
              <p className={`text-xs ${theme === 'dark' ? 'text-gray-500' : 'text-gray-600'}`}>
                Session ID: {sessionId?.substring(0, 8)}...
              </p>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};

export default AppHeader;
