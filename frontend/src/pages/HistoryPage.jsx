import React, { useEffect, useState } from 'react';
import {
  History, Search, Filter, Download, Trash2, Eye,
  RefreshCw, CheckCircle2, AlertOctagon, User, Calendar
} from 'lucide-react';
import { api } from '../services/api';
import { useToast } from '../components/Toast';
import RiskBadge from '../components/RiskBadge';
import Modal from '../components/Modal';

export default function HistoryPage() {
  const { addToast } = useToast();
  const [predictions, setPredictions] = useState([]);
  const [search, setSearch] = useState('');
  const [riskFilter, setRiskFilter] = useState('all');
  const [loading, setLoading] = useState(true);

  // Detail Modal State
  const [activeItem, setActiveItem] = useState(null);
  const [isDetailOpen, setIsDetailOpen] = useState(false);

  // Delete Confirmation Modal State
  const [deleteId, setDeleteId] = useState(null);

  const fetchHistory = async () => {
    try {
      setLoading(true);
      const res = await api.getPredictions({
        search: search.trim() || undefined,
        risk_class: riskFilter !== 'all' ? riskFilter : undefined,
      });
      setPredictions(res);
    } catch (err) {
      addToast(err.message || 'Failed to fetch predictions', 'error');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchHistory();
  }, [riskFilter]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    fetchHistory();
  };

  const handleDelete = async (id) => {
    try {
      await api.deletePrediction(id);
      addToast('Prediction deleted from audit trail', 'success');
      setDeleteId(null);
      if (activeItem?.id === id) {
        setIsDetailOpen(false);
      }
      fetchHistory();
    } catch (err) {
      addToast(err.message || 'Failed to delete record', 'error');
    }
  };

  const handleViewDetails = (item) => {
    setActiveItem(item);
    setIsDetailOpen(true);
  };

  return (
    <div className="space-y-6">
      {/* Header */}
      <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-4 pb-2 border-b border-slate-200/80 dark:border-slate-800">
        <div>
          <h1 className="text-2xl font-bold tracking-tight text-slate-900 dark:text-white">
            Prediction Audit Trail &amp; History
          </h1>
          <p className="text-xs text-slate-500 dark:text-slate-400 mt-1">
            Search, filter, view full feature payloads, and export credit risk classification records
          </p>
        </div>

        <div className="flex items-center gap-2.5">
          <a
            href={api.exportPredictionsUrl}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-2 px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-700 dark:text-slate-200 text-xs font-semibold transition"
          >
            <Download className="w-3.5 h-3.5" />
            <span>Export CSV</span>
          </a>

          <button
            onClick={fetchHistory}
            className="p-2 rounded-xl border border-slate-200 dark:border-slate-700 hover:bg-slate-100 dark:hover:bg-slate-800 text-slate-600 dark:text-slate-300 transition text-xs"
            title="Refresh Table"
          >
            <RefreshCw className="w-4 h-4" />
          </button>
        </div>
      </div>

      {/* Filter & Search Bar */}
      <div className="bg-white dark:bg-slate-900 p-4 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm flex flex-col sm:flex-row gap-3">
        <form onSubmit={handleSearchSubmit} className="flex-1 relative">
          <Search className="w-4 h-4 text-slate-400 absolute left-3 top-3" />
          <input
            type="text"
            placeholder="Search by Applicant Name or Reference ID (e.g. APP-2026-X)..."
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            className="w-full pl-9 pr-4 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs text-slate-900 dark:text-white focus:outline-none focus:ring-2 focus:ring-blue-500"
          />
        </form>

        <div className="flex items-center gap-2">
          <Filter className="w-4 h-4 text-slate-400 shrink-0" />
          <select
            value={riskFilter}
            onChange={(e) => setRiskFilter(e.target.value)}
            className="px-3 py-2 rounded-xl border border-slate-200 dark:border-slate-700 bg-slate-50 dark:bg-slate-800 text-xs font-medium text-slate-800 dark:text-slate-200"
          >
            <option value="all">All Risk Tiers</option>
            <option value="low">Low Risk Only</option>
            <option value="medium">Medium Risk Only</option>
            <option value="high">High Risk Only</option>
          </select>
        </div>
      </div>

      {/* History Table */}
      <div className="bg-white dark:bg-slate-900 rounded-2xl border border-slate-200/80 dark:border-slate-800 shadow-sm overflow-hidden">
        {loading ? (
          <div className="flex flex-col items-center justify-center p-12 gap-2">
            <RefreshCw className="w-6 h-6 text-blue-600 animate-spin" />
            <p className="text-xs text-slate-500">Querying prediction records...</p>
          </div>
        ) : predictions.length === 0 ? (
          <div className="p-12 text-center text-xs text-slate-400 space-y-2">
            <p>No matching prediction records found.</p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-xs text-left">
              <thead className="bg-slate-50 dark:bg-slate-800 text-slate-600 dark:text-slate-300">
                <tr>
                  <th className="p-3.5 font-semibold">Reference ID</th>
                  <th className="p-3.5 font-semibold">Applicant Name</th>
                  <th className="p-3.5 font-semibold">Model Used</th>
                  <th className="p-3.5 font-semibold">Risk Classification</th>
                  <th className="p-3.5 font-semibold">Confidence</th>
                  <th className="p-3.5 font-semibold">Evaluation Date</th>
                  <th className="p-3.5 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                {predictions.map((p) => (
                  <tr key={p.id} className="hover:bg-slate-50/50 dark:hover:bg-slate-800/30">
                    <td className="p-3.5 font-mono font-bold text-blue-600 dark:text-blue-400">
                      {p.reference_id}
                    </td>
                    <td className="p-3.5 font-semibold text-slate-900 dark:text-white">
                      {p.applicant_name}
                    </td>
                    <td className="p-3.5 text-slate-600 dark:text-slate-300">
                      {p.model_name}
                    </td>
                    <td className="p-3.5">
                      <RiskBadge risk={p.predicted_class} size="sm" />
                    </td>
                    <td className="p-3.5 font-mono font-bold text-slate-800 dark:text-slate-200">
                      {Math.round(p.confidence * 100)}%
                    </td>
                    <td className="p-3.5 text-slate-500">
                      {new Date(p.created_at).toLocaleString()}
                    </td>
                    <td className="p-3.5 text-right space-x-1">
                      <button
                        onClick={() => handleViewDetails(p)}
                        className="p-1.5 rounded-lg text-slate-500 hover:text-blue-600 hover:bg-blue-50 dark:hover:bg-slate-800 transition"
                        title="View Full Applicant Inputs"
                      >
                        <Eye className="w-4 h-4" />
                      </button>
                      <button
                        onClick={() => setDeleteId(p.id)}
                        className="p-1.5 rounded-lg text-slate-400 hover:text-rose-600 hover:bg-rose-50 dark:hover:bg-slate-800 transition"
                        title="Delete Record"
                      >
                        <Trash2 className="w-4 h-4" />
                      </button>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Details Modal */}
      <Modal
        isOpen={isDetailOpen}
        onClose={() => setIsDetailOpen(false)}
        title={activeItem ? `Evaluation Dossier: ${activeItem.reference_id}` : 'Prediction Details'}
        maxWidth="max-w-2xl"
      >
        {activeItem && (
          <div className="space-y-5 text-xs">
            <div className="flex items-center justify-between p-4 bg-slate-50 dark:bg-slate-800/60 rounded-xl">
              <div>
                <span className="text-slate-400 block text-[10px] uppercase">Applicant:</span>
                <span className="text-sm font-bold text-slate-900 dark:text-white">
                  {activeItem.applicant_name}
                </span>
                <p className="text-[11px] text-slate-500 mt-0.5">
                  Assessed via {activeItem.model_name}
                </p>
              </div>

              <div className="text-right">
                <RiskBadge risk={activeItem.predicted_class} size="md" />
                <span className="block text-[11px] text-slate-500 mt-1 font-mono">
                  Confidence: {Math.round(activeItem.confidence * 100)}%
                </span>
              </div>
            </div>

            {/* Probability Breakdown */}
            <div>
              <span className="font-semibold text-slate-700 dark:text-slate-300 block mb-2">
                Calibrated Class Probabilities:
              </span>
              <div className="grid grid-cols-3 gap-2">
                {Object.entries(activeItem.probabilities || {}).map(([cls, prob]) => (
                  <div
                    key={cls}
                    className="p-2.5 rounded-lg border border-slate-200 dark:border-slate-700 text-center"
                  >
                    <span className="block text-slate-500 text-[10px] truncate">{cls}</span>
                    <span className="font-mono font-bold text-sm text-slate-900 dark:text-white">
                      {(prob * 100).toFixed(1)}%
                    </span>
                  </div>
                ))}
              </div>
            </div>

            {/* Input Data Payload */}
            <div>
              <span className="font-semibold text-slate-700 dark:text-slate-300 block mb-2">
                Applicant Features Input Record:
              </span>
              <div className="grid grid-cols-2 sm:grid-cols-3 gap-2 max-h-56 overflow-y-auto p-3 rounded-xl bg-slate-50 dark:bg-slate-800/40 border border-slate-200 dark:border-slate-800 font-mono text-[11px]">
                {Object.entries(activeItem.applicant_data || {}).map(([k, v]) => (
                  <div key={k} className="p-1.5 rounded bg-white dark:bg-slate-800 border border-slate-100 dark:border-slate-700">
                    <span className="text-slate-400 block text-[10px] truncate">{k}</span>
                    <span className="font-semibold text-slate-800 dark:text-slate-200 truncate block">
                      {String(v)}
                    </span>
                  </div>
                ))}
              </div>
            </div>

            <div className="pt-3 border-t border-slate-200 dark:border-slate-800 flex justify-between items-center">
              <button
                onClick={() => handleDelete(activeItem.id)}
                className="text-rose-600 hover:text-rose-700 font-semibold flex items-center gap-1.5"
              >
                <Trash2 className="w-3.5 h-3.5" />
                <span>Delete This Record</span>
              </button>

              <button
                onClick={() => setIsDetailOpen(false)}
                className="px-4 py-2 rounded-xl bg-slate-800 hover:bg-slate-700 text-white font-semibold"
              >
                Close Dossier
              </button>
            </div>
          </div>
        )}
      </Modal>

      {/* Delete Confirmation Modal */}
      <Modal
        isOpen={Boolean(deleteId)}
        onClose={() => setDeleteId(null)}
        title="Confirm Record Deletion"
        maxWidth="max-w-md"
      >
        <div className="space-y-4 text-xs">
          <p className="text-slate-600 dark:text-slate-300">
            Are you sure you want to permanently delete this credit risk assessment record?
            This will remove the applicant entry from the SQLite database.
          </p>
          <div className="flex justify-end gap-2 pt-2">
            <button
              onClick={() => setDeleteId(null)}
              className="px-3.5 py-2 rounded-xl border border-slate-300 dark:border-slate-700 font-semibold"
            >
              Cancel
            </button>
            <button
              onClick={() => handleDelete(deleteId)}
              className="px-3.5 py-2 rounded-xl bg-rose-600 hover:bg-rose-500 text-white font-semibold"
            >
              Delete Record
            </button>
          </div>
        </div>
      </Modal>
    </div>
  );
}
