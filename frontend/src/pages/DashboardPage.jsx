import React, { useEffect, useState } from 'react';
import { Link } from 'react-router-dom';
import {
  Users, Database, Cpu, Award, TrendingUp, Plus,
  ArrowRight, ShieldAlert, Sparkles, RefreshCw
} from 'lucide-react';
import { api } from '../services/api';
import MetricCard from '../components/MetricCard';
import RiskBadge from '../components/RiskBadge';
import RiskDistributionPie from '../charts/RiskDistributionPie';
import ModelComparisonBar from '../charts/ModelComparisonBar';
import FeatureImportanceBar from '../charts/FeatureImportanceBar';

export default function DashboardPage() {
  const [data, setData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState(null);

  const loadDashboard = async () => {
    try {
      setLoading(true);
      setError(null);
      const res = await api.getDashboard();
      setData(res);
    } catch (err) {
      setError(err.message || 'Failed to fetch dashboard data');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDashboard();
  }, []);

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[60vh] gap-3">
        <RefreshCw className="w-8 h-8 text-blue-600 animate-spin" />
        <p className="text-sm font-medium text-slate-500">Loading intelligence dashboard...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="p-6 max-w-2xl mx-auto rounded-2xl bg-rose-50 dark:bg-rose-950/40 border border-rose-200 dark:border-rose-900 text-rose-800 dark:text-rose-200 space-y-3">
        <div className="flex items-center gap-2 font-bold text-base">
          <ShieldAlert className="w-5 h-5 text-rose-600" />
          <span>Dashboard Connection Failed</span>
        </div>
        <p className="text-xs">{error}</p>
        <button
          onClick={loadDashboard}
          className="px-4 py-2 bg-rose-600 text-white rounded-xl text-xs font-semibold hover:bg-rose-500 transition"
        >
          Retry Connection
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-8">
      {/* Top Banner / Controls */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200/80 dark:border-slate-800">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Credit Risk Analytics Dashboard
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Real-time portfolio metrics, classification distributions, and comparative model diagnostics
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <button
            onClick={loadDashboard}
            className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 transition text-xs flex items-center gap-1.5"
            title="Refresh Dashboard"
          >
            <RefreshCw className="w-3.5 h-3.5" />
            <span className="hidden sm:inline">Refresh</span>
          </button>

          <Link
            to="/predict"
            className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold text-xs shadow-md shadow-blue-600/20 transition"
          >
            <Plus className="w-4 h-4" />
            <span>New Prediction</span>
          </Link>
        </div>
      </div>

      {/* KPI Cards */}
      <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
        <MetricCard
          title="Dataset Records"
          value={data.total_records.toLocaleString()}
          subtitle={`${data.total_datasets} active dataset(s) loaded`}
          icon={Database}
          color="blue"
        />

        <MetricCard
          title="Trained ML Models"
          value={data.total_models}
          subtitle={data.best_model_name ? `Best: ${data.best_model_algorithm}` : 'No models trained'}
          icon={Cpu}
          color="indigo"
          badgeText={data.total_models > 0 ? 'Ready' : 'Pending'}
        />

        <MetricCard
          title="Top Accuracy"
          value={data.best_accuracy > 0 ? `${data.best_accuracy}%` : 'N/A'}
          subtitle={`Macro F1: ${data.best_f1}%`}
          icon={Award}
          color="emerald"
          badgeText={data.best_model_algorithm || undefined}
        />

        <MetricCard
          title="Total Predictions"
          value={data.total_predictions.toLocaleString()}
          subtitle="Saved applicant evaluations"
          icon={Users}
          color="amber"
        />
      </div>


      {/* Latest Model Validation Details */}
      <div className="bg-white dark:bg-slate-900 rounded-2xl p-6 border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-5">
        <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-2">
          <div>
            <h2 className="text-sm font-bold text-slate-900 dark:text-white">
              Latest Model Validation
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
              Dataset and train-test split details from the most recent training run
            </p>
          </div>

          <span className="text-[10px] font-semibold uppercase tracking-wider text-blue-600 dark:text-blue-400 bg-blue-50 dark:bg-blue-950/50 px-3 py-1.5 rounded-full w-fit">
            Latest Training
          </span>
        </div>

        <div>
          <p className="text-xs text-slate-500 dark:text-slate-400">
            Model Name
          </p>
          <h3 className="text-sm font-bold text-slate-900 dark:text-white mt-1">
            {data.latest_model_name || 'No model trained yet'}
          </h3>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Algorithm: {data.latest_model_algorithm || 'N/A'}
          </p>
        </div>

        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">

          {/* Total Samples */}
          <div className="p-4 rounded-xl bg-slate-50 dark:bg-slate-800/70">
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Total Samples
            </p>
            <p className="text-2xl font-bold text-slate-900 dark:text-white mt-2">
              {data.latest_total_samples?.toLocaleString() ?? 'N/A'}
            </p>
          </div>

          {/* Training Samples */}
          <div className="p-4 rounded-xl bg-blue-50 dark:bg-blue-950/30">
            <p className="text-xs text-blue-600 dark:text-blue-400">
              Training Samples
            </p>
            <p className="text-2xl font-bold text-slate-900 dark:text-white mt-2">
              {data.latest_train_samples?.toLocaleString() ?? 'N/A'}
            </p>
          </div>

          {/* Testing Samples */}
          <div className="p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/30">
            <p className="text-xs text-emerald-600 dark:text-emerald-400">
              Testing Samples
            </p>
            <p className="text-2xl font-bold text-slate-900 dark:text-white mt-2">
              {data.latest_test_samples?.toLocaleString() ?? 'N/A'}
            </p>
          </div>

        </div>

        {/* Latest Model Performance Metrics */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 mt-4">

          {/* Accuracy */}
          <div className="p-4 rounded-xl bg-purple-50 dark:bg-purple-950/30">
            <p className="text-xs text-purple-600 dark:text-purple-400">
              Accuracy
            </p>
            <p className="text-2xl font-bold text-slate-900 dark:text-white mt-2">
              {data.latest_accuracy ?? 0}%
            </p>
          </div>

          {/* Precision */}
          <div className="p-4 rounded-xl bg-blue-50 dark:bg-blue-950/30">
            <p className="text-xs text-blue-600 dark:text-blue-400">
              Precision
            </p>
            <p className="text-2xl font-bold text-slate-900 dark:text-white mt-2">
              {data.latest_precision ?? 0}%
            </p>
          </div>

          {/* Recall */}
          <div className="p-4 rounded-xl bg-emerald-50 dark:bg-emerald-950/30">
            <p className="text-xs text-emerald-600 dark:text-emerald-400">
              Recall
            </p>
            <p className="text-2xl font-bold text-slate-900 dark:text-white mt-2">
              {data.latest_recall ?? 0}%
            </p>
          </div>

          {/* F1 Score */}
          <div className="p-4 rounded-xl bg-amber-50 dark:bg-amber-950/30">
            <p className="text-xs text-amber-600 dark:text-amber-400">
              F1 Score
            </p>
            <p className="text-2xl font-bold text-slate-900 dark:text-white mt-2">
              {data.latest_f1 ?? 0}%
            </p>
          </div>

        </div>
      </div>


      


      {/* Charts Section: Pie Distribution & Model Comparison */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Risk Distribution Chart */}
        <div className="lg:col-span-5 bg-white dark:bg-slate-900 rounded-2xl p-6 border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                Credit Risk Tier Distribution
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Low vs Medium vs High risk applicants
              </p>
            </div>
            <span className="text-[10px] font-semibold uppercase tracking-wider text-slate-400 bg-slate-100 dark:bg-slate-800 px-2.5 py-1 rounded-full">
              Live Data
            </span>
          </div>

          <RiskDistributionPie data={data.risk_pie_chart} />
        </div>

        {/* Model Comparison Bar Chart */}
        <div className="lg:col-span-7 bg-white dark:bg-slate-900 rounded-2xl p-6 border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                Algorithm Performance Comparison
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Random Forest vs Gradient Boosting across test holdouts
              </p>
            </div>
            <Link
              to="/evaluation"
              className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline flex items-center gap-1"
            >
              <span>Full Details</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          <ModelComparisonBar data={data.model_comparison_bar_chart} />
        </div>
      </div>

      {/* Bottom Grid: Recent Predictions & Key Factor Importances */}
      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Recent Prediction Stream */}
        <div className="lg:col-span-7 bg-white dark:bg-slate-900 rounded-2xl p-6 border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                Recent Applicant Evaluations
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Latest predictions recorded by the inference engine
              </p>
            </div>
            <Link
              to="/history"
              className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline flex items-center gap-1"
            >
              <span>View All</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          {data.recent_predictions.length === 0 ? (
            <div className="p-8 text-center border border-dashed border-slate-200 dark:border-slate-800 rounded-xl space-y-3">
              <p className="text-xs text-slate-400">No applicant predictions yet.</p>
              <Link
                to="/predict"
                className="inline-flex items-center gap-1.5 px-3 py-1.5 rounded-lg bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-400 text-xs font-semibold"
              >
                <span>Run First Prediction</span>
                <ArrowRight className="w-3 h-3" />
              </Link>
            </div>
          ) : (
            <div className="divide-y divide-slate-100 dark:divide-slate-800 overflow-hidden">
              {data.recent_predictions.map((p) => (
                <div key={p.id} className="py-3 flex items-center justify-between gap-4">
                  <div className="space-y-0.5">
                    <div className="flex items-center gap-2">
                      <span className="font-bold text-xs text-slate-800 dark:text-slate-100">
                        {p.applicant_name}
                      </span>
                      <span className="font-mono text-[11px] text-slate-400">
                        ({p.reference_id})
                      </span>
                    </div>
                    <p className="text-[11px] text-slate-500 line-clamp-1">
                      Model: {p.model_name} &bull; {p.created_at}
                    </p>
                  </div>

                  <div className="flex items-center gap-3 shrink-0">
                    <RiskBadge risk={p.predicted_class} size="sm" />
                    <span className="text-xs font-bold text-slate-700 dark:text-slate-300 w-12 text-right">
                      {p.confidence}%
                    </span>
                  </div>
                </div>
              ))}
            </div>
          )}
        </div>

        {/* Top Influencing Features */}
        <div className="lg:col-span-5 bg-white dark:bg-slate-900 rounded-2xl p-6 border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <div>
              <h2 className="text-sm font-bold text-slate-900 dark:text-white">
                Leading Credit Risk Predictors
              </h2>
              <p className="text-xs text-slate-500 dark:text-slate-400">
                Top feature importances from best-performing model
              </p>
            </div>
            <Link
              to="/feature-importance"
              className="text-xs font-semibold text-blue-600 dark:text-blue-400 hover:underline flex items-center gap-1"
            >
              <span>Explore</span>
              <ArrowRight className="w-3.5 h-3.5" />
            </Link>
          </div>

          <FeatureImportanceBar features={data.top_features_aggregate} maxItems={5} />
        </div>
      </div>
    </div>
  );
}
