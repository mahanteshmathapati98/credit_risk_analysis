import React from 'react';

export default function ConfusionMatrixGrid({ matrix = [], classes = [] }) {
  if (!matrix || matrix.length === 0 || !classes || classes.length === 0) {
    return (
      <div className="flex items-center justify-center h-48 text-slate-400 text-sm">
        No confusion matrix data available.
      </div>
    );
  }

  // Calculate totals and max value for color intensity
  const allValues = matrix.flat();
  const maxValue = Math.max(...allValues, 1);
  const rowTotals = matrix.map((row) => row.reduce((a, b) => a + b, 0));
  const colTotals = classes.map((_, colIdx) =>
    matrix.reduce((sum, row) => sum + row[colIdx], 0)
  );

  return (
    <div className="flex flex-col items-center overflow-x-auto py-2">
      <div className="text-center mb-3 text-xs font-semibold uppercase tracking-wider text-slate-500">
        Predicted Class &rarr;
      </div>

      <div className="flex">
        {/* Actual label vertical header */}
        <div className="flex items-center justify-center mr-3">
          <span className="text-xs font-semibold uppercase tracking-wider text-slate-500 -rotate-90 whitespace-nowrap">
            &larr; Actual Class
          </span>
        </div>

        <div>
          {/* Table */}
          <table className="border-collapse text-xs">
            <thead>
              <tr>
                <th className="p-2 border border-transparent"></th>
                {classes.map((cls) => (
                  <th
                    key={`col-${cls}`}
                    className="p-2.5 font-semibold text-slate-700 dark:text-slate-300 bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 rounded-t"
                  >
                    {cls}
                  </th>
                ))}
                <th className="p-2.5 font-bold text-slate-500 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700">
                  Total
                </th>
              </tr>
            </thead>
            <tbody>
              {matrix.map((row, rowIdx) => {
                const actualClass = classes[rowIdx];
                const rowTotal = rowTotals[rowIdx];

                return (
                  <tr key={`row-${actualClass}`}>
                    <td className="p-2.5 font-semibold text-slate-700 dark:text-slate-300 bg-slate-100 dark:bg-slate-800 border border-slate-200 dark:border-slate-700 text-right whitespace-nowrap">
                      {actualClass}
                    </td>

                    {row.map((cellValue, colIdx) => {
                      const isDiagonal = rowIdx === colIdx;
                      const intensity = Math.min(1, cellValue / maxValue);
                      const pctOfRow = rowTotal > 0 ? ((cellValue / rowTotal) * 100).toFixed(1) : 0;

                      // Color based on whether it is correct (diagonal) or misclassification
                      let bgStyle = {};
                      if (isDiagonal) {
                        bgStyle = {
                          backgroundColor: `rgba(16, 185, 129, ${Math.max(0.15, intensity * 0.75)})`,
                        };
                      } else {
                        bgStyle = {
                          backgroundColor:
                            cellValue > 0
                              ? `rgba(239, 68, 68, ${Math.max(0.1, intensity * 0.5)})`
                              : 'transparent',
                        };
                      }

                      return (
                        <td
                          key={`cell-${rowIdx}-${colIdx}`}
                          style={bgStyle}
                          className="p-3.5 text-center font-semibold text-slate-900 dark:text-white border border-slate-200 dark:border-slate-700 min-w-[70px] transition-colors"
                        >
                          <div className="text-sm font-bold">{cellValue}</div>
                          <div className="text-[10px] text-slate-500 dark:text-slate-400 mt-0.5">
                            {pctOfRow}%
                          </div>
                        </td>
                      );
                    })}

                    <td className="p-2.5 text-center font-bold text-slate-600 dark:text-slate-400 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700">
                      {rowTotal}
                    </td>
                  </tr>
                );
              })}

              {/* Column Totals */}
              <tr>
                <td className="p-2.5 font-bold text-slate-500 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700 text-right">
                  Total
                </td>
                {colTotals.map((tot, idx) => (
                  <td
                    key={`col-tot-${idx}`}
                    className="p-2.5 text-center font-bold text-slate-600 dark:text-slate-400 bg-slate-50 dark:bg-slate-900 border border-slate-200 dark:border-slate-700"
                  >
                    {tot}
                  </td>
                ))}
                <td className="p-2.5 text-center font-extrabold text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-950/40 border border-slate-200 dark:border-slate-700">
                  {allValues.reduce((a, b) => a + b, 0)}
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div className="flex items-center gap-6 mt-3 text-xs text-slate-500">
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded bg-emerald-500/50 inline-block" />
          <span>Correct (True Positives / Negatives)</span>
        </div>
        <div className="flex items-center gap-2">
          <span className="w-3 h-3 rounded bg-rose-500/40 inline-block" />
          <span>Misclassified</span>
        </div>
      </div>
    </div>
  );
}
