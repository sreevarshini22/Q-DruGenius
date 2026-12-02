import React, { useEffect, useMemo, useState } from "react";
import { BarChart3, FileSpreadsheet } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Scatter,
  ScatterChart,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { EmptyState, ErrorAlert, LoadingBanner, PageHeader, StatCard } from "../components/UiPrimitives";
import { useToast } from "../context/ToastContext";
import { extractApiError, fetchDashboardSummary } from "../services/api";
import type { DashboardSummaryResponse } from "../types/admet";
import { exportRowsToCsv } from "../utils/export";

export const AnalyticsPage: React.FC = () => {
  const [data, setData] = useState<DashboardSummaryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [moleculeFilter, setMoleculeFilter] = useState("");
  const [startDate, setStartDate] = useState("");
  const [endDate, setEndDate] = useState("");
  const [selectedEndpoint, setSelectedEndpoint] = useState("");
  const { notify } = useToast();

  const loadAnalytics = () => {
    setLoading(true);
    setError(null);
    fetchDashboardSummary({
      molecule: moleculeFilter.trim() || undefined,
      start_date: startDate || undefined,
      end_date: endDate || undefined,
    })
      .then((res) => {
        setData(res);
        if (res.endpoints_rows.length > 0 && !selectedEndpoint) {
          setSelectedEndpoint(res.endpoints_rows[0].Endpoint);
        }
      })
      .catch((err) => setError(extractApiError(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    loadAnalytics();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  const clsMeanByEndpoint = useMemo(() => {
    if (!data) return [];
    const clsRows = data.endpoints_rows.filter((r) => r.Task_Type === "Classification");
    const grouped = new Map<string, { cSum: number; hSum: number; count: number }>();
    for (const r of clsRows) {
      const prev = grouped.get(r.Endpoint) || { cSum: 0, hSum: 0, count: 0 };
      grouped.set(r.Endpoint, {
        cSum: prev.cSum + r.Classical_Value,
        hSum: prev.hSum + r.Hybrid_Value,
        count: prev.count + 1,
      });
    }
    return Array.from(grouped.entries()).map(([endpoint, v]) => ({
      endpoint,
      Classical: Number((v.cSum / v.count).toFixed(4)),
      Hybrid: Number((v.hSum / v.count).toFixed(4)),
    }));
  }, [data]);

  const clsDistribution = useMemo(() => {
    if (!data) return [];
    const clsRows = data.endpoints_rows.filter((r) => r.Task_Type === "Classification");
    let cPos = 0;
    let cNeg = 0;
    let hPos = 0;
    let hNeg = 0;
    for (const r of clsRows) {
      if (r.Classical_Label === "Positive (1)") cPos++;
      else cNeg++;
      if (r.Hybrid_Label === "Positive (1)") hPos++;
      else hNeg++;
    }
    return [
      { label: "Positive (1)", Classical: cPos, Hybrid: hPos },
      { label: "Negative (0)", Classical: cNeg, Hybrid: hNeg },
    ];
  }, [data]);

  const timelineData = useMemo(() => {
    if (!data) return [];
    const counts = new Map<string, number>();
    for (const r of data.overview_rows) {
      const d = String(r.Date || "");
      counts.set(d, (counts.get(d) || 0) + 1);
    }
    return Array.from(counts.entries())
      .sort(([a], [b]) => a.localeCompare(b))
      .map(([date, predictions]) => ({ date, predictions }));
  }, [data]);

  const regScatterData = useMemo(() => {
    if (!data) return [];
    return data.endpoints_rows
      .filter((r) => r.Task_Type === "Regression")
      .map((r) => ({
        Classical: r.Classical_Value,
        Hybrid: r.Hybrid_Value,
        endpoint: r.Endpoint,
      }));
  }, [data]);

  const endpointOptions = useMemo(() => {
    if (!data) return [];
    return Array.from(new Set(data.endpoints_rows.map((r) => r.Endpoint)));
  }, [data]);

  const endpointCompareSeries = useMemo(() => {
    if (!data || !selectedEndpoint) return [];
    return data.endpoints_rows
      .filter((r) => r.Endpoint === selectedEndpoint)
      .map((r) => ({
        molecule: r.Display_Label.slice(0, 18),
        Classical: r.Classical_Value,
        Hybrid: r.Hybrid_Value,
      }));
  }, [data, selectedEndpoint]);

  return (
    <div className="space-y-6">
      <PageHeader
        title="Research Analytics"
        subtitle="Explore historical ADMET prediction distributions, endpoint-wise comparisons, and screening activity from local SQLite storage."
        actions={
          data &&
          data.endpoints_rows.length > 0 && (
            <button
              type="button"
              onClick={() => {
                exportRowsToCsv(data.endpoints_rows, "qdrugenius_research_analytics.csv");
                notify("success", "Exported filtered research analytics CSV.");
              }}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            >
              <FileSpreadsheet className="h-4 w-4 text-electric-600" />
              Export Analytics CSV
            </button>
          )
        }
      />

      {/* Filters */}
      <div className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm dark:border-slate-800 dark:bg-slate-900">
        <div className="grid grid-cols-1 gap-3 sm:grid-cols-4">
          <div className="sm:col-span-2">
            <label className="mb-1 block text-xs text-slate-500">Filter by Molecule Name / SMILES</label>
            <input
              type="text"
              value={moleculeFilter}
              onChange={(e) => setMoleculeFilter(e.target.value)}
              placeholder="e.g., Aspirin"
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-950"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-500">Start Date</label>
            <input
              type="date"
              value={startDate}
              onChange={(e) => setStartDate(e.target.value)}
              className="w-full rounded-lg border border-slate-300 bg-white px-2.5 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-950"
            />
          </div>
          <div>
            <label className="mb-1 block text-xs text-slate-500">End Date &amp; Update</label>
            <div className="flex gap-2">
              <input
                type="date"
                value={endDate}
                onChange={(e) => setEndDate(e.target.value)}
                className="w-2/3 rounded-lg border border-slate-300 bg-white px-2 py-1.5 text-xs dark:border-slate-700 dark:bg-slate-950"
              />
              <button
                type="button"
                onClick={loadAnalytics}
                className="w-1/3 rounded-lg bg-electric-600 px-2.5 py-1.5 text-xs font-medium text-white hover:bg-electric-500"
              >
                Apply
              </button>
            </div>
          </div>
        </div>
      </div>

      {loading && <LoadingBanner message="Aggregating SQLite prediction analytics..." />}
      {error && <ErrorAlert message={error} onRetry={loadAnalytics} />}

      {data && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
            <StatCard label="Analyzed Records" value={data.summary.total_records} accent="blue" />
            <StatCard label="Unique Molecules" value={data.summary.unique_molecules} accent="cyan" />
            <StatCard label="Endpoint Predictions" value={data.summary.successful_endpoint_outputs} accent="blue" />
            <StatCard label="Tasks (Cls / Reg)" value="13 / 9" accent="cyan" />
          </div>

          {data.endpoints_rows.length === 0 ? (
            <EmptyState
              title="No stored analytics for current filters"
              description="Prediction charts populate from real saved experiments in SQLite. Run single-molecule predictions or clear date/molecule filters."
              icon={<BarChart3 className="h-6 w-6" />}
            />
          ) : (
            <div className="space-y-6">
              <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
                <h3 className="mb-3 text-sm font-semibold text-slate-900 dark:text-slate-100">
                  Mean Classical vs. Hybrid Probabilities Across 13 Classification Endpoints
                </h3>
                <div className="h-72 w-full">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={clsMeanByEndpoint} margin={{ top: 5, right: 20, left: 0, bottom: 60 }}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                      <XAxis dataKey="endpoint" angle={-30} textAnchor="end" interval={0} tick={{ fontSize: 10 }} />
                      <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                      <Tooltip />
                      <Legend verticalAlign="top" height={28} />
                      <Bar dataKey="Classical" fill="#1D4ED8" radius={[3, 3, 0, 0]} />
                      <Bar dataKey="Hybrid" fill="#0891B2" radius={[3, 3, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
                  <h3 className="mb-3 text-sm font-semibold text-slate-900 dark:text-slate-100">
                    Classification Label Distribution (Threshold 0.50)
                  </h3>
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={clsDistribution}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="label" tick={{ fontSize: 11 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey="Classical" fill="#1D4ED8" radius={[3, 3, 0, 0]} />
                        <Bar dataKey="Hybrid" fill="#0891B2" radius={[3, 3, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
                  <h3 className="mb-3 text-sm font-semibold text-slate-900 dark:text-slate-100">
                    Prediction History Over Time
                  </h3>
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={timelineData}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="date" tick={{ fontSize: 11 }} />
                        <YAxis allowDecimals={false} tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Bar dataKey="predictions" fill="#2563EB" radius={[4, 4, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>

              <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
                  <h3 className="mb-3 text-sm font-semibold text-slate-900 dark:text-slate-100">
                    Regression Scatter: Classical vs. Hybrid (TDC Target Scale)
                  </h3>
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <ScatterChart>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis type="number" dataKey="Classical" name="Classical" tick={{ fontSize: 11 }} />
                        <YAxis type="number" dataKey="Hybrid" name="Hybrid" tick={{ fontSize: 11 }} />
                        <Tooltip cursor={{ strokeDasharray: "3 3" }} />
                        <Scatter name="Regression Outputs" data={regScatterData} fill="#0891B2" />
                      </ScatterChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
                  <div className="mb-3 flex flex-wrap items-center justify-between gap-2">
                    <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                      Endpoint-Wise Molecule Comparison
                    </h3>
                    <select
                      value={selectedEndpoint}
                      onChange={(e) => setSelectedEndpoint(e.target.value)}
                      className="rounded-lg border border-slate-300 bg-white px-2.5 py-1 text-xs dark:border-slate-700 dark:bg-slate-950"
                    >
                      {endpointOptions.map((ep) => (
                        <option key={ep} value={ep}>
                          {ep}
                        </option>
                      ))}
                    </select>
                  </div>
                  <div className="h-64 w-full">
                    <ResponsiveContainer width="100%" height="100%">
                      <BarChart data={endpointCompareSeries}>
                        <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                        <XAxis dataKey="molecule" tick={{ fontSize: 10 }} />
                        <YAxis tick={{ fontSize: 11 }} />
                        <Tooltip />
                        <Legend />
                        <Bar dataKey="Classical" fill="#1D4ED8" radius={[3, 3, 0, 0]} />
                        <Bar dataKey="Hybrid" fill="#0891B2" radius={[3, 3, 0, 0]} />
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>
              </div>
            </div>
          )}
        </>
      )}
    </div>
  );
};
