import React, { useState, useEffect } from 'react';
import { useNavigate } from 'react-router-dom';
import {
  Cpu, Sliders, CheckSquare, Square, Play, ShieldAlert,
  Sparkles, CheckCircle2, RefreshCw, BarChart2, Layers
} from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../components/Toast';

const IDENTIFIER_COLUMNS = new Set(['id', 'sk_id_curr', 'applicant_id', 'customer_id', 'record_id', 'row_id']);
const isIdentifierFeature = (column) => IDENTIFIER_COLUMNS.has(String(column).trim().toLowerCase());

export default function TrainingPage() {
  const navigate = useNavigate();
  const { addToast } = useToast();

  const [datasets, setDatasets] = useState([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState('');
  const [datasetDetail, setDatasetDetail] = useState(null);

  // Form State
  const [modelName, setModelName] = useState('');
  const [algorithm, setAlgorithm] = useState('Random Forest');
  const [targetColumn, setTargetColumn] = useState('');
  const [selectedFeatures, setSelectedFeatures] = useState([]);
  const [imbalanceStrategy, setImbalanceStrategy] = useState('none');
  const [testSize, setTestSize] = useState(0.2);
  const [randomState, setRandomState] = useState(42);

  // Hyperparameters
  const [nEstimators, setNEstimators] = useState(100);
  const [maxDepth, setMaxDepth] = useState(10);
  const [minSamplesSplit, setMinSamplesSplit] = useState(2);
  const [learningRate, setLearningRate] = useState(0.1);
  const [subsample, setSubsample] = useState(1.0);

  const [loading, setLoading] = useState(true);
  const [training, setTraining] = useState(false);
  const [trainProgress, setTrainProgress] = useState(0);
  const [trainStepText, setTrainStepText] = useState('');
  const [trainingResult, setTrainingResult] = useState(null);

  useEffect(() => {
    const loadDatasets = async () => {
      try {
        setLoading(true);
        const list = await api.getDatasets();
        setDatasets(list);
        if (list.length > 0) {
          setSelectedDatasetId(list[0].id);
        }
      } catch (err) {
        addToast(err.message || 'Failed to load datasets', 'error');
      } finally {
        setLoading(false);
      }
    };
    loadDatasets();
  }, []);

  useEffect(() => {
    if (!selectedDatasetId) return;

    const loadDetail = async () => {
      try {
        const detail = await api.getDataset(selectedDatasetId);
        setDatasetDetail(detail);
        setTargetColumn(detail.target_column || '');

        // Select all features except target column initially
        const columns = Object.keys(detail.columns_metadata || {});
        const features = columns.filter((c) => c !== detail.target_column && !isIdentifierFeature(c));
        setSelectedFeatures(features);

        // Prepopulate model name
        setModelName(`${algorithm} - ${detail.name}`);
      } catch (err) {
        addToast(err.message || 'Failed to inspect dataset schema', 'error');
      }
    };
    loadDetail();
  }, [selectedDatasetId, algorithm]);

  const handleSelectAllFeatures = () => {
    if (!datasetDetail) return;
    const columns = Object.keys(datasetDetail.columns_metadata || {});
    setSelectedFeatures(columns.filter((c) => c !== targetColumn && !isIdentifierFeature(c)));
  };

  const handleDeselectAllFeatures = () => {
    setSelectedFeatures([]);
  };

const toggleFeature = (col) => {
  if (col === targetColumn) return;

  if (selectedFeatures.includes(col)) {
    setSelectedFeatures(selectedFeatures.filter((f) => f !== col));
  } else {
    setSelectedFeatures([...selectedFeatures, col]);
  }
};

  const handleStartTraining = async (e) => {
    e.preventDefault();

    if (!selectedDatasetId) {
      addToast('Please select a dataset', 'error');
      return;
    }
    if (!targetColumn) {
      addToast('Please specify a target column', 'error');
      return;
    }
    if (selectedFeatures.length === 0) {
      addToast('At least one feature must be selected', 'error');
      return;
    }

    try {
      setTraining(true);
      setTrainProgress(15);
      setTrainStepText('Partitioning stratified holdout split (preventing data leakage)...');

      const payload = {
        name: modelName.trim() || `${algorithm} Model`,
        algorithm,
        dataset_id: Number(selectedDatasetId),
        target_column: targetColumn,
        feature_columns: selectedFeatures.filter(
          (feature) => feature !== targetColumn
        ),
        imbalance_strategy: imbalanceStrategy,
        test_size: Number(testSize),
        random_state: Number(randomState),
        hyperparameters: {
          n_estimators: Number(nEstimators),
          max_depth: maxDepth ? Number(maxDepth) : null,
          min_samples_split: Number(minSamplesSplit),
          learning_rate: algorithm === 'Gradient Boosting' ? Number(learningRate) : undefined,
          subsample: algorithm === 'Gradient Boosting' ? Number(subsample) : undefined,
        },
      };

      // Progress animation simulation while server trains
      setTimeout(() => {
        setTrainProgress(45);
        setTrainStepText(
          imbalanceStrategy === 'smote'
            ? 'Applying SMOTE oversampling strictly to training fold...'
            : 'Encoding categorical features and scaling numeric variables...'
        );
      }, 500);

      setTimeout(() => {
        setTrainProgress(75);
        setTrainStepText(`Fitting ${algorithm} ensemble trees and computing cross-validation...`);
      }, 1200);

      const res = await api.trainModel(payload);

      setTrainProgress(100);
      setTrainStepText('Model evaluated and serialized to disk successfully!');
      setTrainingResult(res);
      addToast(res.message, 'success');
    } catch (err) {
      addToast(err.message || 'Model training failed', 'error');
    } finally {
      setTraining(false);
    }
  };

  return (
    <div className="max-w-5xl mx-auto space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200/80 dark:border-slate-800">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Model Training Studio
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Configure Random Forest or Gradient Boosting classifiers with stratified validation and class-balancing
          </p>
        </div>
      </div>

      <form onSubmit={handleStartTraining} className="space-y-6">
        {/* Step 1: Model & Dataset Selection */}
        <div className="bg-white dark:bg-slate-900 rounded-2xl p-6 border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <span className="w-5 h-5 rounded-full bg-blue-600 text-white flex items-center justify-center text-xs">1</span>
            <span>Algorithm &amp; Dataset Selection</span>
          </h2>

          <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 text-xs">
            {/* Algorithm Radio Options */}
            <div>
              <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-2">
                Classification Algorithm
              </label>
              <div className="grid grid-cols-2 gap-2">
                {['Random Forest', 'Gradient Boosting'].map((algo) => (
                  <button
                    type="button"
                    key={algo}
                    onClick={() => setAlgorithm(algo)}
                    className={`p-3 rounded-xl border text-left transition font-semibold ${
                      algorithm === algo
                        ? 'border-blue-600 bg-blue-50/70 dark:bg-blue-950/40 text-blue-700 dark:text-blue-300 ring-2 ring-blue-500/20'
                        : 'border-slate-200 dark:border-slate-700 text-slate-600 dark:text-slate-300 hover:bg-slate-50 dark:hover:bg-slate-800'
                    }`}
                  >
                    <div className="flex items-center gap-2">
                      <Cpu className="w-4 h-4 text-blue-500 shrink-0" />
                      <span>{algo}</span>
                    </div>
                  </button>
                ))}
              </div>
            </div>

            {/* Select Dataset */}
            <div>
              <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-2">
                Source Training Dataset
              </label>
              <select
                value={selectedDatasetId}
                onChange={(e) => setSelectedDatasetId(e.target.value)}
                className="w-full px-3 py-2.5 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white"
              >
                {datasets.map((d) => (
                  <option key={d.id} value={d.id}>
                    {d.name} ({d.row_count} rows, {d.dataset_type})
                  </option>
                ))}
              </select>
            </div>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1 text-xs">
              Model Identifier Name
            </label>
            <input
              type="text"
              value={modelName}
              onChange={(e) => setModelName(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white text-xs"
              placeholder="e.g. Random Forest - Production V1"
            />
          </div>
        </div>

        {/* Step 2: Target & Features Subspace Selection */}
        <div className="bg-white dark:bg-slate-900 rounded-2xl p-6 border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
          <div className="flex items-center justify-between">
            <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
              <span className="w-5 h-5 rounded-full bg-blue-600 text-white flex items-center justify-center text-xs">2</span>
              <span>Feature Selection &amp; Target Column</span>
            </h2>
            <div className="flex items-center gap-2 text-xs">
              <button
                type="button"
                onClick={handleSelectAllFeatures}
                className="text-blue-600 dark:text-blue-400 hover:underline font-semibold"
              >
                Select All
              </button>
              <span className="text-slate-300">|</span>
              <button
                type="button"
                onClick={handleDeselectAllFeatures}
                className="text-slate-500 hover:underline"
              >
                Deselect All
              </button>
            </div>
          </div>

          <div className="text-xs">
            <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Target Column (Prediction Ground Truth)
            </label>
            <input
              type="text"
              readOnly
              value={targetColumn}
              className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-800/50 text-slate-700 dark:text-slate-300 font-mono font-bold"
            />
          </div>

          <div>
            <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-2 text-xs">
              Predictor Features ({selectedFeatures.length} selected):
            </label>
            <p className="text-[10px] text-slate-500 mb-2">
              Identifier columns (such as SK_ID_CURR) are excluded automatically because they identify records rather than describe credit risk.
            </p>
            <div className="grid grid-cols-2 sm:grid-cols-3 md:grid-cols-4 gap-2 max-h-56 overflow-y-auto p-3 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-50/50 dark:bg-slate-950/40 text-xs">
              {datasetDetail &&
                Object.keys(datasetDetail.columns_metadata || {}).map((col) => {
                  if (col === targetColumn || isIdentifierFeature(col)) return null;
                  const isChecked = selectedFeatures.includes(col);
                  const isNum = datasetDetail.columns_metadata[col]?.data_type === 'numeric';

                  return (
                    <button
                      type="button"
                      key={col}
                      onClick={() => toggleFeature(col)}
                      className={`flex items-center gap-2 p-2 rounded-lg border text-left transition ${
                        isChecked
                          ? 'border-blue-400 bg-blue-50/80 dark:bg-blue-950/60 text-blue-900 dark:text-blue-200'
                          : 'border-slate-200 dark:border-slate-800 bg-white dark:bg-slate-900 text-slate-600 dark:text-slate-400'
                      }`}
                    >
                      {isChecked ? (
                        <CheckSquare className="w-3.5 h-3.5 text-blue-600 shrink-0" />
                      ) : (
                        <Square className="w-3.5 h-3.5 text-slate-400 shrink-0" />
                      )}
                      <span className="truncate">{col}</span>
                      <span className="text-[10px] text-slate-400 ml-auto font-mono">
                        {isNum ? 'num' : 'cat'}
                      </span>
                    </button>
                  );
                })}
            </div>
          </div>
        </div>

        {/* Step 3: Imbalance Handling & Validation Parameters */}
        <div className="bg-white dark:bg-slate-900 rounded-2xl p-6 border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <span className="w-5 h-5 rounded-full bg-blue-600 text-white flex items-center justify-center text-xs">3</span>
            <span>Class Imbalance Strategy &amp; Validation</span>
          </h2>

          <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Class Imbalance Mitigation
              </label>
              <select
                value={imbalanceStrategy}
                onChange={(e) => setImbalanceStrategy(e.target.value)}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white"
              >
                <option value="none">None (Standard Training)</option>
                <option value="class_weight">Class Weights (Cost-Sensitive Balancing)</option>
                <option value="smote">SMOTE Oversampling (Train-fold Only)</option>
              </select>
              <p className="text-[10px] text-slate-500 mt-1">
                Oversampling is applied only to training splits. Mixed data uses SMOTENC before one-hot encoding.
              </p>
            </div>

            <div>
              <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Test Holdout Split ({Math.round(testSize * 100)}%)
              </label>
              <input
                type="range"
                min="0.1"
                max="0.4"
                step="0.05"
                value={testSize}
                onChange={(e) => setTestSize(parseFloat(e.target.value))}
                className="w-full accent-blue-600 mt-2"
              />
              <div className="flex justify-between text-[10px] text-slate-400">
                <span>10% (Holdout)</span>
                <span>20% (Default)</span>
                <span>40% (Strict)</span>
              </div>
            </div>

            <div>
              <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                Random State Seed
              </label>
              <input
                type="number"
                value={randomState}
                onChange={(e) => setRandomState(parseInt(e.target.value) || 42)}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white"
              />
              <span className="text-[10px] text-slate-500">Ensures mathematical reproducibility.</span>
            </div>
          </div>
        </div>

        {/* Step 4: Hyperparameters */}
        <div className="bg-white dark:bg-slate-900 rounded-2xl p-6 border border-slate-200/80 dark:border-slate-800 shadow-sm space-y-4">
          <h2 className="text-sm font-bold text-slate-900 dark:text-white flex items-center gap-2">
            <span className="w-5 h-5 rounded-full bg-blue-600 text-white flex items-center justify-center text-xs">4</span>
            <span>Hyperparameter Tuning</span>
          </h2>

          <div className="grid grid-cols-2 sm:grid-cols-4 gap-4 text-xs">
            <div>
              <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                n_estimators
              </label>
              <input
                type="number"
                min="10"
                max="500"
                value={nEstimators}
                onChange={(e) => setNEstimators(parseInt(e.target.value) || 100)}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                max_depth
              </label>
              <input
                type="number"
                min="1"
                max="30"
                value={maxDepth}
                onChange={(e) => setMaxDepth(parseInt(e.target.value) || 10)}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white"
              />
            </div>

            <div>
              <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                min_samples_split
              </label>
              <input
                type="number"
                min="2"
                max="20"
                value={minSamplesSplit}
                onChange={(e) => setMinSamplesSplit(parseInt(e.target.value) || 2)}
                className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white"
              />
            </div>

            {algorithm === 'Gradient Boosting' ? (
              <div>
                <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  learning_rate
                </label>
                <input
                  type="number"
                  step="0.01"
                  min="0.01"
                  max="1.0"
                  value={learningRate}
                  onChange={(e) => setLearningRate(parseFloat(e.target.value) || 0.1)}
                  className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white"
                />
              </div>
            ) : (
              <div>
                <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
                  criterion
                </label>
                <input
                  type="text"
                  readOnly
                  value="gini"
                  className="w-full px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-800 bg-slate-100 dark:bg-slate-800 text-slate-500 font-mono"
                />
              </div>
            )}
          </div>
        </div>

        {/* Training Progress / Result Area */}
        {training && (
          <div className="p-5 rounded-2xl bg-blue-50 dark:bg-blue-950/40 border border-blue-200 dark:border-blue-900 space-y-3 animate-in fade-in">
            <div className="flex items-center justify-between text-xs font-semibold text-blue-900 dark:text-blue-200">
              <span className="flex items-center gap-2">
                <RefreshCw className="w-4 h-4 animate-spin text-blue-600" />
                <span>{trainStepText}</span>
              </span>
              <span>{trainProgress}%</span>
            </div>
            <div className="w-full h-2 rounded-full bg-blue-200 dark:bg-blue-900 overflow-hidden">
              <div
                className="h-full bg-blue-600 rounded-full transition-all duration-300"
                style={{ width: `${trainProgress}%` }}
              />
            </div>
          </div>
        )}

        {trainingResult && (
          <div className="p-5 rounded-2xl bg-emerald-50 dark:bg-emerald-950/40 border border-emerald-200 dark:border-emerald-900 flex flex-col sm:flex-row items-center justify-between gap-4 animate-in fade-in">
            <div className="space-y-1">
              <div className="flex items-center gap-2 font-bold text-emerald-800 dark:text-emerald-200 text-sm">
                <CheckCircle2 className="w-5 h-5 text-emerald-600" />
                <span>Training Succeeded: {trainingResult.name}</span>
              </div>
              <p className="text-xs text-emerald-700 dark:text-emerald-300">
                Holdout Test Accuracy: <strong>{(trainingResult.accuracy * 100).toFixed(1)}%</strong> &bull;
                Macro F1: <strong>{(trainingResult.f1_macro * 100).toFixed(1)}%</strong>
              </p>
            </div>

            <div className="flex items-center gap-2">
              <button
                type="button"
                onClick={() => navigate('/evaluation')}
                className="px-4 py-2 bg-emerald-600 hover:bg-emerald-500 text-white rounded-xl text-xs font-semibold shadow transition"
              >
                Inspect Evaluation
              </button>
            </div>
          </div>
        )}

        {/* Start Training Button */}
        <div className="flex justify-end gap-3 pt-2">
          <button
            type="submit"
            disabled={training || selectedFeatures.length === 0}
            className="inline-flex items-center gap-2 px-6 py-3 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-bold text-sm shadow-lg shadow-blue-600/30 transition-all duration-150 disabled:opacity-50"
          >
            {training ? (
              <>
                <RefreshCw className="w-4 h-4 animate-spin" />
                <span>Training Pipeline Active...</span>
              </>
            ) : (
              <>
                <Play className="w-4 h-4 fill-white" />
                <span>Train {algorithm} Model</span>
              </>
            )}
          </button>
        </div>
      </form>
    </div>
  );
}
