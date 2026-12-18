import React, { useEffect, useState } from 'react';
import {
  BarChart3, Info, AlertTriangle, ShieldCheck,
  RefreshCw, TrendingUp, Layers
} from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../components/Toast';

export default function FeatureImportancePage() {
  const { addToast } = useToast();
  const [models, setModels] = useState([]);
  const [selectedModelId, setSelectedModelId] = useState(null);
  const [features, setFeatures] = useState([]);
  const [modelInfo, setModelInfo] = useState(null);
  const [loading, setLoading] = useState(true);

  const fetchModels = async () => {
    try {
      setLoading(true);
      const list = await api.getModels();
      setModels(list);
      if (list.length > 0 && !selectedModelId) {
        setSelectedModelId(list[0].id);
      }
    } catch (err) {
      addToast(err.message || 'Failed to load models', 'error');
    } finally {
      setLoading(false);
    }
  };

  const loadFeatureImportance = async (id) => {
    try {
      const res = await api.getModelFeatureImportance(id);
      setFeatures(res.features || []);
      const m = models.find((item) => item.id === id);
      setModelInfo(m);
    } catch (err) {
      addToast(err.message || 'Failed to fetch feature importance', 'error');
    }
  };

  useEffect(() => {
    fetchModels();
  }, []);

  useEffect(() => {
    if (selectedModelId) {
      loadFeatureImportance(selectedModelId);
    }
  }, [selectedModelId, models]);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] gap-3">
        <RefreshCw className="w-8 h-8 text-blue-600 animate-spin" />
        <p className="text-sm font-medium text-slate-500">Computing feature importance rankings...</p>
      </div>
    );
  }

  const maxPct = features.length > 0 ? Math.max(...features.map((f) => f.percentage || 0)) : 1;

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200/80 dark:border-slate-800">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Feature Importance &amp; Explainability
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Model-derived feature weights, relative Gini split importance, and financial domain risk rationales
          </p>
        </div>

        {models.length > 0 && (
          <div className="flex items-center gap-2">
            <span className="text-xs text-slate-500">Inspect Model:</span>
            <select
              value={selectedModelId || ''}
              onChange={(e) => setSelectedModelId(Number(e.target.value))}
              className="px-3 py-1.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs font-semibold text-slate-800 dark:text-slate-200"
            >
              {models.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name} ({m.algorithm})
                </option>
              ))}
            </select>
          </div>
        )}
      </div>

      {/* Causation vs Correlation Educational Alert */}
      <div className="p-4 rounded-2xl bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-900 text-blue-900 dark:text-blue-200 space-y-1 text-xs">
        <div className="flex items-center gap-2 font-bold text-sm">
          <Info className="w-4 h-4 text-blue-600" />
          <span>Interpretability &amp; Causality Disclaimer</span>
        </div>
        <p className="text-blue-800 dark:text-blue-300 leading-relaxed">
          Feature importance values reflect the mean reduction in Gini impurity or loss gradient contributed by each attribute
          across ensemble decision splits. High feature importance demonstrates <strong>strong predictive association</strong> within
          the dataset, <strong>not direct personal causality</strong>. Credit underwriting regulations require holistic review of individual borrower circumstances.
        </p>
      </div>

      {features.length === 0 ? (
        <div className="p-12 text-center bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 text-slate-400 text-sm">
          No feature importance data for this model. Train a Random Forest or Gradient Boosting model first.
        </div>
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Main Ranked Feature Bars */}
          <div className="lg:col-span-7 bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
            <div className="flex items-center justify-between">
              <h3 className="font-bold text-sm text-slate-900 dark:text-white">
                Predictor Weight Ranking
              </h3>
              <span className="text-[11px] font-mono text-slate-400">
                Total features: {features.length}
              </span>
            </div>

            <div className="space-y-4 pt-2">
              {features.map((item) => {
                const widthPct = Math.max(3, (item.percentage / maxPct) * 100);

                return (
                  <div key={item.feature} className="space-y-1.5">
                    <div className="flex items-center justify-between text-xs">
                      <div className="flex items-center gap-2">
                        <span className="w-5 h-5 rounded-full bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-400 text-[10px] font-bold flex items-center justify-center">
                          {item.rank}
                        </span>
                        <span className="font-bold text-slate-800 dark:text-slate-200">
                          {item.feature.replace(/_/g, ' ').toUpperCase()}
                        </span>
                      </div>
                      <div className="flex items-center gap-2 font-mono">
                        <span className="text-slate-400 text-[11px]">Score: {item.importance}</span>
                        <span className="font-bold text-blue-600 dark:text-blue-400 text-xs">
                          {item.percentage}%
                        </span>
                      </div>
                    </div>

                    {/* Bar */}
                    <div className="w-full h-3 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                      <div
                        className="h-full rounded-full bg-gradient-to-r from-blue-500 via-indigo-500 to-purple-600 transition-all duration-500"
                        style={{ width: `${widthPct}%` }}
                      />
                    </div>
                  </div>
                );
              })}
            </div>
          </div>

          {/* Feature Risk Explanations */}
          <div className="lg:col-span-5 space-y-4">
            <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-3">
              <h3 className="font-bold text-sm text-slate-900 dark:text-white">
                Financial Risk Mechanistic Insights
              </h3>
              <p className="text-xs text-slate-500">
                Understanding why top variables drive risk classifications:
              </p>

              <div className="space-y-3 pt-2 text-xs">
                {features.slice(0, 5).map((f) => (
                  <div
                    key={f.feature}
                    className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800/60 border border-slate-200 dark:border-slate-700/60 space-y-1"
                  >
                    <div className="flex items-center justify-between">
                      <span className="font-bold text-slate-900 dark:text-white">
                        {f.feature.replace(/_/g, ' ').toUpperCase()}
                      </span>
                      <span className="font-mono text-blue-600 dark:text-blue-400 font-semibold">
                        Rank #{f.rank}
                      </span>
                    </div>
                    <p className="text-slate-600 dark:text-slate-300 text-[11px] leading-relaxed">
                      {f.description}
                    </p>
                  </div>
                ))}
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
