import React from 'react';

const FeaturePreview = () => {
  const features = [
    {
      icon: '✅',
      title: 'AI Code Intelligence',
      description: 'Real-time suggestions and code analysis powered by AI',
      color: 'text-green-400',
      status: 'Live Now!'
    },
    {
      icon: '📊',
      title: 'Performance Profiling',
      description: 'Visualize execution bottlenecks and memory usage patterns',
      color: 'text-purple-400',
      status: 'Coming Soon'
    },
    {
      icon: '🎯',
      title: 'Code Challenges',
      description: 'Compete in real-time coding challenges with leaderboards',
      color: 'text-orange-400',
      status: 'Coming Soon'
    }
  ];

  return (
    <div className="mt-8 bg-gray-800 rounded-lg p-6">
      <h3 className="text-xl font-semibold mb-4">Features</h3>
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4 text-sm">
        {features.map((feature, index) => (
          <div key={index} className="bg-gray-700 p-4 rounded-lg relative">
            {feature.status === 'Live Now!' && (
              <span className="absolute top-2 right-2 text-xs bg-green-600 text-white px-2 py-1 rounded">
                {feature.status}
              </span>
            )}
            <h4 className={`font-semibold ${feature.color} mb-2`}>
              {feature.icon} {feature.title}
            </h4>
            <p className="text-gray-400">{feature.description}</p>
          </div>
        ))}
      </div>
    </div>
  );
};

export default FeaturePreview;