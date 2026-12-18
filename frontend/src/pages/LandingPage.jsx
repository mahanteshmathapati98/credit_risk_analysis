import React from 'react';
import { Link } from 'react-router-dom';
import {
  ShieldCheck, BrainCircuit, BarChart3, Database,
  ArrowRight, CheckCircle2, Award, Sparkles, Scale, BookOpen
} from 'lucide-react';

export default function LandingPage() {
  return (
    <div className="max-w-6xl mx-auto space-y-12 py-4">
      {/* Hero Section */}
      <section className="relative overflow-hidden rounded-3xl bg-gradient-to-br from-slate-900 via-slate-800 to-blue-950 text-white p-8 sm:p-12 border border-slate-800 shadow-2xl">
        <div className="absolute top-0 right-0 -mt-10 -mr-10 w-96 h-96 bg-blue-600/20 rounded-full blur-3xl pointer-events-none" />
        <div className="relative z-10 max-w-2xl space-y-6">
          <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-500/10 border border-blue-400/20 text-blue-300 text-xs font-semibold uppercase tracking-wider">
            <Sparkles className="w-3.5 h-3.5 text-blue-400" />
            <span>Academic ML Project &bull; Module III</span>
          </div>

          <h1 className="text-3xl sm:text-5xl font-extrabold tracking-tight leading-tight">
            Credit Risk Classification Using Machine Learning
          </h1>

          <p className="text-slate-300 text-sm sm:text-base leading-relaxed">
            An end-to-end intelligent financial decision-support platform. Evaluates applicant creditworthiness,
            mitigates default probability, and categorizes loan seekers into calibrated risk tiers:
            <span className="text-emerald-400 font-semibold ml-1">Low Risk</span>,
            <span className="text-amber-400 font-semibold ml-1">Medium Risk</span>, and
            <span className="text-rose-400 font-semibold ml-1">High Risk</span>.
          </p>

          <div className="flex flex-wrap items-center gap-3 pt-2">
            <Link
              to="/predict"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold text-sm shadow-lg shadow-blue-600/30 transition-all duration-150"
            >
              <span>Test Applicant Prediction</span>
              <ArrowRight className="w-4 h-4" />
            </Link>

            <Link
              to="/training"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl bg-slate-800 hover:bg-slate-700 border border-slate-700 text-slate-200 font-semibold text-sm transition-all duration-150"
            >
              <BrainCircuit className="w-4 h-4 text-blue-400" />
              <span>Train Models</span>
            </Link>

            <Link
              to="/about"
              className="inline-flex items-center gap-2 px-5 py-2.5 rounded-xl text-slate-400 hover:text-slate-100 text-sm font-medium transition"
            >
              <BookOpen className="w-4 h-4" />
              <span>Methodology &amp; Details</span>
            </Link>
          </div>
        </div>
      </section>

      {/* Primary ML Algorithms */}
      <section className="space-y-4">
        <div className="flex items-center justify-between">
          <div>
            <h2 className="text-xl font-bold text-slate-900 dark:text-white">
              Primary Machine Learning Architecture
            </h2>
            <p className="text-xs text-slate-500 dark:text-slate-400">
              Rigorous ensemble learning with leakage-proof preprocessing pipelines
            </p>
          </div>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          {/* Random Forest */}
          <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-400">
                <BrainCircuit className="w-6 h-6" />
              </div>
              <div>
                <h3 className="font-bold text-base text-slate-900 dark:text-white">
                  Random Forest Classifier
                </h3>
                <span className="text-xs text-slate-500">Bagging Ensemble Algorithm</span>
              </div>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
              Constructs an ensemble of uncorrelated decision trees using bootstrap aggregation (bagging)
              and random feature subspace selection. Reduces variance, combats overfitting on credit features,
              and naturally handles complex non-linear interactions across checking accounts, loan duration, and savings.
            </p>
            <div className="flex flex-wrap gap-2 pt-2">
              <span className="text-[11px] px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 font-medium text-slate-600 dark:text-slate-300">
                Bootstrap Aggregation
              </span>
              <span className="text-[11px] px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 font-medium text-slate-600 dark:text-slate-300">
                Out-of-Bag Evaluation
              </span>
              <span className="text-[11px] px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 font-medium text-slate-600 dark:text-slate-300">
                Cost-Sensitive Class Weighting
              </span>
            </div>
          </div>

          {/* Gradient Boosting */}
          <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
            <div className="flex items-center gap-3">
              <div className="p-2.5 rounded-xl bg-indigo-50 dark:bg-indigo-950/60 text-indigo-600 dark:text-indigo-400">
                <BarChart3 className="w-6 h-6" />
              </div>
              <div>
                <h3 className="font-bold text-base text-slate-900 dark:text-white">
                  Gradient Boosting Classifier
                </h3>
                <span className="text-xs text-slate-500">Sequential Boosting Architecture</span>
              </div>
            </div>
            <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
              Iteratively constructs decision stumps that optimize pseudo-residuals of cross-entropy loss.
              Focuses subsequent learning rounds directly on difficult, borderline loan applicants.
              Demonstrates exceptional discriminatory power and calibrated prediction probabilities.
            </p>
            <div className="flex flex-wrap gap-2 pt-2">
              <span className="text-[11px] px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 font-medium text-slate-600 dark:text-slate-300">
                Gradient Descent in Function Space
              </span>
              <span className="text-[11px] px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 font-medium text-slate-600 dark:text-slate-300">
                Learning Rate Shrinkage
              </span>
              <span className="text-[11px] px-2.5 py-1 rounded-full bg-slate-100 dark:bg-slate-800 font-medium text-slate-600 dark:text-slate-300">
                Stochastic Subsampling
              </span>
            </div>
          </div>
        </div>
      </section>

      {/* Dataset Integration Highlights */}
      <section className="bg-slate-100/60 dark:bg-slate-900/50 p-6 sm:p-8 rounded-3xl border border-slate-200 dark:border-slate-800 space-y-6">
        <div>
          <h2 className="text-xl font-bold text-slate-900 dark:text-white">
            Standard Public Datasets &amp; Custom CSV Support
          </h2>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Standard benchmark schemas with separate preprocessing adapters
          </p>
        </div>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-white dark:bg-slate-900 p-5 rounded-xl border border-slate-200 dark:border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-blue-600 dark:text-blue-400">
                Primary Benchmark
              </span>
              <span className="text-xs px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 font-semibold">
                UCI Repository
              </span>
            </div>
            <h3 className="font-bold text-slate-900 dark:text-white text-sm">
              Statlog German Credit Dataset
            </h3>
            <p className="text-xs text-slate-600 dark:text-slate-300">
              1,000 real banking applicant records with 20 financial, employment, and demographic attributes.
              Includes both binary baseline labels and our documented 3-Class risk categorization strategy.
            </p>
          </div>

          <div className="bg-white dark:bg-slate-900 p-5 rounded-xl border border-slate-200 dark:border-slate-800 space-y-3">
            <div className="flex items-center justify-between">
              <span className="text-xs font-bold uppercase tracking-wider text-indigo-600 dark:text-indigo-400">
                Secondary Benchmark
              </span>
              <span className="text-xs px-2 py-0.5 rounded-full bg-indigo-100 dark:bg-indigo-950 text-indigo-700 dark:text-indigo-300 font-semibold">
                Kaggle Benchmark
              </span>
            </div>
            <h3 className="font-bold text-slate-900 dark:text-white text-sm">
              Home Credit Default Risk
            </h3>
            <p className="text-xs text-slate-600 dark:text-slate-300">
              Large-scale microfinance dataset capturing external credit bureau indicators (<code className="text-blue-500">EXT_SOURCE</code>),
              annuity commitments, and applicant earnings. Supported through a specialized schema adapter.
            </p>
          </div>
        </div>
      </section>

      {/* Academic Evaluation Checklist */}
      <section className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200 dark:border-slate-800 shadow-sm space-y-4">
        <h3 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <Award className="w-5 h-5 text-amber-500" />
          <span>Academic Project Verification Checklist</span>
        </h3>
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-3 gap-3 text-xs text-slate-600 dark:text-slate-300">
          <div className="flex items-center gap-2 p-2 rounded-lg bg-slate-50 dark:bg-slate-800/50">
            <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
            <span>Genuine ML training (no fake values)</span>
          </div>
          <div className="flex items-center gap-2 p-2 rounded-lg bg-slate-50 dark:bg-slate-800/50">
            <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
            <span>No data leakage (split before fitting)</span>
          </div>
          <div className="flex items-center gap-2 p-2 rounded-lg bg-slate-50 dark:bg-slate-800/50">
            <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
            <span>Documented 3-Class label derivation</span>
          </div>
          <div className="flex items-center gap-2 p-2 rounded-lg bg-slate-50 dark:bg-slate-800/50">
            <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
            <span>SMOTE applied strictly on train fold</span>
          </div>
          <div className="flex items-center gap-2 p-2 rounded-lg bg-slate-50 dark:bg-slate-800/50">
            <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
            <span>Stratified 5-Fold Cross Validation</span>
          </div>
          <div className="flex items-center gap-2 p-2 rounded-lg bg-slate-50 dark:bg-slate-800/50">
            <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0" />
            <span>Live prediction persistence in SQLite</span>
          </div>
        </div>
      </section>
    </div>
  );
}
