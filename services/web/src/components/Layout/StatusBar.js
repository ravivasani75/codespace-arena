import { Circle } from 'lucide-react';

const StatusBar = ({
    sessionId,
    language,
    cursorPosition,
    isRunning,
    theme,
}) => {
    return (
        <div className={`${theme === 'dark' ? 'bg-gray-800 border-gray-700' : 'bg-gray-100 border-gray-300'} border-t px-2 sm:px-4 py-1 flex items-center justify-between text-xs flex-shrink-0`}>
            <div className="flex items-center gap-2 sm:gap-4">
                <span className={`hidden sm:inline ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
                    Session: {sessionId?.substring(0, 8)}...
                </span>
                <span className={`${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
                    {language.toUpperCase()}
                </span>
                <span className={`${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
                    Ln {cursorPosition.lineNumber}, Col {cursorPosition.column}
                </span>
            </div>
            <div className="flex items-center gap-1">
                <Circle className={`w-2 h-2 ${isRunning ? 'text-orange-500' : 'text-green-500'}`} fill="currentColor" />
                <span className={`${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
                    {isRunning ? 'Running' : 'Ready'}
                </span>
            </div>
        </div>
    );
};

export default StatusBar;
