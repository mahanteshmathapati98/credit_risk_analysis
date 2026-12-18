import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  UserCheck, Send, Sparkles, AlertCircle, ShieldCheck,
  TrendingDown, TrendingUp, History, RefreshCw, CheckCircle2
} from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../components/Toast';
import RiskBadge from '../components/RiskBadge';

export default function PredictionPage() {
  const navigate = useNavigate();
  const { addToast } = useToast();

  const [models, setModels] = useState([]);
  const [selectedModelId, setSelectedModelId] = useState(null);
  const [modelSchema, setModelSchema] = useState(null);
  const [applicantName, setApplicantName] = useState('Alex Mercer');
  const [formData, setFormData] = useState({});
  const [validationErrors, setValidationErrors] = useState({});

  const [loading, setLoading] = useState(true);
  const [predicting, setPredicting] = useState(false);
  const [predictionResult, setPredictionResult] = useState(null);

  useEffect(() => {
    const fetchModels = async () => {
      try {
        setLoading(true);
        const list = await api.getModels();
        setModels(list);
        if (list.length > 0) {
          setSelectedModelId(list[0].id);
        }
      } catch (err) {
        addToast(err.message || 'Failed to fetch models', 'error');
      } finally {
        setLoading(false);
      }
    };
    fetchModels();
  }, []);

  useEffect(() => {
    if (!selectedModelId) return;

    const loadSchema = async () => {
      try {
        const schema = await api.getModelSchema(selectedModelId);
        setModelSchema(schema);

        // Prepopulate default form data based on schema
        const initialForm = {};
        schema.features.forEach((feat) => {
          initialForm[feat.name] = feat.default_value;
        });
        setFormData(initialForm);
        setPredictionResult(null);
        setValidationErrors({});
      } catch (err) {
        addToast(err.message || 'Failed to load model schema', 'error');
      }
    };
    loadSchema();
  }, [selectedModelId]);

  const handleInputChange = (fieldName, value) => {
    setFormData((prev) => ({ ...prev, [fieldName]: value }));
    if (validationErrors[fieldName]) {
      setValidationErrors((prev) => ({ ...prev, [fieldName]: null }));
    }
  };

  // Pre-fill sample profiles
  const applyPreset = (tier) => {
    if (!modelSchema) return;

    const newValues = { ...formData };

    if (tier === 'low') {
      setApplicantName('Dr. Elena Vance (Prime Borrower)');
      if ('checking_status' in newValues) newValues.checking_status = '>=200';
      if ('duration' in newValues) newValues.duration = 12;
      if ('credit_history' in newValues) newValues.credit_history = 'existing paid';
      if ('credit_amount' in newValues) newValues.credit_amount = 1200;
      if ('savings_status' in newValues) newValues.savings_status = '>=1000';
      if ('employment' in newValues) newValues.employment = '>=7';
      if ('installment_commitment' in newValues) newValues.installment_commitment = 1;
      if ('housing' in newValues) newValues.housing = 'own';
      if ('age' in newValues) newValues.age = 45;
      if ('EXT_SOURCE_2' in newValues) newValues.EXT_SOURCE_2 = 0.78;
      if ('AMT_CREDIT' in newValues) newValues.AMT_CREDIT = 150000;
      if ('AMT_INCOME_TOTAL' in newValues) newValues.AMT_INCOME_TOTAL = 95000;
    } else if (tier === 'medium') {
      setApplicantName('Marcus Chen (Moderate Exposure)');
      if ('checking_status' in newValues) newValues.checking_status = '0<=X<200';
      if ('duration' in newValues) newValues.duration = 24;
      if ('credit_history' in newValues) newValues.credit_history = 'existing paid';
      if ('credit_amount' in newValues) newValues.credit_amount = 4500;
      if ('savings_status' in newValues) newValues.savings_status = '100<=X<500';
      if ('employment' in newValues) newValues.employment = '1<=X<4';
      if ('installment_commitment' in newValues) newValues.installment_commitment = 3;
      if ('housing' in newValues) newValues.housing = 'rent';
      if ('age' in newValues) newValues.age = 29;
      if ('EXT_SOURCE_2' in newValues) newValues.EXT_SOURCE_2 = 0.42;
      if ('AMT_CREDIT' in newValues) newValues.AMT_CREDIT = 420000;
      if ('AMT_INCOME_TOTAL' in newValues) newValues.AMT_INCOME_TOTAL = 60000;
    } else if (tier === 'high') {
      setApplicantName('Jordan Hayes (High Default Risk)');
      if ('checking_status' in newValues) newValues.checking_status = '<0';
      if ('duration' in newValues) newValues.duration = 48;
      if ('credit_history' in newValues) newValues.credit_history = 'critical/other existing credit';
      if ('credit_amount' in newValues) newValues.credit_amount = 9500;
      if ('savings_status' in newValues) newValues.savings_status = '<100';
      if ('employment' in newValues) newValues.employment = '<1';
      if ('installment_commitment' in newValues) newValues.installment_commitment = 4;
      if ('housing' in newValues) newValues.housing = 'for free';
      if ('age' in newValues) newValues.age = 22;
      if ('EXT_SOURCE_2' in newValues) newValues.EXT_SOURCE_2 = 0.18;
      if ('AMT_CREDIT' in newValues) newValues.AMT_CREDIT = 750000;
      if ('AMT_INCOME_TOTAL' in newValues) newValues.AMT_INCOME_TOTAL = 32000;
    }

    setFormData(newValues);
    addToast(`Applied "${tier.toUpperCase()} RISK" demonstration profile.`, 'info');
  };

  const validate = () => {
    const errors = {};
    if (!applicantName.trim()) {
      errors.applicantName = 'Applicant name is required';
    }

    modelSchema?.features.forEach((feat) => {
      const val = formData[feat.name];
      if (val === undefined || val === null || val === '') {
        errors[feat.name] = `${feat.label} is required`;
      } else if (feat.data_type === 'numeric' && isNaN(Number(val))) {
        errors[feat.name] = 'Must be a valid number';
      }
    });

    setValidationErrors(errors);
    return Object.keys(errors).length === 0;
  };

  const handleSubmit = async (e) => {
    e.preventDefault();

    if (!validate()) {
      addToast('Please complete all required applicant fields correctly.', 'error');
      return;
    }

    try {
      setPredicting(true);
      const res = await api.predict({
        model_id: selectedModelId,
        applicant_name: applicantName.trim(),
        features: formData,
      });

      setPredictionResult(res);
      addToast(`Classification: ${res.predicted_class} (${Math.round(res.confidence * 100)}% confidence)`, 'success');
    } catch (err) {
      addToast(err.message || 'Prediction failed', 'error');
    } finally {
      setPredicting(false);
    }
  };

  if (loading) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[50vh] gap-3">
        <RefreshCw className="w-8 h-8 text-blue-600 animate-spin" />
        <p className="text-sm font-medium text-slate-500">Preparing applicant inference engine...</p>
      </div>
    );
  }

  if (models.length === 0) {
    return (
      <div className="max-w-md mx-auto my-12 p-8 text-center bg-white dark:bg-slate-900 rounded-2xl border border-slate-200 dark:border-slate-800 space-y-4">
        <div className="w-12 h-12 rounded-2xl bg-amber-50 dark:bg-amber-950 text-amber-600 dark:text-amber-400 mx-auto flex items-center justify-center">
          <AlertCircle className="w-6 h-6" />
        </div>
        <h3 className="font-bold text-slate-900 dark:text-white">No Trained Models Available</h3>
        <p className="text-xs text-slate-500">
          Train a Random Forest or Gradient Boosting model first to activate real-time applicant risk prediction.
        </p>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Header & Model Selector */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200/80 dark:border-slate-800">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Credit Risk Applicant Prediction
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Real-time inference engine evaluating applicant financial profile, default probability, and risk factors
          </p>
        </div>

        <div className="flex items-center gap-2">
          <span className="text-xs text-slate-500">Active Model:</span>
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
      </div>

      {/* Preset Buttons for Instant Demo Evaluation */}
      <div className="flex flex-wrap items-center justify-between gap-3 p-4 rounded-2xl bg-blue-50/70 dark:bg-blue-950/30 border border-blue-200 dark:border-blue-900/60">
        <div className="flex items-center gap-2 text-xs font-semibold text-blue-900 dark:text-blue-200">
          <Sparkles className="w-4 h-4 text-blue-600" />
          <span>Quick Evaluation Demo Presets:</span>
        </div>
        <div className="flex flex-wrap items-center gap-2">
          <button
            type="button"
            onClick={() => applyPreset('low')}
            className="px-3 py-1 rounded-lg bg-emerald-100 hover:bg-emerald-200 dark:bg-emerald-950 dark:hover:bg-emerald-900 text-emerald-800 dark:text-emerald-300 text-xs font-bold transition"
          >
            Demo Low Risk
          </button>
          <button
            type="button"
            onClick={() => applyPreset('medium')}
            className="px-3 py-1 rounded-lg bg-amber-100 hover:bg-amber-200 dark:bg-amber-950 dark:hover:bg-amber-900 text-amber-800 dark:text-amber-300 text-xs font-bold transition"
          >
            Demo Medium Risk
          </button>
          <button
            type="button"
            onClick={() => applyPreset('high')}
            className="px-3 py-1 rounded-lg bg-rose-100 hover:bg-rose-200 dark:bg-rose-950 dark:hover:bg-rose-900 text-rose-800 dark:text-rose-300 text-xs font-bold transition"
          >
            Demo High Risk
          </button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        {/* Applicant Input Form */}
        <div className="lg:col-span-7 bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-5">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <UserCheck className="w-4 h-4 text-blue-600" />
            <span>Applicant Dossier Form</span>
          </h2>

          <form onSubmit={handleSubmit} className="space-y-4 text-xs">
            {/* Applicant Name */}
            <div>
              <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Applicant Name / Reference Tag
              </label>
              <input
                type="text"
                value={applicantName}
                onChange={(e) => setApplicantName(e.target.value)}
                className={`w-full px-3 py-2 rounded-xl border bg-white dark:bg-slate-800 text-slate-900 dark:text-white ${
                  validationErrors.applicantName
                    ? 'border-rose-500'
                    : 'border-slate-300 dark:border-slate-700'
                }`}
                placeholder="Full applicant name"
              />
              {validationErrors.applicantName && (
                <span className="text-[10px] text-rose-500 mt-0.5 block">{validationErrors.applicantName}</span>
              )}
            </div>

            {/* Dynamic Features from Model Schema */}
            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3.5 max-h-[500px] overflow-y-auto pr-1">
              {modelSchema?.features.map((feat) => {
                const val = formData[feat.name] ?? '';
                const hasErr = validationErrors[feat.name];

                return (
                  <div key={feat.name}>
                    <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1 truncate" title={feat.label}>
                      {feat.label}
                    </label>

                    {feat.data_type === 'categorical' && feat.options && feat.options.length > 0 ? (
                      <select
                        value={val}
                        onChange={(e) => handleInputChange(feat.name, e.target.value)}
                        className={`w-full px-3 py-2 rounded-xl border bg-white dark:bg-slate-800 text-slate-900 dark:text-white ${
                          hasErr ? 'border-rose-500' : 'border-slate-300 dark:border-slate-700'
                        }`}
                      >
                        {feat.options.map((opt) => (
                          <option key={opt} value={opt}>
                            {opt}
                          </option>
                        ))}
                      </select>
                    ) : (
                      <input
                        type={feat.data_type === 'numeric' ? 'number' : 'text'}
                        step={feat.data_type === 'numeric' ? 'any' : undefined}
                        value={val}
                        onChange={(e) => handleInputChange(feat.name, e.target.value)}
                        className={`w-full px-3 py-2 rounded-xl border bg-white dark:bg-slate-800 text-slate-900 dark:text-white ${
                          hasErr ? 'border-rose-500' : 'border-slate-300 dark:border-slate-700'
                        }`}
                        placeholder={`Enter ${feat.label.toLowerCase()}`}
                      />
                    )}

                    {hasErr && (
                      <span className="text-[10px] text-rose-500 mt-0.5 block">{hasErr}</span>
                    )}
                  </div>
                );
              })}
            </div>

            <div className="pt-3 border-t border-slate-200 dark:border-slate-800 flex justify-end">
              <button
                type="submit"
                disabled={predicting}
                className="inline-flex items-center gap-2 px-6 py-2.5 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-bold text-xs shadow-md shadow-blue-600/30 transition disabled:opacity-50"
              >
                {predicting ? (
                  <>
                    <RefreshCw className="w-4 h-4 animate-spin" />
                    <span>Evaluating Risk...</span>
                  </>
                ) : (
                  <>
                    <Send className="w-4 h-4" />
                    <span>Run ML Risk Assessment</span>
                  </>
                )}
              </button>
            </div>
          </form>
        </div>

        {/* Prediction Results & Explanation Card */}
        <div className="lg:col-span-5 space-y-4">
          {predictionResult ? (
            <div className="bg-white dark:bg-slate-900 p-6 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-5 animate-in zoom-in-95 duration-200">
              <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-800">
                <span className="font-mono text-xs text-slate-500 font-bold">
                  {predictionResult.reference_id}
                </span>
                <span className="text-xs text-slate-400">
                  {new Date(predictionResult.created_at).toLocaleTimeString()}
                </span>
              </div>

              {/* Big Result Badge */}
              <div className="text-center py-4 space-y-2">
                <span className="text-xs font-semibold uppercase text-slate-400 tracking-wider">
                  Assessed Credit Risk Tier
                </span>
                <div className="flex justify-center">
                  <RiskBadge risk={predictionResult.predicted_class} size="lg" />
                </div>
                <p className="text-xs text-slate-500 mt-1">
                  Confidence Score: <strong className="text-slate-800 dark:text-slate-200">{Math.round(predictionResult.confidence * 100)}%</strong>
                </p>
              </div>

              {/* Probabilities Breakdown */}
              <div className="space-y-2 text-xs">
                <span className="font-semibold text-slate-700 dark:text-slate-300 block">
                  Probability Distribution:
                </span>
                <div className="space-y-1.5">
                  {Object.entries(predictionResult.probabilities || {}).map(([cls, prob]) => {
                    const pct = Math.round(prob * 100);
                    return (
                      <div key={cls} className="space-y-1">
                        <div className="flex justify-between text-[11px]">
                          <span className="text-slate-600 dark:text-slate-400">{cls}</span>
                          <span className="font-mono font-bold text-slate-800 dark:text-slate-200">{pct}%</span>
                        </div>
                        <div className="w-full h-1.5 rounded-full bg-slate-100 dark:bg-slate-800 overflow-hidden">
                          <div
                            className={`h-full rounded-full ${
                              cls.toLowerCase().includes('low')
                                ? 'bg-emerald-500'
                                : cls.toLowerCase().includes('medium')
                                ? 'bg-amber-500'
                                : 'bg-rose-500'
                            }`}
                            style={{ width: `${pct}%` }}
                          />
                        </div>
                      </div>
                    );
                  })}
                </div>
              </div>

              
{/* Key Factors Contribution */}
{predictionResult.key_factors &&
  predictionResult.key_factors.length > 0 && (
    <div className="space-y-2 text-xs pt-2 border-t border-slate-200 dark:border-slate-800">
      <span className="font-semibold text-slate-700 dark:text-slate-300 block">
        Top Influential Features:
      </span>

      <div className="space-y-1.5">
        {predictionResult.key_factors.map((f, i) => {
          const isRiskElevator = f.impact === 'increases_risk';

          const isRiskReducer =
            f.impact === 'reduces_risk' ||
            f.impact === 'lowers_risk';

          const impactLabel = isRiskElevator
            ? 'Elevates Risk'
            : isRiskReducer
            ? 'Lowers Risk'
            : 'Direction Not Assessed';

          const impactColor = isRiskElevator
            ? 'text-rose-500'
            : isRiskReducer
            ? 'text-emerald-500'
            : 'text-slate-500 dark:text-slate-400';

          return (
            <div
              key={i}
              className="flex items-center justify-between p-2 rounded-lg bg-slate-50 dark:bg-slate-800/60 text-[11px]"
            >
              <div className="flex items-center gap-2">
                {isRiskElevator ? (
                  <TrendingUp className="w-3.5 h-3.5 text-rose-500 shrink-0" />
                ) : isRiskReducer ? (
                  <TrendingDown className="w-3.5 h-3.5 text-emerald-500 shrink-0" />
                ) : (
                  <span className="w-3.5 h-3.5 text-slate-400 shrink-0 text-center">
                    —
                  </span>
                )}

                <span className="font-medium text-slate-700 dark:text-slate-300">
                  {f.label}: <strong>{String(f.value)}</strong>
                </span>
              </div>

              <span className={`font-semibold ${impactColor}`}>
                {impactLabel}
              </span>
            </div>
          );
        })}
      </div>
    </div>
  )}


              {/* History button */}
              <div className="pt-2">
                <button
                  type="button"
                  onClick={() => navigate('/history')}
                  className="w-full py-2 rounded-xl border border-slate-300 dark:border-slate-700 hover:bg-slate-50 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-300 font-semibold text-xs flex items-center justify-center gap-1.5 transition"
                >
                  <History className="w-3.5 h-3.5" />
                  <span>View in Prediction History</span>
                </button>
              </div>
            </div>
          ) : (
            <div className="bg-white dark:bg-slate-900 p-8 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm text-center space-y-3">
              <div className="w-12 h-12 rounded-2xl bg-blue-50 dark:bg-blue-950 text-blue-600 dark:text-blue-400 mx-auto flex items-center justify-center">
                <ShieldCheck className="w-6 h-6" />
              </div>
              <h3 className="font-bold text-slate-900 dark:text-white text-sm">
                Ready for Risk Assessment
              </h3>
              <p className="text-xs text-slate-500 leading-relaxed">
                Fill in applicant information or use one of the demo presets above, then click <strong>Run ML Risk Assessment</strong> to generate calibrated probabilities and explainable factor impacts.
              </p>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
