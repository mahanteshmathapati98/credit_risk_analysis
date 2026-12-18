import React, { useEffect, useState } from 'react';
import {
  Database, UploadCloud, Eye, Sparkles, Filter, Trash2,
  CheckCircle2, AlertTriangle, RefreshCw, FileText, BarChart2, Check
} from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../components/Toast';
import Modal from '../components/Modal';

export default function DatasetsPage() {
  const { addToast } = useToast();
  const [datasets, setDatasets] = useState([]);
  const [selectedDatasetId, setSelectedDatasetId] = useState(null);
  const [datasetDetails, setDatasetDetails] = useState(null);
  const [previewData, setPreviewData] = useState(null);
  const [statisticsData, setStatisticsData] = useState(null);
  const [loading, setLoading] = useState(true);
  const [actionLoading, setActionLoading] = useState(false);

  // Upload modal state
  const [isUploadOpen, setIsUploadOpen] = useState(false);
  const [uploadFile, setUploadFile] = useState(null);
  const [uploadName, setUploadName] = useState('');
  const [uploadType, setUploadType] = useState('custom_csv');

  // Label Mapping modal state
  const [isMappingOpen, setIsMappingOpen] = useState(false);
  const [targetCol, setTargetCol] = useState('');
  const [mappingStrategy, setMappingStrategy] = useState('three_class');

  // Active tab in details view: 'preview', 'columns', 'statistics', 'cleaning'
  const [activeTab, setActiveTab] = useState('preview');

  const fetchDatasets = async () => {
    try {
      setLoading(true);
      const list = await api.getDatasets();
      setDatasets(list);
      if (list.length > 0 && !selectedDatasetId) {
        setSelectedDatasetId(list[0].id);
      }
    } catch (err) {
      addToast(err.message || 'Failed to fetch datasets', 'error');
    } finally {
      setLoading(false);
    }
  };

  const loadDatasetData = async (id) => {
    try {
      setActionLoading(true);
      const [detail, preview, stats] = await Promise.all([
        api.getDataset(id),
        api.previewDataset(id, 15),
        api.getDatasetStatistics(id),
      ]);
      setDatasetDetails(detail);
      setPreviewData(preview);
      setStatisticsData(stats);
      setTargetCol(detail.target_column || '');
    } catch (err) {
      addToast(err.message || 'Failed to load dataset details', 'error');
    } finally {
      setActionLoading(false);
    }
  };

  useEffect(() => {
    fetchDatasets();
  }, []);

  useEffect(() => {
    if (selectedDatasetId) {
      loadDatasetData(selectedDatasetId);
    }
  }, [selectedDatasetId]);

  const handleUploadSubmit = async (e) => {
    e.preventDefault();
    if (!uploadFile) {
      addToast('Please select a CSV file to upload', 'error');
      return;
    }

    try {
      setActionLoading(true);
      const formData = new FormData();
      formData.append('file', uploadFile);
      formData.append('name', uploadName.trim() || uploadFile.name);
      formData.append('dataset_type', uploadType);

      const res = await api.uploadDataset(formData);
      addToast(`Dataset "${res.name}" uploaded successfully!`, 'success');
      setIsUploadOpen(false);
      setUploadFile(null);
      setUploadName('');
      await fetchDatasets();
      setSelectedDatasetId(res.id);
    } catch (err) {
      addToast(err.message || 'Dataset upload failed', 'error');
    } finally {
      setActionLoading(false);
    }
  };


const handleCleanSubmit = async (handleMissing, removeDuplicates) => {
  if (!selectedDatasetId) return;

  try {
    setActionLoading(true);

    const res = await api.cleanDataset(selectedDatasetId, {
      handle_missing: handleMissing,
      remove_duplicates: removeDuplicates,
    });

    const targetNote = res.target_rows_removed
      ? ` ${res.target_rows_removed} rows without target labels were removed.`
      : '';

    addToast(
      `Cleaning complete: ${res.duplicates_removed} duplicates removed, ${res.missing_values_treated} missing values handled.${targetNote}`,
      'success'
    );

    // Refresh dataset cards with updated row counts
    await fetchDatasets();

    // Refresh selected dataset details, preview and statistics
    await loadDatasetData(selectedDatasetId);

  } catch (err) {
    addToast(err.message || 'Data cleaning failed', 'error');
  } finally {
    setActionLoading(false);
  }
};


  const handleMappingSubmit = async () => {
    if (!selectedDatasetId || !targetCol) {
      addToast('Please select a target column', 'error');
      return;
    }

    try {
      setActionLoading(true);
      const res = await api.mapDatasetLabels(selectedDatasetId, {
        target_column: targetCol,
        strategy: mappingStrategy,
      });
      addToast(
        `Target mapped successfully! Strategy: ${res.strategy}. Classes: ${Object.keys(res.class_distribution).join(', ')}`,
        'success'
      );
      setIsMappingOpen(false);
      await loadDatasetData(selectedDatasetId);
    } catch (err) {
      addToast(err.message || 'Target label mapping failed', 'error');
    } finally {
      setActionLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200/80 dark:border-slate-800">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Dataset Management &amp; Preprocessing
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Standard benchmarks, CSV file uploads, column detection, missing value treatment, and target label mapping
          </p>
        </div>

        <button
          onClick={() => setIsUploadOpen(true)}
          className="inline-flex items-center gap-2 px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold text-xs shadow-md shadow-blue-600/20 transition self-start sm:self-auto"
        >
          <UploadCloud className="w-4 h-4" />
          <span>Upload CSV Dataset</span>
        </button>
      </div>

      {/* Dataset Selection Cards */}
      <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
        {datasets.map((d) => {
          const isSelected = d.id === selectedDatasetId;

          return (
            <div
              key={d.id}
              onClick={() => setSelectedDatasetId(d.id)}
              className={`cursor-pointer p-4 rounded-xl border transition-all duration-200 ${
                isSelected
                  ? 'bg-blue-50/60 dark:bg-blue-950/30 border-blue-500 ring-2 ring-blue-500/20'
                  : 'bg-white dark:bg-slate-900 border-slate-200 dark:border-slate-800 hover:border-slate-300 dark:hover:border-slate-700'
              }`}
            >
              <div className="flex items-center justify-between mb-2">
                <span className="text-[10px] uppercase font-bold tracking-wider px-2 py-0.5 rounded-full bg-slate-100 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                  {d.dataset_type.replace('_', ' ')}
                </span>
                {d.is_preloaded && (
                  <span className="text-[10px] px-2 py-0.5 rounded-full bg-emerald-100 dark:bg-emerald-950 text-emerald-700 dark:text-emerald-300 font-semibold">
                    Preloaded
                  </span>
                )}
              </div>

              <h3 className="font-bold text-sm text-slate-900 dark:text-white line-clamp-1">
                {d.name}
              </h3>

              <div className="mt-2 grid grid-cols-2 gap-2 text-xs text-slate-500 dark:text-slate-400">
                <div>
                  <span className="block text-[10px] uppercase">Records:</span>
                  <span className="font-bold text-slate-800 dark:text-slate-200">
                    {d.row_count.toLocaleString()}
                  </span>
                </div>
                <div>
                  <span className="block text-[10px] uppercase">Columns:</span>
                  <span className="font-bold text-slate-800 dark:text-slate-200">
                    {d.column_count}
                  </span>
                </div>
              </div>

              {d.target_column && (
                <div className="mt-3 text-[11px] text-blue-600 dark:text-blue-400 bg-blue-50/80 dark:bg-blue-950/50 p-1.5 rounded-lg flex items-center gap-1.5">
                  <Check className="w-3.5 h-3.5" />
                  <span>Target: <strong>{d.target_column}</strong></span>
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Dataset Details & Work Area */}
      {datasetDetails && (
        <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm overflow-hidden">
          {/* Header & Tabs */}
          <div className="p-4 sm:p-6 border-b border-slate-200 dark:border-slate-800 flex flex-col md:flex-row md:items-center justify-between gap-4">
            <div>
              <div className="flex items-center gap-2">
                <h2 className="text-lg font-bold text-slate-900 dark:text-white">
                  {datasetDetails.name}
                </h2>
                <span className="text-xs px-2.5 py-0.5 rounded-full font-mono bg-slate-100 dark:bg-slate-800 text-slate-500">
                  {datasetDetails.filename}
                </span>
              </div>
              <p className="text-xs text-slate-500 mt-1">
                {datasetDetails.row_count} rows &bull; {datasetDetails.column_count} features &bull;{' '}
                Target Column:{' '}
                <span className="font-bold text-blue-600 dark:text-blue-400">
                  {datasetDetails.target_column || 'None selected'}
                </span>
              </p>
            </div>

            <div className="flex items-center gap-2">
              <button
                onClick={() => setIsMappingOpen(true)}
                className="px-3 py-1.5 rounded-lg border border-blue-500 text-blue-600 dark:text-blue-400 hover:bg-blue-50 dark:hover:bg-blue-950 text-xs font-semibold transition"
              >
                Configure Target / Labels
              </button>
            </div>
          </div>

          {/* Tab Navigation */}
          <div className="flex border-b border-slate-200 dark:border-slate-800 px-6 gap-6 text-xs font-semibold">
            {[
              { id: 'preview', label: 'Data Preview' },
              { id: 'columns', label: 'Column Meta & Types' },
              { id: 'statistics', label: 'Summary Statistics' },
              { id: 'cleaning', label: 'Cleaning & Imputation' },
            ].map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`py-3.5 border-b-2 transition ${
                  activeTab === tab.id
                    ? 'border-blue-600 text-blue-600 dark:text-blue-400'
                    : 'border-transparent text-slate-500 hover:text-slate-700 dark:hover:text-slate-300'
                }`}
              >
                {tab.label}
              </button>
            ))}
          </div>

          {/* Tab Content */}
          <div className="p-6">
            {/* 1. Preview Tab */}
            {activeTab === 'preview' && previewData && (
              <div className="space-y-3">
                <div className="flex items-center justify-between text-xs text-slate-500">
                  <span>Showing initial {previewData.preview_rows.length} rows</span>
                  <span className="font-mono">Total {previewData.total_rows} rows</span>
                </div>

                <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800 max-h-[450px]">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50 dark:bg-slate-800/80 text-slate-600 dark:text-slate-300 sticky top-0">
                      <tr>
                        {previewData.columns.map((col) => (
                          <th
                            key={col}
                            className={`p-3 font-semibold border-b border-slate-200 dark:border-slate-700 whitespace-nowrap ${
                              col === datasetDetails.target_column
                                ? 'bg-blue-50 dark:bg-blue-950/60 text-blue-600 dark:text-blue-300 font-bold'
                                : ''
                            }`}
                          >
                            {col}
                            {col === datasetDetails.target_column && ' (Target)'}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {previewData.preview_rows.map((row, idx) => (
                        <tr key={idx} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/30">
                          {previewData.columns.map((col) => (
                            <td
                              key={col}
                              className={`p-3 whitespace-nowrap text-slate-700 dark:text-slate-300 font-mono text-[11px] ${
                                col === datasetDetails.target_column
                                  ? 'bg-blue-50/30 dark:bg-blue-950/20 font-bold'
                                  : ''
                              }`}
                            >
                              {row[col] !== null ? String(row[col]) : <em className="text-slate-400">null</em>}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* 2. Columns Metadata Tab */}
            {activeTab === 'columns' && statisticsData && (
              <div className="space-y-4">
                <div className="grid grid-cols-1 sm:grid-cols-3 gap-4 mb-2 text-xs">
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
                    <span className="text-slate-500 uppercase text-[10px]">Total Columns:</span>
                    <p className="text-base font-bold text-slate-900 dark:text-white mt-0.5">
                      {datasetDetails.column_count}
                    </p>
                  </div>
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
                    <span className="text-slate-500 uppercase text-[10px]">Duplicate Rows:</span>
                    <p className="text-base font-bold text-slate-900 dark:text-white mt-0.5">
                      {statisticsData.duplicates_count}
                    </p>
                  </div>
                  <div className="p-3 rounded-xl bg-slate-50 dark:bg-slate-800 border border-slate-200 dark:border-slate-700">
                    <span className="text-slate-500 uppercase text-[10px]">Current Target:</span>
                    <p className="text-base font-bold text-blue-600 dark:text-blue-400 mt-0.5">
                      {datasetDetails.target_column || 'None'}
                    </p>
                  </div>
                </div>

                <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50 dark:bg-slate-800/80 text-slate-600 dark:text-slate-300">
                      <tr>
                        <th className="p-3 font-semibold">Feature Name</th>
                        <th className="p-3 font-semibold">Data Type</th>
                        <th className="p-3 font-semibold">Missing Values</th>
                        <th className="p-3 font-semibold">Distinct Values</th>
                        <th className="p-3 font-semibold">Sample Values</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {Object.entries(statisticsData.columns_metadata).map(([colName, meta]) => (
                        <tr key={colName} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/30">
                          <td className="p-3 font-semibold text-slate-800 dark:text-slate-200 flex items-center gap-1.5">
                            <span>{colName}</span>
                            {colName === datasetDetails.target_column && (
                              <span className="text-[10px] px-2 py-0.5 rounded-full bg-blue-100 text-blue-700 dark:bg-blue-950 dark:text-blue-300 font-bold">
                                Target
                              </span>
                            )}
                          </td>
                          <td className="p-3">
                            <span
                              className={`text-[11px] font-mono px-2 py-0.5 rounded font-medium ${
                                meta.data_type === 'numeric'
                                  ? 'bg-purple-50 text-purple-700 dark:bg-purple-950/60 dark:text-purple-300'
                                  : 'bg-emerald-50 text-emerald-700 dark:bg-emerald-950/60 dark:text-emerald-300'
                              }`}
                            >
                              {meta.data_type}
                            </span>
                          </td>
                          <td className="p-3">
                            <span className={meta.null_count > 0 ? 'text-rose-500 font-bold' : 'text-slate-400'}>
                              {meta.null_count} ({meta.null_percentage}%)
                            </span>
                          </td>
                          <td className="p-3 font-mono">{meta.unique_count}</td>
                          <td className="p-3 font-mono text-slate-500 text-[11px]">
                            {meta.sample_values?.slice(0, 4).join(', ')}
                          </td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* 3. Numeric Statistics Tab */}
            {activeTab === 'statistics' && statisticsData && (
              <div className="space-y-3">
                <div className="overflow-x-auto rounded-xl border border-slate-200 dark:border-slate-800">
                  <table className="w-full text-xs text-left">
                    <thead className="bg-slate-50 dark:bg-slate-800/80 text-slate-600 dark:text-slate-300">
                      <tr>
                        <th className="p-3 font-semibold">Stat Metric</th>
                        {Object.keys(statisticsData.numeric_statistics).map((col) => (
                          <th key={col} className="p-3 font-semibold whitespace-nowrap">
                            {col}
                          </th>
                        ))}
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800 font-mono text-[11px]">
                      {['count', 'mean', 'std', 'min', '25%', '50%', '75%', 'max'].map((metric) => (
                        <tr key={metric} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/30">
                          <td className="p-3 font-semibold uppercase text-slate-500">{metric}</td>
                          {Object.keys(statisticsData.numeric_statistics).map((col) => (
                            <td key={col} className="p-3 text-slate-800 dark:text-slate-200">
                              {statisticsData.numeric_statistics[col]?.[metric] ?? 'N/A'}
                            </td>
                          ))}
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            )}

            {/* 4. Cleaning & Imputation Tab */}
            {activeTab === 'cleaning' && statisticsData && (
              <div className="max-w-xl space-y-6">
                <div>
                  <h3 className="text-sm font-bold text-slate-900 dark:text-white">
                    Data Sanitization &amp; Missing Value Treatment
                  </h3>
                  <p className="text-xs text-slate-500 mt-1">
                    Execute explicit data cleaning routines on the active dataset storage file.
                  </p>
                </div>

                <div className="space-y-4 bg-slate-50 dark:bg-slate-800/60 p-5 rounded-xl border border-slate-200 dark:border-slate-700 text-xs">
                  <div className="flex items-center justify-between pb-3 border-b border-slate-200 dark:border-slate-700">
                    <div>
                      <span className="font-semibold text-slate-800 dark:text-slate-200 block">
                        Deduplicate Records
                      </span>
                      <span className="text-slate-500">
                        Current duplicate rows detected: <strong>{statisticsData.duplicates_count}</strong>
                      </span>
                    </div>
                    <button
                      onClick={() => handleCleanSubmit('none', true)}
                      disabled={actionLoading || statisticsData.duplicates_count === 0}
                      className="px-3 py-1.5 rounded-lg bg-slate-800 hover:bg-slate-700 text-white font-semibold disabled:opacity-50 transition"
                    >
                      Remove Duplicates
                    </button>
                  </div>

                  <div className="flex items-center justify-between pt-2">
                    <div>
                      <span className="font-semibold text-slate-800 dark:text-slate-200 block">
                        Impute Missing Values
                      </span>
                      <span className="text-slate-500">
                        Numeric medians &amp; categorical constant replacements
                      </span>
                    </div>
                    <button
                      onClick={() => handleCleanSubmit('impute', true)}
                      disabled={actionLoading}
                      className="px-3 py-1.5 rounded-lg bg-blue-600 hover:bg-blue-500 text-white font-semibold transition"
                    >
                      Impute &amp; Clean
                    </button>
                  </div>
                </div>
              </div>
            )}
          </div>
        </div>
      )}

      {/* Upload CSV Modal */}
      <Modal isOpen={isUploadOpen} onClose={() => setIsUploadOpen(false)} title="Upload Custom CSV Dataset">
        <form onSubmit={handleUploadSubmit} className="space-y-4 text-xs">
          <div>
            <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Dataset Name
            </label>
            <input
              type="text"
              placeholder="e.g. My Credit Portfolio 2026"
              value={uploadName}
              onChange={(e) => setUploadName(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            />
          </div>

          <div>
            <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Dataset Type Adapter
            </label>
            <select
              value={uploadType}
              onChange={(e) => setUploadType(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
            >
              <option value="custom_csv">Generic CSV (Custom Schema)</option>
              <option value="german_credit">German Credit Schema (UCI)</option>
              <option value="home_credit">Home Credit Default Risk Schema</option>
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Select CSV File
            </label>
            <input
              type="file"
              accept=".csv"
              onChange={(e) => setUploadFile(e.target.files[0])}
              className="w-full text-slate-500 file:mr-4 file:py-2 file:px-4 file:rounded-xl file:border-0 file:text-xs file:font-semibold file:bg-blue-50 file:text-blue-700 hover:file:bg-blue-100 dark:file:bg-slate-800 dark:file:text-slate-300"
            />
          </div>

          <div className="pt-4 flex justify-end gap-2 border-t border-slate-200 dark:border-slate-800">
            <button
              type="button"
              onClick={() => setIsUploadOpen(false)}
              className="px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 font-semibold hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              Cancel
            </button>
            <button
              type="submit"
              disabled={actionLoading || !uploadFile}
              className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold disabled:opacity-50"
            >
              {actionLoading ? 'Uploading...' : 'Upload & Inspect'}
            </button>
          </div>
        </form>
      </Modal>

      {/* Target & Label Mapping Modal */}
      <Modal isOpen={isMappingOpen} onClose={() => setIsMappingOpen(false)} title="Target Selection & Label Mapping">
        <div className="space-y-4 text-xs">
          <div className="p-3 bg-amber-50 dark:bg-amber-950/40 border border-amber-200 dark:border-amber-900 rounded-xl text-amber-800 dark:text-amber-200 space-y-1">
            <span className="font-bold flex items-center gap-1.5">
              <AlertTriangle className="w-4 h-4 text-amber-600" />
              <span>Label Derivation Notice</span>
            </span>
            <p>
              Standard credit datasets (like German Credit and Home Credit) originate with binary outcomes.
              The 3-Class strategy derives a project-defined <strong>Medium Risk</strong> tier by identifying
              repaying borrowers with elevated debt-to-income or low liquidity buffers.
            </p>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Target Column
            </label>
            <select
              value={targetCol}
              onChange={(e) => setTargetCol(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white"
            >
              {previewData?.columns.map((col) => (
                <option key={col} value={col}>
                  {col}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label className="block font-semibold text-slate-700 dark:text-slate-300 mb-1">
              Mapping Strategy
            </label>
            <select
              value={mappingStrategy}
              onChange={(e) => setMappingStrategy(e.target.value)}
              className="w-full px-3 py-2 rounded-xl border border-slate-300 dark:border-slate-700 bg-white dark:bg-slate-800 text-slate-900 dark:text-white"
            >
              <option value="three_class">
                Three-Class Strategy (Low Risk, Medium Risk, High Risk)
              </option>
              <option value="binary">
                Binary Classification (Low Risk vs High Risk)
              </option>
              <option value="keep">
                Keep Original Unmapped Target Labels
              </option>
            </select>
          </div>

          <div className="pt-4 flex justify-end gap-2 border-t border-slate-200 dark:border-slate-800">
            <button
              onClick={() => setIsMappingOpen(false)}
              className="px-4 py-2 rounded-xl border border-slate-300 dark:border-slate-700 text-slate-700 dark:text-slate-300 font-semibold hover:bg-slate-100 dark:hover:bg-slate-800"
            >
              Cancel
            </button>
            <button
              onClick={handleMappingSubmit}
              disabled={actionLoading || !targetCol}
              className="px-4 py-2 rounded-xl bg-blue-600 hover:bg-blue-500 text-white font-semibold disabled:opacity-50"
            >
              {actionLoading ? 'Applying...' : 'Apply Label Mapping'}
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
