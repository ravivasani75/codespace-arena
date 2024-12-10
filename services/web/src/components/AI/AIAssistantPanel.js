import { useState } from 'react';
import { Bot, Bug, Zap, Shield, HelpCircle, Loader2 } from 'lucide-react';

const AIAssistantPanel = ({
  code,
  language,
  analysis,
  isLoading,
  onAnalyze,
  onNaturalToCode,
  onAcceptSuggestion,
  theme = 'dark'
}) => {
  const [activeTab, setActiveTab] = useState('analysis');
  const [nlInput, setNlInput] = useState('');

  const tabs = [
    { id: 'analysis', label: 'Analysis', icon: Bug },
    { id: 'natural', label: 'Natural → Code', icon: Bot }
  ];

  const analysisTypes = [
    { type: 'bugs', label: 'Find Bugs', icon: Bug, color: theme === 'dark' ? 'text-red-400' : 'text-red-600' },
    { type: 'performance', label: 'Performance', icon: Zap, color: theme === 'dark' ? 'text-yellow-400' : 'text-yellow-600' },
    { type: 'security', label: 'Security', icon: Shield, color: theme === 'dark' ? 'text-purple-400' : 'text-purple-600' },
    { type: 'explanation', label: 'Explain', icon: HelpCircle, color: theme === 'dark' ? 'text-blue-400' : 'text-blue-600' }
  ];

  const handleNaturalToCode = async () => {
    if (!nlInput.trim()) return;
    const result = await onNaturalToCode(nlInput, language, code);
    if (result && result.code) {
      onAcceptSuggestion(result.code);
      setNlInput('');
    }
  };

  return (
    <div className="flex flex-col h-full">
      {/* Tabs */}
      <div className="px-4 pt-2 pb-4">
        <div className={`inline-flex p-1 gap-1 w-full ${theme === 'dark' ? 'bg-gray-700/50' : 'bg-gray-200'
          } rounded-lg`}>
          {tabs.map(tab => (
            <button
              key={tab.id}
              onClick={() => setActiveTab(tab.id)}
              className={`flex-1 flex items-center justify-center gap-2 px-3 py-2 rounded-md text-sm font-medium ${activeTab === tab.id
                ? theme === 'dark'
                  ? 'bg-gray-800 text-white shadow-sm'
                  : 'bg-white text-gray-900 shadow-sm'
                : theme === 'dark'
                  ? 'text-gray-400 hover:text-gray-200'
                  : 'text-gray-600 hover:text-gray-900'
                }`}
            >
              <tab.icon className="w-4 h-4" />
              <span>{tab.label}</span>
            </button>
          ))}
        </div>
      </div>

      <div className="flex-1 overflow-y-auto px-4 pb-4">
        {activeTab === 'analysis' && (
          <div>
            <div className="grid grid-cols-2 gap-3">
              {analysisTypes.map(({ type, label, icon: Icon, color }) => (
                <button
                  key={type}
                  onClick={() => onAnalyze(code, language, type)}
                  disabled={isLoading}
                  className={`group relative flex flex-col items-center gap-2 p-3 md:p-4 rounded-lg disabled:opacity-50 ${theme === 'dark'
                    ? 'bg-gray-700/50 hover:bg-gray-700 border border-gray-600 hover:border-gray-500'
                    : 'bg-gray-100 hover:bg-gray-200 border border-gray-300 hover:border-gray-400'
                    }`}
                >
                  <Icon className={`w-5 h-5 ${color} group-hover:scale-110 transition-transform`} />
                  <span className={`text-xs font-medium ${theme === 'dark' ? 'text-gray-300' : 'text-gray-700'
                    }`}>{label}</span>
                </button>
              ))}
            </div>

            {/* Analysis results */}
            <div className="mt-4">
              {isLoading ? (
                <div className="flex flex-col items-center justify-center p-8 gap-3">
                  <Loader2 className="w-8 h-8 animate-spin text-blue-500" />
                  <p className={`text-sm ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}`}>
                    Analyzing your code...
                  </p>
                </div>
              ) : analysis ? (
                <div className="space-y-3">
                  <div className={`p-3 rounded-lg ${theme === 'dark' ? 'bg-gray-700' : 'bg-gray-100'
                    }`}>
                    <p className={`text-sm whitespace-pre-wrap ${theme === 'dark' ? 'text-gray-300' : 'text-gray-700'
                      }`}>
                      {analysis.analysis}
                    </p>
                  </div>
                  {analysis.issues && analysis.issues.length > 0 && (
                    <div>
                      <p className={`text-sm font-semibold mb-2 ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'
                        }`}>
                        Issues found:
                      </p>
                      {analysis.issues.map((issue, index) => (
                        <div key={index} className={`p-2 rounded text-sm mb-2 ${theme === 'dark'
                          ? 'bg-red-900/20 border border-red-800 text-red-400'
                          : 'bg-red-100 border border-red-300 text-red-700'
                          }`}>
                          {issue}
                        </div>
                      ))}
                    </div>
                  )}
                </div>
              ) : (
                <p className={`text-sm text-center mt-8 ${theme === 'dark' ? 'text-gray-500' : 'text-gray-600'
                  }`}>
                  Select an analysis type to scan your code
                </p>
              )}
            </div>
          </div>
        )}

        {activeTab === 'natural' && (
          <div>
            <p className={`text-sm mb-3 ${theme === 'dark' ? 'text-gray-400' : 'text-gray-600'
              }`}>
              Describe what you want in plain English:
            </p>
            <textarea
              value={nlInput}
              onChange={(e) => setNlInput(e.target.value)}
              placeholder="E.g., 'Create a function that reverses a string' or 'Add error handling to this function'"
              className={`w-full p-3 rounded-lg resize-none h-24 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500 ${theme === 'dark'
                ? 'bg-gray-700 text-gray-300 placeholder-gray-500 border border-gray-600'
                : 'bg-white text-gray-900 placeholder-gray-500 border border-gray-300'
                }`}
            />
            <button
              onClick={handleNaturalToCode}
              disabled={!nlInput.trim() || isLoading}
              className="mt-3 w-full bg-gradient-to-r from-blue-600 to-blue-700 hover:from-blue-700 hover:to-blue-800 disabled:from-gray-600 disabled:to-gray-700 text-white py-2 rounded-lg flex items-center justify-center gap-2 font-medium shadow-sm"
            >
              {isLoading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Generating...
                </>
              ) : (
                <>
                  <Bot className="w-4 h-4" />
                  Generate Code
                </>
              )}
            </button>
          </div>
        )}
      </div>
    </div>
  );
};

export default AIAssistantPanel;
