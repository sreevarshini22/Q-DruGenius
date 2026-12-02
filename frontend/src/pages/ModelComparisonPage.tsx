import React, { useEffect, useState } from "react";
import { Cpu, GitCompareArrows, Layers } from "lucide-react";
import {
  Bar,
  BarChart,
  CartesianGrid,
  Legend,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";
import { ErrorAlert, LoadingBanner, PageHeader, StatCard } from "../components/UiPrimitives";
import { extractApiError, fetchModelComparison } from "../services/api";
import type { ModelComparisonResponse } from "../types/admet";

export const ModelComparisonPage: React.FC = () => {
  const [data, setData] = useState<ModelComparisonResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const load = () => {
    setLoading(true);
    setError(null);
    fetchModelComparison()
      .then((res) => setData(res))
      .catch((err) => setError(extractApiError(err)))
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    load();
  }, []);

  const clsMacroChart = data
    ? ["Accuracy", "Precision", "Recall", "F1", "ROC_AUC"].map((metric) => {
        const cls = data.metrics.classification_macro.find((r) => r.Model === "Classical");
        const hyb = data.metrics.classification_macro.find((r) => r.Model === "Hybrid");
        return {
          metric,
          Classical: cls ? cls[metric as keyof typeof cls] : 0,
          Hybrid: hyb ? hyb[metric as keyof typeof hyb] : 0,
        };
      })
    : [];

  return (
    <div className="space-y-6">
      <PageHeader
        title="Model Intelligence & Comparison"
        subtitle="Architectural comparison and verified held-out validation metrics (8,046 molecules) for ClassicalADMET vs. HybridQuantumADMET."
      />

      {loading && <LoadingBanner message="Loading verified model comparison metrics..." />}
      {error && <ErrorAlert message={error} onRetry={load} />}

      {data && (
        <>
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              label="Classical Input Features"
              value={data.project_stats.input_features}
              hint="2048 Morgan FP (r=2) + 8 RDKit desc."
              accent="blue"
            />
            <StatCard
              label="Quantum Circuit"
              value={`${data.project_stats.qubits}q / ${data.project_stats.quantum_layers}L`}
              hint="RY AngleEmbedding, Rot, Ring CNOT, Pauli-Z"
              accent="cyan"
              icon={<Cpu className="h-4 w-4" />}
            />
            <StatCard
              label="Unified Training Molecules"
              value={data.metrics.unified_dataset_molecules.toLocaleString()}
              hint={`${data.metrics.observed_labels.toLocaleString()} observed labels`}
              accent="blue"
            />
            <StatCard
              label="Validation Molecules"
              value={data.metrics.validation_molecules.toLocaleString()}
              hint="Held-out split (random_state=42)"
              accent="cyan"
              icon={<Layers className="h-4 w-4" />}
            />
          </div>

          <div className="rounded-xl border border-electric-500/30 bg-electric-500/5 px-4 py-3 text-xs leading-relaxed text-slate-700 dark:text-slate-300">
            <strong>Validation Scope &amp; Quantum Simulation Note:</strong> {data.metrics.note}{" "}
            {data.quantum_simulation_note}
          </div>

          {/* Architecture Cards */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            {Object.entries(data.architectures).map(([name, info]) => (
              <div
                key={name}
                className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
              >
                <div className="mb-3 flex items-center gap-2">
                  <GitCompareArrows className="h-4 w-4 text-electric-600" />
                  <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">{name}</h2>
                </div>
                <dl className="space-y-2 text-xs">
                  {Object.entries(info).map(([k, v]) => (
                    <div key={k} className="flex justify-between gap-4 border-b border-slate-100 pb-1.5 dark:border-slate-800">
                      <dt className="capitalize text-slate-500">{k.replace(/_/g, " ")}</dt>
                      <dd className="text-right font-mono font-medium text-slate-800 dark:text-slate-200">{v}</dd>
                    </div>
                  ))}
                </dl>
              </div>
            ))}
          </div>

          {/* Classification Macro Chart + Table */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-2">
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <h3 className="mb-1 text-sm font-semibold text-slate-900 dark:text-slate-100">
                Classification Macro Validation Metrics (13 Tasks)
              </h3>
              <p className="mb-3 text-xs text-slate-500">Default sigmoid threshold 0.50 on held-out validation split.</p>
              <div className="h-64 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={clsMacroChart}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="metric" tick={{ fontSize: 11 }} />
                    <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend />
                    <Bar dataKey="Classical" fill="#1D4ED8" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="Hybrid" fill="#0891B2" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>

            <div className="space-y-4 rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <div>
                <h3 className="mb-2 text-sm font-semibold text-slate-900 dark:text-slate-100">
                  Classification Macro Summary
                </h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                        <th className="py-1.5 pr-2">Model</th>
                        <th className="py-1.5 pr-2">Accuracy</th>
                        <th className="py-1.5 pr-2">Precision</th>
                        <th className="py-1.5 pr-2">Recall</th>
                        <th className="py-1.5 pr-2">F1</th>
                        <th className="py-1.5 pr-2">ROC-AUC</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {data.metrics.classification_macro.map((r) => (
                        <tr key={r.Model}>
                          <td className="py-2 pr-2 font-semibold">{r.Model}</td>
                          <td className="py-2 pr-2 font-mono">{r.Accuracy.toFixed(4)}</td>
                          <td className="py-2 pr-2 font-mono">{r.Precision.toFixed(4)}</td>
                          <td className="py-2 pr-2 font-mono">{r.Recall.toFixed(4)}</td>
                          <td className="py-2 pr-2 font-mono">{r.F1.toFixed(4)}</td>
                          <td className="py-2 pr-2 font-mono">{r.ROC_AUC.toFixed(4)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>

              <div>
                <h3 className="mb-2 text-sm font-semibold text-slate-900 dark:text-slate-100">
                  Regression Macro Summary (9 Tasks, Unscaled TDC Scale)
                </h3>
                <div className="overflow-x-auto">
                  <table className="w-full text-left text-xs">
                    <thead>
                      <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                        <th className="py-1.5 pr-2">Model</th>
                        <th className="py-1.5 pr-2">MAE</th>
                        <th className="py-1.5 pr-2">RMSE</th>
                        <th className="py-1.5 pr-2">R&sup2;</th>
                      </tr>
                    </thead>
                    <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                      {data.metrics.regression_macro.map((r) => (
                        <tr key={r.Model}>
                          <td className="py-2 pr-2 font-semibold">{r.Model}</td>
                          <td className="py-2 pr-2 font-mono">{r.MAE.toFixed(4)}</td>
                          <td className="py-2 pr-2 font-mono">{r.RMSE.toFixed(4)}</td>
                          <td className="py-2 pr-2 font-mono">{r.R2.toFixed(4)}</td>
                        </tr>
                      ))}
                    </tbody>
                  </table>
                </div>
              </div>
            </div>
          </div>

          {/* Task-wise Regression & Win/Loss Counts */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <h3 className="mb-3 text-sm font-semibold text-slate-900 dark:text-slate-100">
              Verified Task-Wise Regression Validation Metrics (Original TDC Units)
            </h3>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                    <th className="py-2 pr-3">Task</th>
                    <th className="py-2 pr-3">Samples</th>
                    <th className="py-2 pr-3">MAE (C / H)</th>
                    <th className="py-2 pr-3">RMSE (C / H)</th>
                    <th className="py-2 pr-3">R&sup2; (C / H)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {data.metrics.regression_taskwise.map((row) => (
                    <tr key={String(row.Task)}>
                      <td className="py-2 pr-3 font-mono font-medium">{row.Task}</td>
                      <td className="py-2 pr-3 font-mono">{row.Samples}</td>
                      <td className="py-2 pr-3 font-mono">
                        {Number(row.MAE_Classical).toFixed(4)} / {Number(row.MAE_Hybrid).toFixed(4)}
                      </td>
                      <td className="py-2 pr-3 font-mono">
                        {Number(row.RMSE_Classical).toFixed(4)} / {Number(row.RMSE_Hybrid).toFixed(4)}
                      </td>
                      <td className="py-2 pr-3 font-mono">
                        {Number(row.R2_Classical).toFixed(4)} / {Number(row.R2_Hybrid).toFixed(4)}
                      </td>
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
