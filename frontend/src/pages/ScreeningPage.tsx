import React, { useMemo, useState } from "react";
import { Download, FileSpreadsheet, FileText, Filter, Layers, Search, Upload } from "lucide-react";
import {
  EmptyState,
  ErrorAlert,
  LoadingBanner,
  PageHeader,
  StatCard,
  StatusBadge,
} from "../components/UiPrimitives";
import { useToast } from "../context/ToastContext";
import {
  downloadBatchPdf,
  downloadSampleLibraryCsv,
  extractApiError,
  predictBatchCsv,
} from "../services/api";
import type { BatchPredictResponse, BatchRow } from "../types/admet";
import { exportRowsToCsv, triggerBlobDownload } from "../utils/export";

export const ScreeningPage: React.FC = () => {
  const [selectedFile, setSelectedFile] = useState<File | null>(null);
  const [batchData, setBatchData] = useState<BatchPredictResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [pdfLoading, setPdfLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  // Research Filters & Prioritization
  const [searchText, setSearchText] = useState("");
  const [statusFilter, setStatusFilter] = useState<"All" | "Valid" | "Invalid">("All");
  const [modelFilter, setModelFilter] = useState<"Classical" | "Hybrid">("Hybrid");
  const [clsEndpoint, setClsEndpoint] = useState<string>("All");
  const [clsLabelFilter, setClsLabelFilter] = useState<string>("All");
  const [clsMinProb, setClsMinProb] = useState<string>("0");
  const [regEndpoint, setRegEndpoint] = useState<string>("All");
  const [regMinVal, setRegMinVal] = useState<string>("");
  const [regMaxVal, setRegMaxVal] = useState<string>("");
  const [sortByKey, setSortByKey] = useState<string>("Row");
  const [sortDesc, setSortDesc] = useState<boolean>(false);

  // Molecule inspector & pairwise compare
  const [inspectedRow, setInspectedRow] = useState<BatchRow | null>(null);
  const [compareRows, setCompareRows] = useState<number[]>([]);

  const { notify } = useToast();

  const handleDownloadSample = async () => {
    try {
      const blob = await downloadSampleLibraryCsv();
      triggerBlobDownload(blob, "qdrugenius_sample_library.csv");
      notify("success", "Downloaded sample screening CSV.");
    } catch (err) {
      notify("error", extractApiError(err));
    }
  };

  const handleRunScreening = async () => {
    if (!selectedFile) {
      notify("warning", "Please choose a CSV file with a SMILES column first.");
      return;
    }
    setLoading(true);
    setError(null);
    setInspectedRow(null);
    setCompareRows([]);
    try {
      const res = await predictBatchCsv(selectedFile);
      setBatchData(res);
      notify(
        "success",
        `Screened ${res.total_molecules} molecules (${res.valid_molecules} valid, ${res.invalid_molecules} invalid).`
      );
    } catch (err) {
      setBatchData(null);
      const msg = extractApiError(err);
      setError(msg);
      notify("error", msg);
    } finally {
      setLoading(false);
    }
  };

  const clsEndpoints = useMemo(
    () => batchData?.endpoints.filter((e) => e.task_type === "classification") || [],
    [batchData]
  );
  const regEndpoints = useMemo(
    () => batchData?.endpoints.filter((e) => e.task_type === "regression") || [],
    [batchData]
  );

  const filteredRows = useMemo(() => {
    if (!batchData) return [];
    const q = searchText.trim().toLowerCase();
    const minP = parseFloat(clsMinProb) || 0;
    const minR = regMinVal.trim() !== "" ? parseFloat(regMinVal) : null;
    const maxR = regMaxVal.trim() !== "" ? parseFloat(regMaxVal) : null;

    const list = batchData.combined_rows.filter((row) => {
      if (statusFilter !== "All" && row.Status !== statusFilter) return false;
      if (q) {
        const hay = `${row.Identifier || ""} ${row.Input_SMILES} ${row.Canonical_SMILES}`.toLowerCase();
        if (!hay.includes(q)) return false;
      }

      if (clsEndpoint !== "All") {
        if (row.Status !== "Valid") return false;
        const probVal = Number(row[`${clsEndpoint}__${modelFilter}_Prob`]);
        const classVal = String(row[`${clsEndpoint}__${modelFilter}_Class`] || "");
        if (Number.isNaN(probVal) || probVal < minP) return false;
        if (clsLabelFilter !== "All" && classVal !== clsLabelFilter) return false;
      }

      if (regEndpoint !== "All") {
        if (row.Status !== "Valid") return false;
        const rVal = Number(row[`${regEndpoint}__${modelFilter}_Pred`]);
        if (Number.isNaN(rVal)) return false;
        if (minR !== null && !Number.isNaN(minR) && rVal < minR) return false;
        if (maxR !== null && !Number.isNaN(maxR) && rVal > maxR) return false;
      }

      return true;
    });

    return [...list].sort((a, b) => {
      const av = a[sortByKey];
      const bv = b[sortByKey];
      if (av === null || av === undefined) return 1;
      if (bv === null || bv === undefined) return -1;
      if (typeof av === "number" && typeof bv === "number") {
        return sortDesc ? bv - av : av - bv;
      }
      return sortDesc
        ? String(bv).localeCompare(String(av))
        : String(av).localeCompare(String(bv));
    });
  }, [
    batchData,
    searchText,
    statusFilter,
    modelFilter,
    clsEndpoint,
    clsLabelFilter,
    clsMinProb,
    regEndpoint,
    regMinVal,
    regMaxVal,
    sortByKey,
    sortDesc,
  ]);

  const toggleCompare = (rowNum: number) => {
    setCompareRows((prev) => {
      if (prev.includes(rowNum)) return prev.filter((id) => id !== rowNum);
      if (prev.length >= 2) return [prev[1], rowNum];
      return [...prev, rowNum];
    });
  };

  const comparedObjects = useMemo(
    () => (batchData ? batchData.combined_rows.filter((r) => compareRows.includes(r.Row)) : []),
    [batchData, compareRows]
  );

  const handleDownloadBatchPdf = async () => {
    if (!batchData) return;
    setPdfLoading(true);
    try {
      const blob = await downloadBatchPdf({
        source_filename: batchData.source_filename,
        total_molecules: batchData.total_molecules,
        valid_molecules: batchData.valid_molecules,
        invalid_molecules: batchData.invalid_molecules,
        processing_status: batchData.processing_status,
        invalid_rows: batchData.invalid_rows,
        combined_rows: batchData.combined_rows,
      });
      triggerBlobDownload(blob, "QDruGenius_Batch_Summary_Report.pdf");
      notify("success", "Downloaded batch summary PDF report.");
    } catch (err) {
      notify("error", extractApiError(err));
    } finally {
      setPdfLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Virtual Screening Workspace"
        subtitle="Upload CSV libraries with a SMILES column, run batch 22-endpoint screening, filter candidates, and export CSV/PDF reports."
        actions={
          <button
            type="button"
            onClick={handleDownloadSample}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
          >
            <Download className="h-4 w-4 text-electric-600" />
            Sample Library CSV
          </button>
        }
      />

      {/* Upload Box */}
      <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="flex flex-col gap-4 sm:flex-row sm:items-end sm:justify-between">
          <div className="flex-1">
            <label htmlFor="csv-upload" className="mb-1.5 block text-xs font-medium text-slate-700 dark:text-slate-300">
              Upload Molecular Library CSV (must contain a <code className="font-mono">SMILES</code> column)
            </label>
            <input
              id="csv-upload"
              type="file"
              accept=".csv,text/csv"
              onChange={(e) => setSelectedFile(e.target.files?.[0] || null)}
              className="block w-full rounded-lg border border-slate-300 bg-slate-50 px-3 py-2 text-xs text-slate-700 file:mr-3 file:rounded-md file:border-0 file:bg-electric-600 file:px-3 file:py-1.5 file:text-xs file:font-medium file:text-white hover:file:bg-electric-500 dark:border-slate-700 dark:bg-slate-950 dark:text-slate-300"
            />
            {selectedFile && (
              <p className="mt-1.5 text-xs text-slate-500">
                Selected: <span className="font-mono font-medium">{selectedFile.name}</span> (
                {(selectedFile.size / 1024).toFixed(1)} KB)
              </p>
            )}
          </div>
          <button
            type="button"
            disabled={loading || !selectedFile}
            onClick={handleRunScreening}
            className="inline-flex items-center justify-center gap-2 rounded-lg bg-electric-600 px-5 py-2.5 text-sm font-medium text-white shadow-sm hover:bg-electric-500 disabled:opacity-50"
          >
            <Upload className="h-4 w-4" />
            {loading ? "Screening Library..." : "Run Batch Screening"}
          </button>
        </div>
      </div>

      {loading && (
        <LoadingBanner message="Validating SMILES and executing batch CPU inference across 22 endpoints..." />
      )}
      {error && <ErrorAlert message={error} />}

      {!batchData && !loading && !error && (
        <EmptyState
          title="Upload a CSV library to begin virtual screening"
          description="Invalid SMILES rows are isolated and reported separately without halting valid candidates. Filter and prioritize candidates computationally across any of the 22 ADMET endpoints."
          icon={<Layers className="h-6 w-6" />}
        />
      )}

      {batchData && (
        <div className="space-y-6">
          {/* Summary KPIs */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard label="Total Molecules" value={batchData.total_molecules} accent="blue" />
            <StatCard label="Valid Screened" value={batchData.valid_molecules} accent="emerald" />
            <StatCard label="Invalid Rows" value={batchData.invalid_molecules} accent="cyan" />
            <StatCard label="Status" value={batchData.processing_status} accent="blue" />
          </div>

          {/* Invalid Molecules Panel */}
          {batchData.invalid_rows.length > 0 && (
            <div className="rounded-xl border border-amber-200 bg-amber-50/70 p-4 dark:border-amber-900 dark:bg-amber-950/30">
              <h3 className="text-sm font-semibold text-amber-900 dark:text-amber-200">
                Invalid Molecules Isolated ({batchData.invalid_rows.length})
              </h3>
              <div className="mt-2 max-h-40 overflow-y-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-amber-200 text-amber-800 dark:border-amber-800 dark:text-amber-300">
                      <th className="py-1.5 pr-3">Row</th>
                      <th className="py-1.5 pr-3">Input SMILES</th>
                      <th className="py-1.5 pr-3">Error Reason</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-amber-200/60 dark:divide-amber-900">
                    {batchData.invalid_rows.map((inv) => (
                      <tr key={inv.Row}>
                        <td className="py-1.5 pr-3 font-mono">{inv.Row}</td>
                        <td className="py-1.5 pr-3 font-mono">{inv.Input_SMILES || "(empty)"}</td>
                        <td className="py-1.5 pr-3">{inv.Error_Reason}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Research Filters & Computational Prioritization */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
              <div className="flex items-center gap-2">
                <Filter className="h-4 w-4 text-electric-600" />
                <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                  Candidate Filtering &amp; Computational Prioritization
                </h3>
              </div>
              <span className="text-xs text-slate-500">
                Showing {filteredRows.length} of {batchData.combined_rows.length} rows &middot; Ranking reflects computational prioritization for further research only.
              </span>
            </div>

            <div className="grid grid-cols-1 gap-3 sm:grid-cols-2 lg:grid-cols-4">
              <div>
                <label className="mb-1 block text-xs text-slate-500">Search Identifier / SMILES</label>
                <div className="relative">
                  <Search className="absolute left-2.5 top-2.5 h-3.5 w-3.5 text-slate-400" />
                  <input
                    type="text"
                    value={searchText}
                    onChange={(e) => setSearchText(e.target.value)}
                    placeholder="Filter text..."
                    className="w-full rounded-lg border border-slate-300 bg-white py-1.5 pl-8 pr-2.5 text-xs dark:border-slate-700 dark:bg-slate-950"
                  />
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs text-slate-500">Status &amp; Active Model</label>
                <div className="flex gap-2">
                  <select
                    value={statusFilter}
                    onChange={(e) => setStatusFilter(e.target.value as "All" | "Valid" | "Invalid")}
                    className="w-1/2 rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-950"
                  >
                    <option value="All">All Rows</option>
                    <option value="Valid">Valid Only</option>
                    <option value="Invalid">Invalid Only</option>
                  </select>
                  <select
                    value={modelFilter}
                    onChange={(e) => setModelFilter(e.target.value as "Classical" | "Hybrid")}
                    className="w-1/2 rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-950"
                  >
                    <option value="Hybrid">Hybrid Model</option>
                    <option value="Classical">Classical Model</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs text-slate-500">Classification Endpoint Filter</label>
                <div className="flex gap-2">
                  <select
                    value={clsEndpoint}
                    onChange={(e) => setClsEndpoint(e.target.value)}
                    className="w-2/3 rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-950"
                  >
                    <option value="All">All Cls Endpoints</option>
                    {clsEndpoints.map((ep) => (
                      <option key={ep.task_id} value={ep.task_id}>
                        {ep.name}
                      </option>
                    ))}
                  </select>
                  <select
                    value={clsLabelFilter}
                    onChange={(e) => setClsLabelFilter(e.target.value)}
                    disabled={clsEndpoint === "All"}
                    className="w-1/3 rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs disabled:opacity-50 dark:border-slate-700 dark:bg-slate-950"
                  >
                    <option value="All">Any</option>
                    <option value="Positive (1)">Pos (1)</option>
                    <option value="Negative (0)">Neg (0)</option>
                  </select>
                </div>
              </div>

              <div>
                <label className="mb-1 block text-xs text-slate-500">Min Cls Prob. / Prioritization Sort</label>
                <div className="flex gap-2">
                  <input
                    type="number"
                    step="0.05"
                    min="0"
                    max="1"
                    value={clsMinProb}
                    disabled={clsEndpoint === "All"}
                    onChange={(e) => setClsMinProb(e.target.value)}
                    placeholder="Min p"
                    className="w-1/3 rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs disabled:opacity-50 dark:border-slate-700 dark:bg-slate-950"
                  />
                  <select
                    value={sortByKey}
                    onChange={(e) => setSortByKey(e.target.value)}
                    className="w-2/3 rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-950"
                  >
                    <option value="Row">Sort: Upload Order</option>
                    {batchData.endpoints.map((ep) => {
                      const col =
                        ep.task_type === "classification"
                          ? `${ep.task_id}__${modelFilter}_Prob`
                          : `${ep.task_id}__${modelFilter}_Pred`;
                      return (
                        <option key={col} value={col}>
                          Sort: {ep.name} ({modelFilter})
                        </option>
                      );
                    })}
                  </select>
                </div>
              </div>
            </div>

            <div className="mt-3 grid grid-cols-1 gap-3 sm:grid-cols-4">
              <div className="sm:col-span-2">
                <label className="mb-1 block text-xs text-slate-500">Regression Endpoint Filter</label>
                <select
                  value={regEndpoint}
                  onChange={(e) => setRegEndpoint(e.target.value)}
                  className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-950"
                >
                  <option value="All">All Regression Endpoints</option>
                  {regEndpoints.map((ep) => (
                    <option key={ep.task_id} value={ep.task_id}>
                      {ep.name}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-500">Reg. Min Value</label>
                <input
                  type="number"
                  step="any"
                  disabled={regEndpoint === "All"}
                  value={regMinVal}
                  onChange={(e) => setRegMinVal(e.target.value)}
                  placeholder="Min"
                  className="w-full rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs disabled:opacity-50 dark:border-slate-700 dark:bg-slate-950"
                />
              </div>
              <div>
                <label className="mb-1 block text-xs text-slate-500">Reg. Max &amp; Sort Direction</label>
                <div className="flex gap-2">
                  <input
                    type="number"
                    step="any"
                    disabled={regEndpoint === "All"}
                    value={regMaxVal}
                    onChange={(e) => setRegMaxVal(e.target.value)}
                    placeholder="Max"
                    className="w-1/2 rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs disabled:opacity-50 dark:border-slate-700 dark:bg-slate-950"
                  />
                  <button
                    type="button"
                    onClick={() => setSortDesc((v) => !v)}
                    className="w-1/2 rounded-lg border border-slate-300 bg-slate-50 px-2 py-1.5 text-xs font-medium dark:border-slate-700 dark:bg-slate-800"
                  >
                    {sortDesc ? "Desc" : "Asc"}
                  </button>
                </div>
              </div>
            </div>
          </div>

          {/* Export Toolbar */}
          <div className="flex flex-wrap items-center gap-2.5">
            <button
              type="button"
              onClick={() => exportRowsToCsv(filteredRows, "qdrugenius_filtered_screening.csv")}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            >
              <FileSpreadsheet className="h-3.5 w-3.5 text-electric-600" />
              Export Filtered CSV ({filteredRows.length})
            </button>
            <button
              type="button"
              onClick={() => exportRowsToCsv(batchData.combined_rows, "qdrugenius_combined_screening.csv")}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            >
              <FileSpreadsheet className="h-3.5 w-3.5 text-qcyan-600" />
              Export Complete Combined CSV
            </button>
            <button
              type="button"
              disabled={pdfLoading}
              onClick={handleDownloadBatchPdf}
              className="inline-flex items-center gap-1.5 rounded-lg bg-navy-800 px-3.5 py-1.5 text-xs font-medium text-white hover:bg-navy-900 disabled:opacity-60"
            >
              <FileText className="h-3.5 w-3.5 text-qcyan-400" />
              {pdfLoading ? "Generating PDF..." : "Download Batch Summary PDF"}
            </button>
          </div>

          {/* Candidates Table */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <div className="mb-2 flex items-center justify-between">
              <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                Screening Candidates Table
              </h3>
              <span className="text-xs text-slate-500">
                Click a row to inspect all 22 endpoints; select up to 2 checkboxes to compare side by side.
              </span>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                    <th className="py-2 pr-2">Cmp</th>
                    <th className="py-2 pr-3 font-medium">Row</th>
                    <th className="py-2 pr-3 font-medium">Identifier</th>
                    <th className="py-2 pr-3 font-medium">Canonical SMILES</th>
                    <th className="py-2 pr-3 font-medium">Status</th>
                    <th className="py-2 pr-3 font-medium">AMES ({modelFilter})</th>
                    <th className="py-2 pr-3 font-medium">hERG ({modelFilter})</th>
                    <th className="py-2 pr-3 font-medium">Solubility ({modelFilter})</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {filteredRows.map((row) => (
                    <tr
                      key={row.Row}
                      onClick={() => setInspectedRow(row)}
                      className="cursor-pointer hover:bg-slate-50 dark:hover:bg-slate-800/50"
                    >
                      <td className="py-2 pr-2" onClick={(e) => e.stopPropagation()}>
                        <input
                          type="checkbox"
                          checked={compareRows.includes(row.Row)}
                          onChange={() => toggleCompare(row.Row)}
                          aria-label={`Select row ${row.Row} for comparison`}
                        />
                      </td>
                      <td className="py-2 pr-3 font-mono">{row.Row}</td>
                      <td className="py-2 pr-3 font-medium">{row.Identifier || "—"}</td>
                      <td className="max-w-xs truncate py-2 pr-3 font-mono">
                        {row.Canonical_SMILES || row.Input_SMILES}
                      </td>
                      <td className="py-2 pr-3">
                        <StatusBadge status={row.Status} />
                      </td>
                      <td className="py-2 pr-3 font-mono">
                        {row.Status === "Valid"
                          ? `${Number(row[`ames__${modelFilter}_Prob`]).toFixed(3)}`
                          : "—"}
                      </td>
                      <td className="py-2 pr-3 font-mono">
                        {row.Status === "Valid"
                          ? `${Number(row[`herg__${modelFilter}_Prob`]).toFixed(3)}`
                          : "—"}
                      </td>
                      <td className="py-2 pr-3 font-mono">
                        {row.Status === "Valid"
                          ? `${Number(row[`solubility_aqsoldb__${modelFilter}_Pred`]).toFixed(3)}`
                          : "—"}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>

          {/* Side-by-Side Two-Molecule Comparison */}
          {comparedObjects.length === 2 && (
            <div className="rounded-xl border border-electric-500/30 bg-white p-5 shadow-sm dark:border-electric-500/20 dark:bg-slate-900">
              <h3 className="mb-3 text-sm font-semibold text-slate-900 dark:text-slate-100">
                Pairwise Candidate Comparison ({modelFilter} Model): Row #{comparedObjects[0].Row} vs. Row #
                {comparedObjects[1].Row}
              </h3>
              <div className="max-h-72 overflow-y-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                      <th className="py-2 pr-3">Endpoint</th>
                      <th className="py-2 pr-3">Row #{comparedObjects[0].Row} ({comparedObjects[0].Identifier || "Mol A"})</th>
                      <th className="py-2 pr-3">Row #{comparedObjects[1].Row} ({comparedObjects[1].Identifier || "Mol B"})</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {batchData.endpoints.map((ep) => {
                      const key =
                        ep.task_type === "classification"
                          ? `${ep.task_id}__${modelFilter}_Prob`
                          : `${ep.task_id}__${modelFilter}_Pred`;
                      const v1 = comparedObjects[0][key];
                      const v2 = comparedObjects[1][key];
                      return (
                        <tr key={ep.task_id}>
                          <td className="py-1.5 pr-3 font-medium">{ep.name}</td>
                          <td className="py-1.5 pr-3 font-mono">
                            {v1 !== null && v1 !== undefined ? Number(v1).toFixed(4) : "—"}
                          </td>
                          <td className="py-1.5 pr-3 font-mono">
                            {v2 !== null && v2 !== undefined ? Number(v2).toFixed(4) : "—"}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Single Row 22-Endpoint Inspector */}
          {inspectedRow && inspectedRow.Status === "Valid" && (
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <h3 className="mb-3 text-sm font-semibold text-slate-900 dark:text-slate-100">
                Selected Molecule Inspection — Row #{inspectedRow.Row} (
                <span className="font-mono">{inspectedRow.Canonical_SMILES}</span>)
              </h3>
              <div className="max-h-72 overflow-y-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                      <th className="py-2 pr-3">Endpoint</th>
                      <th className="py-2 pr-3">Pillar</th>
                      <th className="py-2 pr-3">Type</th>
                      <th className="py-2 pr-3">Classical</th>
                      <th className="py-2 pr-3">Hybrid</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {batchData.endpoints.map((ep) => {
                      const isCls = ep.task_type === "classification";
                      const cStr = isCls
                        ? `${inspectedRow[`${ep.task_id}__Classical_Class`]} (${Number(
                            inspectedRow[`${ep.task_id}__Classical_Prob`]
                          ).toFixed(4)})`
                        : Number(inspectedRow[`${ep.task_id}__Classical_Pred`]).toFixed(4);
                      const hStr = isCls
                        ? `${inspectedRow[`${ep.task_id}__Hybrid_Class`]} (${Number(
                            inspectedRow[`${ep.task_id}__Hybrid_Prob`]
                          ).toFixed(4)})`
                        : Number(inspectedRow[`${ep.task_id}__Hybrid_Pred`]).toFixed(4);
                      return (
                        <tr key={ep.task_id}>
                          <td className="py-1.5 pr-3 font-medium">{ep.name}</td>
                          <td className="py-1.5 pr-3 text-slate-500">{ep.category}</td>
                          <td className="py-1.5 pr-3 text-slate-500">{ep.task_type}</td>
                          <td className="py-1.5 pr-3 font-mono">{cStr}</td>
                          <td className="py-1.5 pr-3 font-mono">{hStr}</td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            </div>
          )}
        </div>
      )}
    </div>
  );
};
