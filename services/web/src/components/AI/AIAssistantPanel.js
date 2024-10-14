import React, { useState } from 'react';
import { Bot, Sparkles, Bug, Zap, Shield, HelpCircle, Loader2, ChevronRight } from 'lucide-react';

const AIAssistantPanel = ({ 
  code, 
  language, 
  analysis, 
  suggestions,
  isLoading,
  onAnalyze,
  onNaturalToCode,
  onAcceptSuggestion
}) => {
  const [activeTab, setActiveTab] = useState('suggestions');
  const [nlInput, setNlInput] = useState('');

  const tabs = [
    { id: 'suggestions', label: 'Suggestions', icon: Sparkles },
    { id: 'analysis', label: 'Analysis', icon: Bug },
    { id: 'natural', label: 'Natural → Code', icon: Bot }
  ];

  const analysisTypes = [
    { type: 'bugs', label: 'Find Bugs', icon: Bug, color: 'text-red-400' },
    { type: 'performance', label: 'Performance', icon: Zap, color: 'text-yellow-400' },
    { type: 'security', label: 'Security', icon: Shield, color: 'text-purple-400' },
    { type: 'explanation', label: 'Explain', icon: HelpCircle, color: 'text-blue-400' }
  ];

  const handleNaturalToCode = async () => {
    if (!nlInput.trim()) return;
    const result = await onNaturalToCode(nlInput, language, code);
    if (result && result.code) {
      // Pass true to indicate this should replace current line or insert as new block
      onAcceptSuggestion(result.code, true);
      setNlInput('');
    }
  };

  return (
    <div className="bg-gray-800 rounded-lg p-4 h-full flex flex-col">
      <div className="flex items-center gap-2 mb-4">
        <Bot className="w-5 h-5 text-blue-500" />
        <h2 className="text-lg font-semibold">AI Assistant</h2>
      </div>

      {/* Tabs */}
      <div className="flex gap-2 mb-4">
        {tabs.map(tab => (
          <button
            key={tab.id}
            onClick={() => setActiveTab(tab.id)}
            className={`flex items-center gap-1 px-3 py-1 rounded text-sm transition-colors ${
              activeTab === tab.id 
                ? 'bg-blue-600 text-white' 
                : 'bg-gray-700 text-gray-300 hover:bg-gray-600'
            }`}
          >
            <tab.icon className="w-4 h-4" />
            {tab.label}
          </button>
        ))}
      </div>

      <div className="flex-1 overflow-auto">
        {/* Suggestions Tab */}
        {activeTab === 'suggestions' && (
          <div>
            {isLoading ? (
              <div className="flex items-center justify-center p-8">
                <Loader2 className="w-6 h-6 animate-spin text-blue-500" />
              </div>
            ) : suggestions.length > 0 ? (
              <div className="space-y-2">
                <p className="text-sm text-gray-400 mb-2">Click to insert:</p>
                {suggestions.map((suggestion, index) => (
                  <button
                    key={index}
                    onClick={() => onAcceptSuggestion(suggestion)}
                    className="w-full text-left p-3 bg-gray-700 hover:bg-gray-600 rounded-lg transition-colors group"
                  >
                    <pre className="text-sm text-gray-300 font-mono whitespace-pre-wrap">
                      {suggestion}
                    </pre>
                    <ChevronRight className="w-4 h-4 text-gray-500 group-hover:text-gray-300 float-right -mt-4" />
                  </button>
                ))}
              </div>
            ) : (
              <p className="text-gray-500 text-sm">
                Start typing to see AI suggestions...
              </p>
            )}
          </div>
        )}

        {/* Analysis Tab */}
        {activeTab === 'analysis' && (
          <div>
            <div className="grid grid-cols-2 gap-2 mb-4">
              {analysisTypes.map(({ type, label, icon: Icon, color }) => (
                <button
                  key={type}
                  onClick={() => onAnalyze(code, language, type)}
                  disabled={isLoading}
                  className="flex items-center gap-2 p-2 bg-gray-700 hover:bg-gray-600 disabled:opacity-50 rounded-lg transition-colors"
                >
                  <Icon className={`w-4 h-4 ${color}`} />
                  <span className="text-sm">{label}</span>
                </button>
              ))}
            </div>

            {isLoading ? (
              <div className="flex items-center justify-center p-8">
                <Loader2 className="w-6 h-6 animate-spin text-blue-500" />
              </div>
            ) : analysis ? (
              <div className="space-y-3">
                <div className="p-3 bg-gray-700 rounded-lg">
                  <p className="text-sm text-gray-300 whitespace-pre-wrap">
                    {analysis.analysis}
                  </p>
                </div>
                {analysis.issues && analysis.issues.length > 0 && (
                  <div>
                    <p className="text-sm font-semibold text-gray-400 mb-2">Issues found:</p>
                    {analysis.issues.map((issue, index) => (
                      <div key={index} className="p-2 bg-red-900/20 border border-red-800 rounded text-sm text-red-400 mb-2">
                        {issue}
                      </div>
                    ))}
                  </div>
                )}
              </div>
            ) : (
              <p className="text-gray-500 text-sm">
                Click an analysis type above to scan your code
              </p>
            )}
          </div>
        )}

        {/* Natural Language Tab */}
        {activeTab === 'natural' && (
          <div>
            <p className="text-sm text-gray-400 mb-3">
              Describe what you want in plain English:
            </p>
            <textarea
              value={nlInput}
              onChange={(e) => setNlInput(e.target.value)}
              placeholder="E.g., 'Create a function that reverses a string' or 'Add error handling to this function'"
              className="w-full p-3 bg-gray-700 text-gray-300 rounded-lg resize-none h-24 text-sm focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
            <button
              onClick={handleNaturalToCode}
              disabled={!nlInput.trim() || isLoading}
              className="mt-3 w-full bg-blue-600 hover:bg-blue-700 disabled:bg-gray-600 text-white py-2 rounded-lg flex items-center justify-center gap-2 transition-colors"
            >
              {isLoading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Generating...
                </>
              ) : (
                <>
                  <Sparkles className="w-4 h-4" />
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
