import React, { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { Activity, ArrowRight, Atom, Database, FlaskConical, Layers } from "lucide-react";
import {
  EmptyState,
  ErrorAlert,
  LoadingBanner,
  PageHeader,
  StatCard,
  StatusBadge,
} from "../components/UiPrimitives";
import { extractApiError, fetchDashboardSummary } from "../services/api";
import type { DashboardSummaryResponse } from "../types/admet";

export const DashboardPage: React.FC = () => {
  const [data, setData] = useState<DashboardSummaryResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const navigate = useNavigate();

  const load = () => {
    setLoading(true);
    setError(null);
    fetchDashboardSummary()
      .then((res) => setData(res))
      .catch((err) => setError(extractApiError(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const readyChecks = data?.system_status.filter((c) => c.Status === "Ready").length ?? 0;
  const totalChecks = data?.system_status.length ?? 0;

  return (
    <div className="space-y-6">
      <PageHeader
        title="Q-DruGenius Research Workspace"
        subtitle="Intelligent Molecular Screening Through Classical and Quantum-Enhanced Machine Learning."
        actions={
          <>
            <button
              type="button"
              onClick={() => navigate("/explorer")}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              <Atom className="h-4 w-4 text-electric-600" />
              Molecule Explorer
            </button>
            <button
              type="button"
              onClick={() => navigate("/screening")}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200 dark:hover:bg-slate-800"
            >
              <Layers className="h-4 w-4 text-qcyan-600" />
              Virtual Screening
            </button>
            <button
              type="button"
              onClick={() => navigate("/predict")}
              className="inline-flex items-center gap-1.5 rounded-lg bg-electric-600 px-3.5 py-2 text-xs font-medium text-white shadow-sm hover:bg-electric-500"
            >
              <FlaskConical className="h-4 w-4" />
              Run ADMET Prediction
            </button>
          </>
        }
      />

      {loading && <LoadingBanner message="Loading live workspace statistics from FastAPI backend..." />}
      {error && <ErrorAlert message={error} onRetry={load} />}

      {data && (
        <>
          {/* Real Activity & Architecture KPIs */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              label="Prediction Records"
              value={data.summary.total_records}
              hint={`${data.summary.successful_endpoint_outputs} endpoint outputs stored in SQLite`}
              accent="blue"
              icon={<Database className="h-4 w-4" />}
            />
            <StatCard
              label="Unique Molecules"
              value={data.summary.unique_molecules}
              hint="Distinct canonical SMILES analyzed"
              accent="cyan"
              icon={<Atom className="h-4 w-4" />}
            />
            <StatCard
              label="ADMET Task Coverage"
              value="22"
              hint="13 classification + 9 regression endpoints"
              accent="blue"
              icon={<FlaskConical className="h-4 w-4" />}
            />
            <StatCard
              label="System Readiness"
              value={`${readyChecks}/${totalChecks}`}
              hint="Checkpoints, scalers & SQLite health"
              accent="emerald"
              icon={<Activity className="h-4 w-4" />}
            />
          </div>

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            {/* Platform Introduction & Quick Launch */}
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-2">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
                  Quantum-Enhanced Multi-Task ADMET Platform
                </h2>
                <span className="rounded-full bg-qcyan-500/10 px-2.5 py-0.5 font-mono text-xs font-medium text-qcyan-600 dark:text-qcyan-400">
                  TDC Benchmark
                </span>
              </div>
              <p className="mt-2 text-sm leading-relaxed text-slate-600 dark:text-slate-300">
                Q-DruGenius evaluates candidate molecules across <strong>Absorption, Distribution, Metabolism, Excretion, and Toxicity</strong> endpoints using two trained multi-task PyTorch models: a 2056-feature classical baseline (<code>ClassicalADMET</code>) and an 8-qubit, 2-layer variational quantum-classical model (<code>HybridQuantumADMET</code>) simulated via PennyLane on CPU.
              </p>

              <div className="mt-4 grid grid-cols-1 gap-3 sm:grid-cols-2">
                <button
                  type="button"
                  onClick={() => navigate("/predict")}
                  className="group flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50/70 p-3.5 text-left transition hover:border-electric-500/50 hover:bg-electric-500/5 dark:border-slate-800 dark:bg-slate-800/40"
                >
                  <div>
                    <div className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                      Single-Molecule Analysis
                    </div>
                    <div className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                      Validate SMILES, compare 22 endpoints &amp; export PDF
                    </div>
                  </div>
                  <ArrowRight className="h-4 w-4 text-slate-400 transition group-hover:translate-x-0.5 group-hover:text-electric-600" />
                </button>

                <button
                  type="button"
                  onClick={() => navigate("/screening")}
                  className="group flex items-center justify-between rounded-lg border border-slate-200 bg-slate-50/70 p-3.5 text-left transition hover:border-qcyan-500/50 hover:bg-qcyan-500/5 dark:border-slate-800 dark:bg-slate-800/40"
                >
                  <div>
                    <div className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                      Library Virtual Screening
                    </div>
                    <div className="mt-0.5 text-xs text-slate-500 dark:text-slate-400">
                      Upload CSV libraries, filter candidates &amp; export CSV/PDF
                    </div>
                  </div>
                  <ArrowRight className="h-4 w-4 text-slate-400 transition group-hover:translate-x-0.5 group-hover:text-qcyan-600" />
                </button>
              </div>
            </div>

            {/* Model Architecture & System Summary */}
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <div className="flex items-center justify-between">
                <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
                  Model &amp; Runtime Status
                </h2>
                <button
                  type="button"
                  onClick={() => navigate("/status")}
                  className="text-xs font-medium text-electric-600 hover:underline dark:text-electric-400"
                >
                  Full Diagnostics
                </button>
              </div>
              <dl className="mt-3 space-y-2 text-xs">
                <div className="flex justify-between border-b border-slate-100 pb-1.5 dark:border-slate-800">
                  <dt className="text-slate-500">Classical Input Dim</dt>
                  <dd className="font-mono font-medium">2056 (2048 FP + 8 desc)</dd>
                </div>
                <div className="flex justify-between border-b border-slate-100 pb-1.5 dark:border-slate-800">
                  <dt className="text-slate-500">Quantum Circuit</dt>
                  <dd className="font-mono font-medium">8 qubits &middot; 2 layers (RY/Rot/CNOT)</dd>
                </div>
                <div className="flex justify-between border-b border-slate-100 pb-1.5 dark:border-slate-800">
                  <dt className="text-slate-500">Training Snapshot</dt>
                  <dd className="font-mono font-medium">32,384 molecules</dd>
                </div>
                <div className="flex justify-between pb-1">
                  <dt className="text-slate-500">Validation Split</dt>
                  <dd className="font-mono font-medium">8,046 molecules</dd>
                </div>
              </dl>
              <div className="mt-3 space-y-1.5">
                {data.system_status.slice(0, 4).map((item) => (
                  <div key={item.Component} className="flex items-center justify-between text-xs">
                    <span className="truncate text-slate-600 dark:text-slate-300">{item.Component}</span>
                    <StatusBadge status={item.Status} />
                  </div>
                ))}
              </div>
            </div>
          </div>

          {/* Recent Experiments from Real SQLite History */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <div className="mb-4 flex items-center justify-between">
              <div>
                <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
                  Recent Saved Experiments
                </h2>
                <p className="text-xs text-slate-500 dark:text-slate-400">
                  Live records retrieved from local SQLite prediction history.
                </p>
              </div>
              {data.recent_experiments.length > 0 && (
                <button
                  type="button"
                  onClick={() => navigate("/history")}
                  className="text-xs font-medium text-electric-600 hover:underline dark:text-electric-400"
                >
                  View All History
                </button>
              )}
            </div>

            {data.recent_experiments.length === 0 ? (
              <EmptyState
                title="No saved experiments yet"
                description="Run a single-molecule ADMET prediction to validate your first compound and record all 22 Classical and Hybrid endpoints here."
                action={
                  <button
                    type="button"
                    onClick={() => navigate("/predict")}
                    className="rounded-lg bg-electric-600 px-4 py-2 text-xs font-medium text-white hover:bg-electric-500"
                  >
                    Start Molecular Analysis
                  </button>
                }
              />
            ) : (
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800 dark:text-slate-400">
                      <th className="py-2.5 pr-4 font-medium">Record ID</th>
                      <th className="py-2.5 pr-4 font-medium">Molecule</th>
                      <th className="py-2.5 pr-4 font-medium">Canonical SMILES</th>
                      <th className="py-2.5 pr-4 font-medium">Cls Positive (C / H)</th>
                      <th className="py-2.5 pr-4 font-medium">Timestamp</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {data.recent_experiments.map((row) => (
                      <tr
                        key={row.Record_ID}
                        onClick={() => navigate(`/history?record=${encodeURIComponent(row.Record_ID)}`)}
                        className="cursor-pointer transition hover:bg-slate-50 dark:hover:bg-slate-800/50"
                      >
                        <td className="py-2.5 pr-4 font-mono font-medium text-electric-600 dark:text-electric-400">
                          {row.Record_ID}
                        </td>
                        <td className="py-2.5 pr-4 font-medium text-slate-900 dark:text-slate-100">
                          {row.Molecule_Name}
                        </td>
                        <td className="max-w-xs truncate py-2.5 pr-4 font-mono text-slate-600 dark:text-slate-300">
                          {row.Canonical_SMILES}
                        </td>
                        <td className="py-2.5 pr-4 font-mono">
                          {row.Classical_Positive_Endpoints}/13 &middot; {row.Hybrid_Positive_Endpoints}/13
                        </td>
                        <td className="py-2.5 pr-4 text-slate-500">{row.Timestamp}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
};
