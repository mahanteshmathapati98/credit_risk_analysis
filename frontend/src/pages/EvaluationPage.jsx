import React, { useEffect, useState } from 'react';
import {
  Award, BarChart3, CheckCircle2, AlertCircle, RefreshCw,
  GitCompare, Layers, Activity, FileText
} from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../components/Toast';
import ConfusionMatrixGrid from '../charts/ConfusionMatrixGrid';
import RocCurveView from '../charts/RocCurveView';
import ModelComparisonBar from '../charts/ModelComparisonBar';

export default function EvaluationPage() {
  const { addToast } = useToast();
  const [models, setModels] = useState([]);
  const [selectedModelId, setSelectedModelId] = useState(null);
  const [modelDetail, setModelDetail] = useState(null);
  const [comparisonData, setComparisonData] = useState(null);
  const [loading, setLoading] = useState(true);

  // Tab: 'evaluation' or 'comparison'
  const [viewTab, setViewTab] = useState('evaluation');

  const fetchModels = async () => {
    try {
      setLoading(true);
      const list = await api.getModels();
      setModels(list);
      if (list.length > 0 && !selectedModelId) {
        setSelectedModelId(list[0].id);
      }
      const comp = await api.compareModels();
      setComparisonData(comp);
    } catch (err) {
      addToast(err.message || 'Failed to fetch models', 'error');
    } finally {
      setLoading(false);
    }
  };

  const fetchModelDetail = async (id) => {
    try {
      const detail = await api.getModel(id);
      setModelDetail(detail);
    } catch (err) {
      addToast(err.message || 'Failed to fetch model evaluation', 'error');
    }
  };

  useEffect(() => {
    fetchModels();
  }, []);

  useEffect(() => {
    if (selectedModelId) {
      fetchModelDetail(selectedModelId);
    }
  }, [selectedModelId]);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] gap-3">
        <RefreshCw className="w-8 h-8 text-blue-600 animate-spin" />
        <p className="text-sm font-medium text-slate-500">Loading model evaluation metrics...</p>
      </div>
    );
  }

  if (models.length === 0) {
    return (
      <div className="max-w-md mx-auto my-12 p-8 text-center bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
        <div className="w-12 h-12 rounded-2xl bg-blue-50 dark:bg-blue-950 text-blue-600 dark:text-blue-400 mx-auto flex items-center justify-center">
          <Award className="w-6 h-6" />
        </div>
        <h3 className="font-bold text-slate-900 dark:text-white">No Models Trained Yet</h3>
        <p className="text-xs text-slate-500">
          Train a Random Forest or Gradient Boosting model to inspect confusion matrices, ROC curves, and cross-validation reports.
        </p>
      </div>
    );
  }

  const evalData = modelDetail?.metrics;

  return (
    <div className="space-y-6">
      {/* Top Header & Model Selector */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200/80 dark:border-slate-800">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Model Evaluation &amp; Diagnostics
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Multiclass precision/recall/F1, confusion matrix, ROC-AUC, cross-validation, and algorithm benchmark
          </p>
        </div>

        <div className="flex items-center gap-3">
          {/* Tab Selector */}
          <div className="p-1 rounded-xl bg-slate-100 dark:bg-slate-800 flex text-xs font-semibold">
            <button
              onClick={() => setViewTab('evaluation')}
              className={`px-3 py-1.5 rounded-lg transition ${
                viewTab === 'evaluation'
                  ? 'bg-white dark:bg-slate-900 text-blue-600 dark:text-blue-400 shadow-sm'
                  : 'text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'
              }`}
            >
              Selected Model
            </button>
            <button
              onClick={() => setViewTab('comparison')}
              className={`px-3 py-1.5 rounded-lg transition ${
                viewTab === 'comparison'
                  ? 'bg-white dark:bg-slate-900 text-blue-600 dark:text-blue-400 shadow-sm'
                  : 'text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'
              }`}
            >
              Compare All Models
            </button>
          </div>

          {viewTab === 'evaluation' && (
            <select
              value={selectedModelId || ''}
              onChange={(e) => setSelectedModelId(Number(e.target.value))}
              className="px-3 py-1.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-900 text-xs font-medium text-slate-800 dark:text-slate-200"
            >
              {models.map((m) => (
                <option key={m.id} value={m.id}>
                  {m.name} ({m.algorithm} - {Math.round(m.accuracy * 100)}%)
                </option>
              ))}
            </select>
          )}
        </div>
      </div>

      {viewTab === 'evaluation' && modelDetail && evalData && (
        <div className="space-y-6">
          {/* Metrics Overview Ribbon */}
          <div className="grid grid-cols-2 sm:grid-cols-4 lg:grid-cols-6 gap-3">
            <div className="bg-white dark:bg-slate-900 p-4 rounded-xl border border-slate-200/80 dark:border-slate-800">
              <span className="text-[10px] uppercase font-bold text-slate-400 block">Accuracy</span>
              <span className="text-xl font-extrabold text-blue-600 dark:text-blue-400 mt-1 block">
                {(evalData.accuracy * 100).toFixed(1)}%
              </span>
              <span className="text-[10px] text-slate-400">Overall holdout score</span>
            </div>

            <div className="bg-white dark:bg-slate-900 p-4 rounded-xl border border-slate-200/80 dark:border-slate-800">
              <span className="text-[10px] uppercase font-bold text-slate-400 block">Precision (Macro)</span>
              <span className="text-xl font-extrabold text-emerald-600 dark:text-emerald-400 mt-1 block">
                {(evalData.precision_macro * 100).toFixed(1)}%
              </span>
              <span className="text-[10px] text-slate-400">Unweighted class avg</span>
            </div>

            <div className="bg-white dark:bg-slate-900 p-4 rounded-xl border border-slate-200/80 dark:border-slate-800">
              <span className="text-[10px] uppercase font-bold text-slate-400 block">Recall (Macro)</span>
              <span className="text-xl font-extrabold text-amber-600 dark:text-amber-400 mt-1 block">
                {(evalData.recall_macro * 100).toFixed(1)}%
              </span>
              <span className="text-[10px] text-slate-400">Sensitivity across tiers</span>
            </div>

            <div className="bg-white dark:bg-slate-900 p-4 rounded-xl border border-slate-200/80 dark:border-slate-800">
              <span className="text-[10px] uppercase font-bold text-slate-400 block">F1-Score (Macro)</span>
              <span className="text-xl font-extrabold text-purple-600 dark:text-purple-400 mt-1 block">
                {(evalData.f1_macro * 100).toFixed(1)}%
              </span>
              <span className="text-[10px] text-slate-400">Harmonic mean</span>
            </div>

            <div className="bg-white dark:bg-slate-900 p-4 rounded-xl border border-slate-200/80 dark:border-slate-800">
              <span className="text-[10px] uppercase font-bold text-slate-400 block">ROC-AUC</span>
              <span className="text-xl font-extrabold text-indigo-600 dark:text-indigo-400 mt-1 block">
                {evalData.roc_auc ? evalData.roc_auc.toFixed(3) : 'N/A'}
              </span>
              <span className="text-[10px] text-slate-400">One-vs-Rest metric</span>
            </div>

            <div className="bg-white dark:bg-slate-900 p-4 rounded-xl border border-slate-200/80 dark:border-slate-800">
                <span className="text-[10px] uppercase font-bold text-slate-400 block">
                  {evalData.cv_n_splits ? `${evalData.cv_n_splits}-Fold CV Mean` : 'Cross-Validation Mean'}
                </span>
              <span className="text-xl font-extrabold text-slate-800 dark:text-slate-100 mt-1 block">
                {evalData.cv_mean_accuracy ? `${(evalData.cv_mean_accuracy * 100).toFixed(1)}%` : 'N/A'}
              </span>
              <span className="text-[10px] text-slate-400">
                {evalData.cv_std_accuracy ? `&plusmn;${(evalData.cv_std_accuracy * 100).toFixed(1)}% std` : 'Stratified CV'}
              </span>
            </div>
          </div>

          {/* Model Config Details */}
          <div className="bg-slate-50 dark:bg-slate-900/60 p-4 rounded-xl border border-slate-200 dark:border-slate-800 flex flex-wrap items-center justify-between gap-4 text-xs">
            <div>
              <span className="text-slate-400">Model:</span>{' '}
              <strong className="text-slate-900 dark:text-white">{modelDetail.name}</strong>
              <span className="text-slate-400 ml-3">Algorithm:</span>{' '}
              <span className="font-semibold text-blue-600">{modelDetail.algorithm}</span>
              <span className="text-slate-400 ml-3">Dataset:</span>{' '}
              <span className="text-slate-700 dark:text-slate-300">{modelDetail.dataset_name}</span>
            </div>
            <div className="flex items-center gap-2">
              <span className="px-2.5 py-0.5 rounded-full bg-slate-200 dark:bg-slate-800 font-mono text-[11px]">
                Imbalance: {modelDetail.imbalance_strategy}
              </span>
              <span className="px-2.5 py-0.5 rounded-full bg-slate-200 dark:bg-slate-800 font-mono text-[11px]">
                Test Holdout: {Math.round(modelDetail.test_size * 100)}%
              </span>
            </div>
          </div>

          {/* Confusion Matrix & ROC Curve */}
          <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
            {/* Confusion Matrix */}
            <div className="lg:col-span-7 bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
              <div>
                <h3 className="font-bold text-sm text-slate-900 dark:text-white">
                  Confusion Matrix Grid
                </h3>
                <p className="text-xs text-slate-500">
                  Ground truth loan defaults versus model risk tier predictions
                </p>
              </div>

              <ConfusionMatrixGrid
                matrix={evalData.confusion_matrix}
                classes={evalData.classes}
              />
            </div>

            {/* ROC Curve */}
            <div className="lg:col-span-5 bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
              <div>
                <h3 className="font-bold text-sm text-slate-900 dark:text-white">
                  ROC Curve &amp; AUC Discriminator
                </h3>
                <p className="text-xs text-slate-500">
                  Sensitivity vs 1 - Specificity across classification thresholds
                </p>
              </div>

              <RocCurveView rocData={evalData.roc_curve} />
            </div>
          </div>

          {/* Classification Report Table */}
          <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
            <h3 className="font-bold text-sm text-slate-900 dark:text-white">
              Per-Class Classification Report
            </h3>

            <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                  <tr>
                    <th className="p-3 font-semibold">Credit Risk Category</th>
                    <th className="p-3 font-semibold">Precision</th>
                    <th className="p-3 font-semibold">Recall (Sensitivity)</th>
                    <th className="p-3 font-semibold">F1-Score</th>
                    <th className="p-3 font-semibold">Test Support</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {Object.entries(evalData.per_class_metrics || {}).map(([cls, metrics]) => (
                    <tr key={cls} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/30">
                      <td className="p-3 font-bold text-slate-900 dark:text-white flex items-center gap-2">
                        <span className="w-2.5 h-2.5 rounded-full bg-blue-500" />
                        <span>{cls}</span>
                      </td>
                      <td className="p-3 font-mono font-semibold text-emerald-600 dark:text-emerald-400">
                        {(metrics.precision * 100).toFixed(1)}%
                      </td>
                      <td className="p-3 font-mono font-semibold text-amber-600 dark:text-amber-400">
                        {(metrics.recall * 100).toFixed(1)}%
                      </td>
                      <td className="p-3 font-mono font-semibold text-purple-600 dark:text-purple-400">
                        {(metrics.f1_score * 100).toFixed(1)}%
                      </td>
                      <td className="p-3 font-mono text-slate-500">{metrics.support} samples</td>
                    </tr>
                  ))}
                  {/* Summary Rows */}
                  <tr className="bg-slate-50/60 dark:bg-slate-800/40 font-bold border-t-2 border-slate-200 dark:border-slate-700">
                    <td className="p-3">Macro Average</td>
                    <td className="p-3 font-mono">{(evalData.precision_macro * 100).toFixed(1)}%</td>
                    <td className="p-3 font-mono">{(evalData.recall_macro * 100).toFixed(1)}%</td>
                    <td className="p-3 font-mono">{(evalData.f1_macro * 100).toFixed(1)}%</td>
                    <td className="p-3 font-mono text-slate-500">
                      {Object.values(evalData.per_class_metrics || {}).reduce((s, m) => s + m.support, 0)}
                    </td>
                  </tr>
                  <tr className="bg-slate-50/60 dark:bg-slate-800/40 font-bold">
                    <td className="p-3">Weighted Average</td>
                    <td className="p-3 font-mono">{(evalData.precision_weighted * 100).toFixed(1)}%</td>
                    <td className="p-3 font-mono">{(evalData.recall_weighted * 100).toFixed(1)}%</td>
                    <td className="p-3 font-mono">{(evalData.f1_weighted * 100).toFixed(1)}%</td>
                    <td className="p-3 font-mono text-slate-500">
                      {Object.values(evalData.per_class_metrics || {}).reduce((s, m) => s + m.support, 0)}
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}

      {/* Model Comparison Tab */}
      {viewTab === 'comparison' && comparisonData && (
        <div className="space-y-6">
          <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
            <h3 className="font-bold text-sm text-slate-900 dark:text-white">
              Comparative Algorithm Benchmark
            </h3>
            <p className="text-xs text-slate-500">
              Side-by-side performance comparison across Random Forest and Gradient Boosting architectures
            </p>

            <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800">
              <table className="w-full text-xs text-left">
                <thead className="bg-slate-50 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                  <tr>
                    <th className="p-3 font-semibold">Model Name</th>
                    <th className="p-3 font-semibold">Algorithm</th>
                    <th className="p-3 font-semibold">Accuracy</th>
                    <th className="p-3 font-semibold">Precision</th>
                    <th className="p-3 font-semibold">Recall</th>
                    <th className="p-3 font-semibold">F1-Score</th>
                    <th className="p-3 font-semibold">ROC-AUC</th>
                    <th className="p-3 font-semibold">CV Folds</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {comparisonData.metrics_comparison.map((item, idx) => (
                    <tr key={idx} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/30">
                      <td className="p-3 font-bold text-slate-900 dark:text-white">
                        {item.model_name}
                      </td>
                      <td className="p-3">
                        <span className="px-2 py-0.5 rounded-full bg-blue-50 dark:bg-blue-950 text-blue-700 dark:text-blue-300 font-semibold text-[11px]">
                          {item.algorithm}
                        </span>
                      </td>
                      <td className="p-3 font-mono font-bold text-blue-600 dark:text-blue-400">
                        {item['Accuracy (%)']}%
                      </td>
                      <td className="p-3 font-mono font-semibold text-emerald-600 dark:text-emerald-400">
                        {item['Precision (%)']}%
                      </td>
                      <td className="p-3 font-mono font-semibold text-amber-600 dark:text-amber-400">
                        {item['Recall (%)']}%
                      </td>
                      <td className="p-3 font-mono font-bold text-purple-600 dark:text-purple-400">
                        {item['F1-Score (%)']}%
                      </td>
                      <td className="p-3 font-mono text-slate-700 dark:text-slate-300">
                        {item['ROC-AUC'] !== 'N/A' ? item['ROC-AUC'] : 'N/A'}
                      </td>
                      <td className="p-3 font-mono">
                        {item['CV Folds'] ?? 'N/A'}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
