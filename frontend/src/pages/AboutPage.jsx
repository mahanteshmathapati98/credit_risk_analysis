import React from 'react';
import {
  BookOpen, ShieldCheck, Cpu, Database, CheckCircle2,
  AlertTriangle, Code2, Layers, Scale, Sparkles
} from 'lucide-react';

export default function AboutPage() {
  return (
    <div className="max-w-4xl mx-auto space-y-10 py-2">
      {/* Title */}
      <div className="space-y-2 border-b border-slate-200/80 dark:border-slate-800 pb-4">
        <div className="inline-flex items-center gap-2 px-3 py-1 rounded-full bg-blue-50 dark:bg-blue-950/60 border border-blue-200 dark:border-blue-900 text-blue-700 dark:text-blue-300 text-xs font-semibold">
          <BookOpen className="w-3.5 h-3.5" />
          <span>Module III &bull; FinTech &amp; Machine Learning Documentation</span>
        </div>
        <h1 className="text-3xl font-extrabold text-slate-900 dark:text-white tracking-tight">
          Credit Risk Classification Project Architecture
        </h1>
        <p className="text-sm text-slate-500 dark:text-slate-400">
          Academic specification, methodology, algorithmic rationale, and architectural documentation.
        </p>
      </div>

      <section className="bg-amber-50/70 dark:bg-amber-950/30 p-4 rounded-xl border border-amber-200 dark:border-amber-900/60 text-xs text-amber-900 dark:text-amber-200 space-y-1">
        <h2 className="font-bold">Bundled dataset disclosure</h2>
        <p className="leading-relaxed">
          The two datasets currently bundled with this application are generated synthetic teaching samples (1,000 rows each). They are credit-data-like examples, not the original UCI German Credit or Kaggle Home Credit records. The three risk categories are project-defined labels derived by this application and are not original source classes.
        </p>
      </section>

      {/* 1. Problem Statement */}
      <section className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-3">
        <h2 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-blue-600" />
          <span>1. Problem Statement</span>
        </h2>
        <p className="text-xs text-slate-600 dark:text-slate-300 leading-relaxed">
          Credit risk assessment is the cornerstone of commercial and retail banking. Financial institutions face non-performing asset (NPA) losses
          when borrowers default on loan obligations. Traditional credit assessment mechanisms rely heavily on static scorecard heuristics,
          coarse cut-off thresholds, and manual human underwriter evaluations. These traditional methods struggle with high-dimensional nonlinear interactions,
          suffer from subjective cognitive bias, and fail to provide granular multi-tier risk calibration.
        </p>
      </section>

      {/* 2. Objectives */}
      <section className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-3">
        <h2 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-blue-600" />
          <span>2. Project Objectives</span>
        </h2>
        <ul className="grid grid-cols-1 sm:grid-cols-2 gap-2.5 text-xs text-slate-600 dark:text-slate-300">
          <li className="flex items-start gap-2 p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
            <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
            <span>Implement end-to-end multi-tier risk classification: Low Risk, Medium Risk, and High Risk.</span>
          </li>
          <li className="flex items-start gap-2 p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
            <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
            <span>Eliminate data leakage by strictly fitting scalers, encoders, and SMOTE only on training folds.</span>
          </li>
          <li className="flex items-start gap-2 p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
            <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
            <span>Train and benchmark Random Forest vs Gradient Boosting ensemble classifiers.</span>
          </li>
          <li className="flex items-start gap-2 p-2.5 rounded-xl bg-slate-50 dark:bg-slate-800/50">
            <CheckCircle2 className="w-4 h-4 text-emerald-500 shrink-0 mt-0.5" />
            <span>Surface model-derived feature importance and calibrated prediction probability outputs.</span>
          </li>
        </ul>
      </section>

      {/* 3. Existing vs Proposed System */}
      <section className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
        <h2 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-blue-600" />
          <span>3. Existing System vs Proposed Machine Learning System</span>
        </h2>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 text-xs">
          <div className="p-4 rounded-xl bg-rose-50/50 dark:bg-rose-950/20 border border-rose-200/80 dark:border-rose-900/40 space-y-2">
            <h3 className="font-bold text-rose-800 dark:text-rose-300">Existing Traditional Systems</h3>
            <ul className="space-y-1.5 text-slate-600 dark:text-slate-400">
              <li>&bull; Static point scorecards with rigid linear weights.</li>
              <li>&bull; Binary approve/reject threshold without intermediate buffer categorization.</li>
              <li>&bull; Vulnerable to severe class imbalance skew (e.g. 70:30 default rates).</li>
              <li>&bull; Manual underwriting review bottlenecks causing prolonged loan turnaround.</li>
            </ul>
          </div>

          <div className="p-4 rounded-xl bg-emerald-50/50 dark:bg-emerald-950/20 border border-emerald-200/80 dark:border-emerald-900/40 space-y-2">
            <h3 className="font-bold text-emerald-800 dark:text-emerald-300">Proposed Machine Learning System</h3>
            <ul className="space-y-1.5 text-slate-600 dark:text-slate-400">
              <li>&bull; Nonlinear ensemble decision-tree partitioning capturing cross-feature risks.</li>
              <li>&bull; Documented 3-class risk stratification supporting tiered interest-rate pricing.</li>
              <li>&bull; Active class imbalance mitigation via cost-sensitive weights &amp; training SMOTE.</li>
              <li>&bull; Sub-100ms real-time API automated decision support with full audit logging.</li>
            </ul>
          </div>
        </div>
      </section>

      {/* 4. Methodology & Pipeline */}
      <section className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
        <h2 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-blue-600" />
          <span>4. Machine Learning Implementation Pipeline</span>
        </h2>
        <div className="space-y-2.5 text-xs">
          {[
            { step: '1', title: 'Data Ingestion & Schema Inspection', desc: 'Auto-detection of numerical features, categorical attributes, missing rates, and candidate target columns.' },
            { step: '2', title: 'Stratified Train-Test Split', desc: 'Splitting holdout data (e.g. 80/20) preserving exact class label proportions before preprocessing to prevent leakage.' },
            { step: '3', title: 'Preprocessing Pipeline Fitting', desc: 'Numeric median imputation, categorical missing-value replacement, StandardScaler, and OneHotEncoder are fitted using training data only.' },
            { step: '4', title: 'Class Imbalance Mitigation', desc: 'Optional balanced class weights or training-only oversampling. Mixed datasets use SMOTENC before one-hot encoding; categorical-only data uses random oversampling.' },
            { step: '5', title: 'Model Training & Stratified CV', desc: 'Random Forest and Gradient Boosting are trained with configurable hyperparameters. Preprocessing and resampling are refitted inside each cross-validation training fold.' },
            { step: '6', title: 'Multi-Metric Holdout Evaluation', desc: 'Confusion Matrix calculation, per-class Precision/Recall/F1, and One-vs-Rest ROC-AUC computation.' },
            { step: '7', title: 'Model Serialization & REST Serving', desc: 'Complete pipeline bundle serialized via joblib and exposed through FastAPI endpoints for live scoring.' },
          ].map((item) => (
            <div key={item.step} className="flex items-start gap-3 p-3 rounded-xl bg-slate-50 dark:bg-slate-800/50">
              <span className="w-6 h-6 rounded-lg bg-blue-600 text-white font-bold flex items-center justify-center shrink-0 text-xs">
                {item.step}
              </span>
              <div>
                <h4 className="font-bold text-slate-900 dark:text-white">{item.title}</h4>
                <p className="text-slate-500 dark:text-slate-400 mt-0.5">{item.desc}</p>
              </div>
            </div>
          ))}
        </div>
      </section>

      {/* 5. Algorithms & Technology Stack */}
      <section className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
        <h2 className="text-base font-bold text-slate-900 dark:text-white flex items-center gap-2">
          <span className="w-2.5 h-2.5 rounded-full bg-blue-600" />
          <span>5. Technology Stack</span>
        </h2>
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-3 text-xs">
          <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
            <span className="font-bold text-blue-600 dark:text-blue-400 block">Frontend</span>
            <span className="text-slate-700 dark:text-slate-300 font-medium mt-1 block">React.js, Vite, Tailwind CSS</span>
          </div>
          <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
            <span className="font-bold text-indigo-600 dark:text-indigo-400 block">Backend</span>
            <span className="text-slate-700 dark:text-slate-300 font-medium mt-1 block">FastAPI, Python 3.13, Pydantic</span>
          </div>
          <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
            <span className="font-bold text-emerald-600 dark:text-emerald-400 block">Machine Learning</span>
            <span className="text-slate-700 dark:text-slate-300 font-medium mt-1 block">Scikit-learn, Imbalanced-learn</span>
          </div>
          <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
            <span className="font-bold text-purple-600 dark:text-purple-400 block">Database</span>
            <span className="text-slate-700 dark:text-slate-300 font-medium mt-1 block">SQLite, SQLAlchemy ORM</span>
          </div>
        </div>
      </section>

      {/* 6. Legal & Academic Disclaimer */}
      <section className="bg-amber-50/70 dark:bg-amber-950/30 p-6 rounded-2xl border border-amber-200 dark:border-amber-900/60 text-xs text-amber-900 dark:text-amber-200 space-y-2">
        <h3 className="font-bold text-sm flex items-center gap-2">
          <Scale className="w-4 h-4 text-amber-600" />
          <span>Academic Demonstration &amp; Ethical Notice</span>
        </h3>
        <p className="leading-relaxed text-amber-800 dark:text-amber-300">
          This software application was built strictly as an academic demonstration for collegiate evaluation of machine learning algorithms
          applied to financial technology. It is a decision-support demonstration tool and does <strong>not</strong> constitute an automated
          adverse action engine compliant with the Fair Credit Reporting Act (FCRA) or Equal Credit Opportunity Act (ECOA).
        </p>
      </section>
    </div>
  );
}
