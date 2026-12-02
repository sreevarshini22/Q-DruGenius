import React, { useEffect, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { Database, FileText, Search, Trash2 } from "lucide-react";
import {
  EmptyState,
  ErrorAlert,
  LoadingBanner,
  MoleculeStructureViewer,
  PageHeader,
  StatusBadge,
} from "../components/UiPrimitives";
import { useToast } from "../context/ToastContext";
import {
  deleteHistoryRecord,
  downloadRecordPdf,
  extractApiError,
  fetchHistory,
  fetchHistoryDetail,
} from "../services/api";
import type { HistoryDetailResponse, HistorySummaryItem } from "../types/admet";
import { sanitizeSlug, triggerBlobDownload } from "../utils/export";

export const HistoryPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const [records, setRecords] = useState<HistorySummaryItem[]>([]);
  const [selectedDetail, setSelectedDetail] = useState<HistoryDetailResponse | null>(null);
  const [compareDetail, setCompareDetail] = useState<HistoryDetailResponse | null>(null);
  const [loadingList, setLoadingList] = useState(true);
  const [loadingDetail, setLoadingDetail] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [search, setSearch] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);

  const { notify } = useToast();

  const loadList = async () => {
    setLoadingList(true);
    setError(null);
    try {
      const res = await fetchHistory({
        search: search.trim() || undefined,
        start_date: startDate || undefined,
        end_date: endDate || undefined,
      });
      setRecords(res.records);
      const urlRid = searchParams.get("record");
      const targetId = urlRid && res.records.some((r) => r.record_id === urlRid)
        ? urlRid
        : res.records[0]?.record_id;
      if (targetId && (!selectedDetail || !res.records.some((r) => r.record_id === selectedDetail.record_id))) {
        await handleOpenRecord(targetId);
      } else if (res.records.length === 0) {
        setSelectedDetail(null);
      }
    } catch (err) {
      setError(extractApiError(err));
    } finally {
      setLoadingList(false);
    }
  };

  useEffect(() => {
    loadList();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const handleOpenRecord = async (recordId: string, asCompare = false) => {
    setLoadingDetail(true);
    try {
      const detail = await fetchHistoryDetail(recordId);
      if (asCompare) {
        setCompareDetail(detail);
      } else {
        setSelectedDetail(detail);
      }
    } catch (err) {
      notify("error", extractApiError(err));
    } finally {
      setLoadingDetail(false);
    }
  };

  const handleDelete = async (recordId: string) => {
    try {
      await deleteHistoryRecord(recordId);
      setConfirmDeleteId(null);
      notify("success", `Deleted record ${recordId}.`);
      if (selectedDetail?.record_id === recordId) setSelectedDetail(null);
      if (compareDetail?.record_id === recordId) setCompareDetail(null);
      await loadList();
    } catch (err) {
      notify("error", extractApiError(err));
    }
  };

  const handleDownloadPdf = async (detail: HistoryDetailResponse) => {
    try {
      const blob = await downloadRecordPdf(detail.record_id);
      const slug = sanitizeSlug(detail.molecule_name || detail.record_id);
      triggerBlobDownload(blob, `QDruGenius_${slug}_ADMET_Report.pdf`);
      notify("success", "Downloaded PDF report for saved record.");
    } catch (err) {
      notify("error", extractApiError(err));
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Prediction History"
        subtitle="Browse, search, compare, export PDF reports, and manage locally saved SQLite ADMET experiments."
      />

      <div className="rounded-xl border border-slate-200 bg-white px-4 py-2.5 text-xs text-slate-600 dark:border-slate-800 dark:bg-slate-900 dark:text-slate-400">
        <strong>Local Persistence Notice:</strong> Records are stored locally in SQLite on this host without cloud synchronization or multi-user authentication.
      </div>

      {/* Search & Date Filters */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-4">
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs text-slate-500">Search by Molecule Name or SMILES</label>
            <div className="relative">
              <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-400" />
              <input
                type="text"
                value={search}
                onChange={(e) => setSearch(e.target.value)}
                placeholder="e.g., Aspirin or CC(=O)O"
                className="w-full rounded-lg border border-slate-300 bg-white py-1.5 pl-8 pr-3 text-xs dark:border-slate-700 dark:bg-slate-950"
              />
            </div>
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-500">From Date</label>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-950"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-500">To Date &amp; Apply</label>
            <div className="flex gap-2">
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="w-2/3 rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-950"
              />
              <button
                type="button"
                onClick={loadList}
                className="w-1/3 rounded-lg bg-electric-600 px-2.5 py-1.5 text-xs font-medium text-white hover:bg-electric-500"
              >
                Filter
              </button>
            </div>
          </div>
        </div>
      </div>

      {loadingList && <LoadingBanner message="Querying local SQLite history..." />}
      {error && <ErrorAlert message={error} onRetry={loadList} />}

      {!loadingList && records.length === 0 && (
        <EmptyState
          title="No saved prediction records found"
          description="Successful single-molecule ADMET predictions are automatically stored here. Adjust filters or run a new prediction."
          icon={<Database className="h-6 w-6" />}
        />
      )}

      {records.length > 0 && (
        <div className="grid grid-cols-1 gap-6 lg:grid-cols-12">
          {/* History List Table */}
          <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-5">
            <h2 className="mb-3 text-sm font-semibold text-slate-900 dark:text-slate-100">
              Saved Records ({records.length})
            </h2>
            <div className="max-h-[540px] space-y-2 overflow-y-auto pr-1">
              {records.map((rec) => {
                const isSelected = selectedDetail?.record_id === rec.record_id;
                return (
                  <div
                    key={rec.record_id}
                    className={`rounded-lg border p-3 text-xs transition ${
                      isSelected
                        ? "border-electric-600 bg-electric-500/5 dark:border-electric-400"
                        : "border-slate-200 hover:bg-slate-50 dark:border-slate-800 dark:hover:bg-slate-800/50"
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <button
                        type="button"
                        onClick={() => handleOpenRecord(rec.record_id)}
                        className="flex-1 text-left"
                      >
                        <div className="font-semibold text-slate-900 dark:text-slate-100">
                          {rec.molecule_name || "Unnamed Molecule"}
                        </div>
                        <div className="mt-0.5 truncate font-mono text-[11px] text-slate-500">{rec.smiles}</div>
                        <div className="mt-1 flex items-center gap-2 text-[11px] text-slate-400">
                          <span className="font-mono">{rec.record_id}</span>
                          <span>&bull;</span>
                          <span>{rec.created_at}</span>
                        </div>
                      </button>

                      <div className="flex flex-col items-end gap-1">
                        <StatusBadge status={rec.is_corrupted ? "Corrupted" : "OK"} />
                        <div className="flex gap-1">
                          {selectedDetail && selectedDetail.record_id !== rec.record_id && (
                            <button
                              type="button"
                              onClick={() => handleOpenRecord(rec.record_id, true)}
                              className="rounded border border-slate-200 px-1.5 py-0.5 text-[10px] font-medium text-slate-600 hover:border-qcyan-500 hover:text-qcyan-600 dark:border-slate-700 dark:text-slate-300"
                            >
                              Compare
                            </button>
                          )}
                          <button
                            type="button"
                            onClick={() => setConfirmDeleteId(rec.record_id)}
                            aria-label={`Delete ${rec.record_id}`}
                            className="rounded p-1 text-slate-400 hover:bg-rose-50 hover:text-rose-600 dark:hover:bg-rose-950"
                          >
                            <Trash2 className="h-3.5 w-3.5" />
                          </button>
                        </div>
                      </div>
                    </div>

                    {confirmDeleteId === rec.record_id && (
                      <div className="mt-2 flex items-center justify-between rounded bg-rose-50 px-2.5 py-1.5 text-[11px] text-rose-800 dark:bg-rose-950/60 dark:text-rose-200">
                        <span>Delete permanently?</span>
                        <div className="flex gap-1.5">
                          <button
                            type="button"
                            onClick={() => handleDelete(rec.record_id)}
                            className="rounded bg-rose-600 px-2 py-0.5 font-medium text-white hover:bg-rose-700"
                          >
                            Confirm
                          </button>
                          <button
                            type="button"
                            onClick={() => setConfirmDeleteId(null)}
                            className="rounded border border-slate-300 bg-white px-2 py-0.5 text-slate-700 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
                          >
                            Cancel
                          </button>
                        </div>
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </div>

          {/* Detail Inspector */}
          <div className="space-y-5 lg:col-span-7">
            {loadingDetail && <LoadingBanner message="Loading saved prediction record..." />}
            {selectedDetail && (
              <div className="space-y-5 rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
                <div className="flex flex-wrap items-start justify-between gap-3 border-b border-slate-200 pb-3 dark:border-slate-800">
                  <div>
                    <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
                      {selectedDetail.molecule_name || "Saved Experiment"}
                    </h2>
                    <p className="font-mono text-xs text-slate-500">
                      {selectedDetail.record_id} &middot; {selectedDetail.created_at}
                    </p>
                  </div>
                  <button
                    type="button"
                    onClick={() => handleDownloadPdf(selectedDetail)}
                    className="inline-flex items-center gap-1.5 rounded-lg bg-navy-800 px-3 py-1.5 text-xs font-medium text-white hover:bg-navy-900"
                  >
                    <FileText className="h-3.5 w-3.5 text-qcyan-400" />
                    Download PDF Report
                  </button>
                </div>

                {selectedDetail.molecule && (
                  <MoleculeStructureViewer
                    svg={selectedDetail.molecule.svg}
                    imageBase64={selectedDetail.molecule.image_base64}
                    caption={selectedDetail.canonical_smiles}
                  />
                )}

                <div>
                  <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
                    Classification Endpoints (13 Tasks)
                  </h3>
                  <div className="max-h-60 overflow-y-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                          <th className="py-1.5 pr-2">Endpoint</th>
                          <th className="py-1.5 pr-2">Classical</th>
                          <th className="py-1.5 pr-2">Hybrid</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                        {selectedDetail.classification_results.map((c) => (
                          <tr key={c.task_id}>
                            <td className="py-1.5 pr-2 font-medium">{c.endpoint}</td>
                            <td className="py-1.5 pr-2 font-mono">
                              {c.classical_prediction} ({c.classical_probability.toFixed(4)})
                            </td>
                            <td className="py-1.5 pr-2 font-mono">
                              {c.hybrid_prediction} ({c.hybrid_probability.toFixed(4)})
                            </td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>

                <div>
                  <h3 className="mb-2 text-xs font-semibold uppercase tracking-wider text-slate-500">
                    Regression Endpoints (9 Tasks — TDC Scale)
                  </h3>
                  <div className="max-h-56 overflow-y-auto">
                    <table className="w-full text-left text-xs">
                      <thead>
                        <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                          <th className="py-1.5 pr-2">Endpoint</th>
                          <th className="py-1.5 pr-2">Classical</th>
                          <th className="py-1.5 pr-2">Hybrid</th>
                        </tr>
                      </thead>
                      <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                        {selectedDetail.regression_results.map((r) => (
                          <tr key={r.task_id}>
                            <td className="py-1.5 pr-2 font-medium">{r.endpoint}</td>
                            <td className="py-1.5 pr-2 font-mono">{r.classical_prediction.toFixed(4)}</td>
                            <td className="py-1.5 pr-2 font-mono">{r.hybrid_prediction.toFixed(4)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </div>
              </div>
            )}

            {/* Side-by-Side Experiment Comparison */}
            {selectedDetail && compareDetail && (
              <div className="rounded-xl border border-qcyan-500/30 bg-white p-5 shadow-sm dark:border-qcyan-500/20 dark:bg-slate-900">
                <div className="mb-3 flex items-center justify-between">
                  <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                    Experiment Comparison: {selectedDetail.molecule_name || selectedDetail.record_id} vs.{" "}
                    {compareDetail.molecule_name || compareDetail.record_id}
                  </h3>
                  <button
                    type="button"
                    onClick={() => setCompareDetail(null)}
                    className="text-xs text-slate-500 hover:text-slate-800"
                  >
                    Clear
                  </button>
                </div>
                <div className="max-h-60 overflow-y-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                        <th className="py-1.5 pr-2">Endpoint</th>
                        <th className="py-1.5 pr-2">Primary (Hybrid)</th>
                        <th className="py-1.5 pr-2">Compared (Hybrid)</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {selectedDetail.classification_results.map((c, i) => {
                        const cmp = compareDetail.classification_results[i];
                        return (
                          <tr key={c.task_id}>
                            <td className="py-1.5 pr-2 font-medium">{c.endpoint}</td>
                            <td className="py-1.5 pr-2 font-mono">{c.hybrid_probability.toFixed(4)}</td>
                            <td className="py-1.5 pr-2 font-mono">{cmp ? cmp.hybrid_probability.toFixed(4) : "—"}</td>
                          </tr>
                        );
                      })}
                      {selectedDetail.regression_results.map((r, i) => {
                        const cmp = compareDetail.regression_results[i];
                        return (
                          <tr key={r.task_id}>
                            <td className="py-1.5 pr-2 font-medium">{r.endpoint}</td>
                            <td className="py-1.5 pr-2 font-mono">{r.hybrid_prediction.toFixed(4)}</td>
                            <td className="py-1.5 pr-2 font-mono">{cmp ? cmp.hybrid_prediction.toFixed(4) : "—"}</td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                </div>
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
};
