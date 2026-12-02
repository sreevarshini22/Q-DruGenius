import React, { useEffect, useState } from "react";
import { Activity, RefreshCw } from "lucide-react";
import { ErrorAlert, LoadingBanner, PageHeader, StatCard, StatusBadge } from "../components/UiPrimitives";
import { extractApiError, fetchSystemStatus } from "../services/api";
import type { SystemStatusResponse } from "../types/admet";

export const SystemStatusPage: React.FC = () => {
  const [status, setStatus] = useState<SystemStatusResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    fetchSystemStatus()
      .then((res) => setStatus(res))
      .catch((err) => setError(extractApiError(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  return (
    <div className="space-y-6">
      <PageHeader
        title="System Status & Monitoring"
        subtitle="Operational diagnostics for FastAPI backend, trained checkpoints, preprocessing scalers, RDKit, SQLite, and CPU inference."
        actions={
          <button
            type="button"
            onClick={load}
            disabled={loading}
            className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
          >
            <RefreshCw className={`h-3.5 w-3.5 ${loading ? "animate-spin" : ""}`} />
            Refresh Checks
          </button>
        }
      />

      {loading && <LoadingBanner message="Running live backend readiness checks..." />}
      {error && <ErrorAlert message={error} onRetry={load} />}

      {status && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-3">
            <StatCard
              label="Overall Operational State"
              value={status.overall_status}
              hint={status.execution_mode}
              accent="emerald"
              icon={<Activity className="h-4 w-4" />}
            />
            <StatCard
              label="Health Checks Passed"
              value={`${status.ready_checks} / ${status.total_checks}`}
              hint="Models, scalers, SQLite & engine"
              accent="blue"
            />
            <StatCard
              label="ADMET Endpoint Count"
              value={status.project_stats.admet_tasks}
              hint={`${status.project_stats.classification_tasks} classification + ${status.project_stats.regression_tasks} regression`}
              accent="cyan"
            />
          </div>

          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <h2 className="mb-3 text-base font-semibold text-slate-900 dark:text-slate-100">
              Component Health Matrix
            </h2>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                    <th className="py-2 pr-4 font-medium">Component</th>
                    <th className="py-2 pr-4 font-medium">Status</th>
                    <th className="py-2 pr-4 font-medium">Operational Details</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {status.checks.map((chk) => (
                    <tr key={chk.Component}>
                      <td className="py-2.5 pr-4 font-medium text-slate-900 dark:text-slate-100">
                        {chk.Component}
                      </td>
                      <td className="py-2.5 pr-4">
                        <StatusBadge status={chk.Status} />
                      </td>
                      <td className="py-2.5 pr-4 text-slate-600 dark:text-slate-300">{chk.Details}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </>
      )}
    </div>
  );
};
