import React from 'react';
import {
  LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer
} from 'recharts';

export default function RocCurveView({ rocData }) {
  if (!rocData || !rocData.auc) {
    return (
      <div className="flex flex-col items-center justify-center h-64 text-slate-400 text-sm">
        ROC curve not applicable or probability predictions unavailable.
      </div>
    );
  }

  // If binary ROC curve
  let chartPoints = [];
  if (rocData.type === 'binary' && rocData.fpr && rocData.tpr) {
    chartPoints = rocData.fpr.map((fpr, i) => ({
      fpr,
      tpr: rocData.tpr[i] || 0,
      random: fpr,
    }));
  } else if (rocData.type === 'multiclass' && rocData.curves) {
    // Show one representative class or macro points
    const firstClass = Object.keys(rocData.curves)[0];
    const curve = rocData.curves[firstClass];
    if (curve) {
      chartPoints = curve.fpr.map((fpr, i) => ({
        fpr,
        tpr: curve.tpr[i] || 0,
        random: fpr,
      }));
    }
  }

  return (
    <div className="flex flex-col h-full">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs text-slate-500">Receiver Operating Characteristic</span>
        <span className="text-xs px-2.5 py-0.5 rounded-full font-bold bg-blue-100 text-blue-800 dark:bg-blue-950 dark:text-blue-300">
          ROC-AUC: {rocData.auc}
        </span>
      </div>

      <div className="w-full h-64">
        <ResponsiveContainer width="100%" height="100%">
          <LineChart data={chartPoints} margin={{ top: 10, right: 20, left: -10, bottom: 20 }}>
            <CartesianGrid strokeDasharray="3 3" opacity={0.15} />
            <XAxis
              dataKey="fpr"
              domain={[0, 1]}
              type="number"
              tick={{ fontSize: 10 }}
              label={{ value: 'False Positive Rate (FPR)', position: 'insideBottom', offset: -10, fontSize: 10 }}
            />
            <YAxis
              domain={[0, 1]}
              tick={{ fontSize: 10 }}
              label={{ value: 'True Positive Rate (TPR)', angle: -90, position: 'insideLeft', offset: 15, fontSize: 10 }}
            />
            <Tooltip
              formatter={(value, name) => [
                Number(value).toFixed(3),
                name === 'tpr' ? 'Model TPR' : 'Random Guess (y=x)',
              ]}
              contentStyle={{
                backgroundColor: '#0F172A',
                borderColor: '#334155',
                borderRadius: '0.375rem',
                fontSize: '11px',
              }}
            />
            <Line
              type="monotone"
              dataKey="tpr"
              stroke="#3B82F6"
              strokeWidth={2.5}
              dot={false}
              isAnimationActive={false}
            />
            <Line
              type="monotone"
              dataKey="random"
              stroke="#94A3B8"
              strokeDasharray="4 4"
              strokeWidth={1.5}
              dot={false}
              isAnimationActive={false}
            />
          </LineChart>
        </ResponsiveContainer>
      </div>

      <div className="text-[11px] text-slate-400 mt-2 text-center">
        Higher curve separation from diagonal line (AUC &gt; 0.5) indicates superior discriminatory power.
      </div>
    </div>
  );
}
