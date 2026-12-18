import React from 'react';

export default function FeatureImportanceBar({ features = [], maxItems = 10 }) {
  if (!features || features.length === 0) {
    return (
      <div className="flex items-center justify-center h-48 text-slate-400 text-sm">
        No feature importance data available.
      </div>
    );
  }

  const topItems = features.slice(0, maxItems);
  const maxPct = Math.max(...topItems.map((f) => f.percentage || 0), 1);

  return (
    <div className="flex flex-col gap-3 py-1">
      {topItems.map((item) => {
        const widthPct = Math.max(4, (item.percentage / maxPct) * 100);

        return (
          <div key={item.feature} className="flex flex-col gap-1">
            <div className="flex items-center justify-between text-xs">
              <div className="flex items-center gap-2">
                <span className="w-5 h-5 flex items-center justify-center rounded-full bg-slate-100 dark:bg-slate-800 text-[10px] font-bold text-slate-600 dark:text-slate-300">
                  {item.rank}
                </span>
                <span className="font-semibold text-slate-800 dark:text-slate-200">
                  {item.feature.replace(/_/g, ' ')}
                </span>
              </div>
              <span className="font-mono font-bold text-blue-600 dark:text-blue-400">
                {item.percentage}%
              </span>
            </div>

            {/* Bar */}
            <div className="w-full h-2.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
              <div
                className="h-full rounded-full bg-gradient-to-r from-blue-500 to-indigo-600 transition-all duration-500"
                style={{ width: `${widthPct}%` }}
              />
            </div>

            {item.description && (
              <p className="text-[11px] text-slate-500 dark:text-slate-400 pl-7 line-clamp-1">
                {item.description}
              </p>
            )}
          </div>
        );
      })}
    </div>
  );
}
