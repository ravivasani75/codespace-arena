import React from 'react';

const FeaturePreview = ({ theme = 'dark' }) => {
  const features = [
    {
      icon: '✅',
      title: 'AI Code Intelligence',
      description: 'Real-time suggestions and code analysis powered by AI',
      color: theme === 'dark' ? 'text-green-400' : 'text-green-600',
      status: 'Live Now!'
    },
    {
      icon: '📊',
      title: 'Performance Profiling',
      description: 'Visualize execution bottlenecks and memory usage patterns',
      color: theme === 'dark' ? 'text-purple-400' : 'text-purple-600',
      status: 'Coming Soon'
    },
    {
      icon: '🎯',
      title: 'Code Challenges',
      description: 'Compete in real-time coding challenges with leaderboards',
      color: theme === 'dark' ? 'text-orange-400' : 'text-orange-600',
      status: 'Coming Soon'
    }
  ];

  return (
    <div className={`fixed bottom-4 right-4 ${theme === 'dark' ? 'bg-gray-800' : 'bg-white'} rounded-lg p-6 shadow-xl border ${theme === 'dark' ? 'border-gray-700' : 'border-gray-200'
      } max-w-sm transform transition-all duration-500 hover:scale-105 z-40`}>
      <button
        onClick={(e) => e.currentTarget.parentElement.style.display = 'none'}
        className={`absolute top-2 right-2 ${theme === 'dark' ? 'text-gray-500 hover:text-gray-300' : 'text-gray-600 hover:text-gray-800'
          }`}
      >
        ×
      </button>
      <h3 className={`text-xl font-semibold mb-4 ${theme === 'dark' ? 'text-gray-100' : 'text-gray-900'
        }`}>Features</h3>
      <div className="space-y-3 text-sm">
        {features.map((feature, index) => (
          <div key={index} className="relative">
            {feature.status === 'Live Now!' && (
              <span className="absolute -top-1 -right-1 text-xs bg-green-600 text-white px-2 py-0.5 rounded">
                {feature.status}
              </span>
            )}
            <h4 className={`font-semibold ${feature.color} mb-1`}>
              {feature.icon} {feature.title}
            </h4>
            <p className={theme === 'dark' ? 'text-gray-400' : 'text-gray-600'}>
              {feature.description}
            </p>
          </div>
        ))}
      </div>
    </div>
  );
};

export default FeaturePreview;
