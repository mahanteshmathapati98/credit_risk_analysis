
import React from 'react';
import {
  BarChart, Bar, XAxis, YAxis, CartesianGrid, Tooltip, Legend, ResponsiveContainer
} from 'recharts';

// Convert long model names into shorter chart labels
const getShortModelName = (name = '') => {
  const algorithm = name.includes('Gradient Boosting')
    ? 'GB'
    : name.includes('Random Forest')
      ? 'RF'
      : 'Model';

  const dataset = name
    .replace(/^(Random Forest|Gradient Boosting)\s*-\s*/, '')
    .replace(' Dataset', '')
    .replace(' Credit-like Synthetic Sample', ' Credit')
    .replace(' Credit Risk', ' Credit');

  return `${dataset} - ${algorithm}`;
};

export default function ModelComparisonBar({ data = [] }) {
  if (!data || data.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-72 text-slate-400 dark:text-slate-500 text-sm">
        Train models to display performance comparison metrics
      </div>
    );
  }

  return (
    <div className="w-full h-80">
      <ResponsiveContainer width="100%" height="100%">
        <BarChart
          data={data}
          margin={{ top: 20, right: 20, left: 0, bottom: 35 }}
        >
          <CartesianGrid strokeDasharray="3 3" opacity={0.15} />

          <XAxis
            dataKey="model_name"
            tickFormatter={getShortModelName}
            tick={{ fontSize: 10 }}
            interval={0}
            angle={-12}
            textAnchor="end"
            height={55}
          />

          <YAxis domain={[0, 100]} tick={{ fontSize: 11 }} unit="%" />

          <Tooltip
            formatter={(value) => [`${value}%`]}
            contentStyle={{
              backgroundColor: '#1E293B',
              borderColor: '#334155',
              borderRadius: '0.5rem',
              color: '#F8FAFC',
              fontSize: '12px',
            }}
          />

          <Legend wrapperStyle={{ fontSize: '12px', paddingTop: '10px' }} />

          <Bar dataKey="Accuracy" fill="#3B82F6" radius={[4, 4, 0, 0]} />
          <Bar dataKey="Precision" fill="#10B981" radius={[4, 4, 0, 0]} />
          <Bar dataKey="Recall" fill="#F59E0B" radius={[4, 4, 0, 0]} />
          <Bar dataKey="F1_Score" fill="#8B5CF6" radius={[4, 4, 0, 0]} />
        </BarChart>
      </ResponsiveContainer>
    </div>
  );
}
