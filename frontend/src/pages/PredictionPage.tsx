import React, { useEffect, useMemo, useState } from "react";
import { useSearchParams } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { Download, FileSpreadsheet, FileText, FlaskConical } from "lucide-react";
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
import {
  EmptyState,
  ErrorAlert,
  LoadingBanner,
  MoleculeStructureViewer,
  PageHeader,
  StatCard,
  StatusBadge,
} from "../components/UiPrimitives";
import { useToast } from "../context/ToastContext";
import {
  downloadRecordPdf,
  downloadSinglePdfBySmiles,
  extractApiError,
  predictSingleMolecule,
} from "../services/api";
import type { SinglePredictResponse } from "../types/admet";
import {
  ADMET_PILLARS,
  EXAMPLE_MOLECULES,
  exportRowsToCsv,
  sanitizeSlug,
  triggerBlobDownload,
} from "../utils/export";

const predictSchema = z.object({
  moleculeName: z.string().max(200, "Name must be 200 characters or fewer"),
  smiles: z
    .string()
    .trim()
    .min(1, "Please enter a SMILES string.")
    .refine((val) => !/\s/.test(val), "SMILES strings cannot contain whitespace."),
});

type PredictFormValues = z.infer<typeof predictSchema>;

export const PredictionPage: React.FC = () => {
  const [searchParams] = useSearchParams();
  const [prediction, setPrediction] = useState<SinglePredictResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const [activePillar, setActivePillar] = useState<string>("All");
  const { notify } = useToast();

  const initialSmiles = searchParams.get("smiles") || "";
  const initialName = searchParams.get("name") || "";

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<PredictFormValues>({
    resolver: zodResolver(predictSchema),
    defaultValues: { moleculeName: initialName, smiles: initialSmiles },
  });

  useEffect(() => {
    if (initialSmiles) setValue("smiles", initialSmiles);
    if (initialName) setValue("moleculeName", initialName);
  }, [initialSmiles, initialName, setValue]);

  const onSubmit = async (values: PredictFormValues) => {
    setLoading(true);
    setApiError(null);
    const idempotencyKey = `${Date.now()}-${Math.random().toString(36).slice(2, 9)}`;
    try {
      const res = await predictSingleMolecule({
        smiles: values.smiles,
        molecule_name: values.moleculeName,
        save_to_history: true,
        idempotency_key: idempotencyKey,
      });
      setPrediction(res);
      notify(
        "success",
        res.record_id
          ? `22 ADMET endpoints predicted and saved (${res.record_id}).`
          : "22 ADMET endpoints predicted."
      );
    } catch (err) {
      setPrediction(null);
      const msg = extractApiError(err);
      setApiError(msg);
      notify("error", msg);
    } finally {
      setLoading(false);
    }
  };

  const filteredCls = useMemo(() => {
    if (!prediction) return [];
    if (activePillar === "All") return prediction.classification_results;
    return prediction.classification_results.filter((r) => r.pillar === activePillar);
  }, [prediction, activePillar]);

  const filteredReg = useMemo(() => {
    if (!prediction) return [];
    if (activePillar === "All") return prediction.regression_results;
    return prediction.regression_results.filter((r) => r.pillar === activePillar);
  }, [prediction, activePillar]);

  const clsChartData = useMemo(
    () =>
      filteredCls.map((r) => ({
        name: r.task_id,
        Classical: r.classical_probability,
        Hybrid: r.hybrid_probability,
      })),
    [filteredCls]
  );

  const handleExportCsv = () => {
    if (!prediction) return;
    const rows = [
      ...prediction.classification_results.map((c) => ({
        Index: c.index,
        Task_ID: c.task_id,
        Endpoint: c.endpoint,
        ADMET_Pillar: c.pillar,
        Task_Type: "Classification",
        Classical_Output: `${c.classical_prediction} (p=${c.classical_probability.toFixed(4)})`,
        Hybrid_Output: `${c.hybrid_prediction} (p=${c.hybrid_probability.toFixed(4)})`,
        Difference_Hybrid_Minus_Classical: c.probability_difference,
        Scale_or_Unit: "Binary (Sigmoid Prob., threshold 0.50)",
      })),
      ...prediction.regression_results.map((r) => ({
        Index: r.index,
        Task_ID: r.task_id,
        Endpoint: r.endpoint,
        ADMET_Pillar: r.pillar,
        Task_Type: "Regression",
        Classical_Output: r.classical_prediction,
        Hybrid_Output: r.hybrid_prediction,
        Difference_Hybrid_Minus_Classical: r.prediction_difference,
        Scale_or_Unit: r.unit,
      })),
    ];
    const slug = sanitizeSlug(prediction.molecule.molecule_name || prediction.molecule.formula || "molecule");
    exportRowsToCsv(rows, `QDruGenius_${slug}_22ADMET.csv`);
    notify("success", "Exported 22-endpoint CSV file.");
  };

  const handleDownloadPdf = async () => {
    if (!prediction) return;
    setDownloadingPdf(true);
    try {
      const blob = prediction.record_id
        ? await downloadRecordPdf(prediction.record_id)
        : await downloadSinglePdfBySmiles(
            prediction.molecule.canonical_smiles || prediction.molecule.raw_smiles,
            prediction.molecule.molecule_name
          );
      const slug = sanitizeSlug(prediction.molecule.molecule_name || prediction.molecule.formula || "molecule");
      triggerBlobDownload(blob, `QDruGenius_${slug}_ADMET_Report.pdf`);
      notify("success", "Downloaded scientific PDF report.");
    } catch (err) {
      notify("error", extractApiError(err));
    } finally {
      setDownloadingPdf(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="ADMET Prediction Workspace"
        subtitle="Run real CPU inference across all 22 ADMET endpoints using both trained Classical and Hybrid Quantum-Classical models."
        actions={
          prediction && (
            <>
              <button
                type="button"
                onClick={handleExportCsv}
                className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-3.5 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
              >
                <FileSpreadsheet className="h-4 w-4 text-electric-600" />
                Export CSV
              </button>
              <button
                type="button"
                disabled={downloadingPdf}
                onClick={handleDownloadPdf}
                className="inline-flex items-center gap-1.5 rounded-lg bg-navy-800 px-3.5 py-2 text-xs font-medium text-white shadow-sm hover:bg-navy-900 disabled:opacity-60"
              >
                <FileText className="h-4 w-4 text-qcyan-400" />
                {downloadingPdf ? "Generating PDF..." : "Download PDF Report"}
              </button>
            </>
          )
        }
      />

      <form
        onSubmit={handleSubmit(onSubmit)}
        className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
      >
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-slate-500 dark:text-slate-400">Load example:</span>
          {EXAMPLE_MOLECULES.map((ex) => (
            <button
              key={ex.name}
              type="button"
              onClick={() => {
                setValue("moleculeName", ex.name, { shouldValidate: true });
                setValue("smiles", ex.smiles, { shouldValidate: true });
              }}
              className="rounded-full border border-slate-200 bg-slate-50 px-3 py-1 text-xs font-medium text-slate-700 hover:border-electric-500 hover:text-electric-600 dark:border-slate-700 dark:bg-slate-800 dark:text-slate-200"
            >
              {ex.name}
            </button>
          ))}
        </div>

        <div className="grid grid-cols-1 gap-4 md:grid-cols-3">
          <div>
            <label htmlFor="predict-name" className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              Molecule Name (optional)
            </label>
            <input
              id="predict-name"
              type="text"
              placeholder="e.g., Aspirin"
              {...register("moleculeName")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-electric-500 focus:outline-none focus:ring-2 focus:ring-electric-500/20 dark:border-slate-700 dark:bg-slate-950"
            />
          </div>

          <div className="md:col-span-2">
            <label htmlFor="predict-smiles" className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              Molecular SMILES <span className="text-rose-500">*</span>
            </label>
            <div className="flex flex-col gap-2 sm:flex-row">
              <input
                id="predict-smiles"
                type="text"
                placeholder="e.g., CC(=O)OC1=CC=CC=C1C(=O)O"
                {...register("smiles")}
                className="flex-1 rounded-lg border border-slate-300 bg-white px-3 py-2 font-mono text-sm focus:border-electric-500 focus:outline-none focus:ring-2 focus:ring-electric-500/20 dark:border-slate-700 dark:bg-slate-950"
              />
              <button
                type="submit"
                disabled={loading}
                className="inline-flex items-center justify-center gap-2 rounded-lg bg-electric-600 px-5 py-2 text-sm font-medium text-white shadow-sm hover:bg-electric-500 disabled:opacity-60"
              >
                <FlaskConical className="h-4 w-4" />
                {loading ? "Running Inference..." : "Predict ADMET"}
              </button>
            </div>
            {errors.smiles && <p className="mt-1 text-xs text-rose-600">{errors.smiles.message}</p>}
          </div>
        </div>
      </form>

      {loading && (
        <LoadingBanner message="Running RDKit preprocessing and CPU inference for ClassicalADMET & HybridQuantumADMET..." />
      )}
      {apiError && <ErrorAlert message={apiError} />}

      {!prediction && !loading && !apiError && (
        <EmptyState
          title="Ready for 22-Endpoint ADMET Prediction"
          description="Submit a molecular SMILES string above to run both the Classical PyTorch neural network and the simulated 8-qubit Hybrid Quantum-Classical model."
          icon={<FlaskConical className="h-6 w-6" />}
        />
      )}

      {prediction && (
        <div className="space-y-6">
          {/* Summary Row */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 xl:grid-cols-4">
            <StatCard
              label="Classification Agreement"
              value={`${prediction.summary.classification_agreement}/13`}
              hint="Tasks with identical binary label"
              accent="blue"
            />
            <StatCard
              label="Mean |Δ Probability|"
              value={prediction.summary.mean_abs_prob_diff.toFixed(4)}
              hint="Avg |Hybrid - Classical| across 13 cls"
              accent="cyan"
            />
            <StatCard
              label="Positive Labels (C / H)"
              value={`${prediction.summary.classical_positive_count} / ${prediction.summary.hybrid_positive_count}`}
              hint="Threshold 0.50 on sigmoid output"
              accent="blue"
            />
            <StatCard
              label="Saved History Record"
              value={prediction.record_id ? "Saved" : "Transient"}
              hint={prediction.record_id || "Not persisted"}
              accent="emerald"
            />
          </div>

          {/* Structure + Physicochemical Card */}
          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <MoleculeStructureViewer
              svg={prediction.molecule.svg}
              imageBase64={prediction.molecule.image_base64}
              caption={prediction.molecule.canonical_smiles || undefined}
            />
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-2">
              <div className="flex flex-wrap items-center justify-between gap-2">
                <h2 className="text-base font-semibold text-slate-900 dark:text-slate-100">
                  {prediction.molecule.molecule_name || "Analyzed Molecule"} — Verified Inputs
                </h2>
                <span className="font-mono text-xs text-slate-500">
                  Classical: ({prediction.summary.x_classical_shape.join(", ")}) &middot; Quantum: (
                  {prediction.summary.x_quantum_shape.join(", ")})
                </span>
              </div>
              <div className="mt-3 grid grid-cols-2 gap-3 text-xs sm:grid-cols-4">
                {prediction.training_descriptors.map((d) => (
                  <div key={d.name} className="rounded-lg bg-slate-50 p-2.5 dark:bg-slate-800/60">
                    <div className="text-slate-500">{d.name}</div>
                    <div className="mt-0.5 font-mono text-sm font-semibold">{d.value}</div>
                  </div>
                ))}
              </div>
              <div className="mt-3 flex flex-wrap gap-4 text-xs text-slate-500">
                <span>Formula: <strong className="font-mono text-slate-800 dark:text-slate-200">{prediction.molecule.formula}</strong></span>
                <span>Morgan FP Active Bits: <strong className="font-mono text-slate-800 dark:text-slate-200">{prediction.morgan_fingerprint.active_bits}/2048</strong></span>
                <span>QED: <strong className="font-mono text-slate-800 dark:text-slate-200">{prediction.molecule.qed}</strong></span>
              </div>
            </div>
          </div>

          {/* ADMET Pillar Filter Pills */}
          <div className="flex flex-wrap items-center gap-2">
            <span className="text-xs font-medium text-slate-500">Filter by ADMET Pillar:</span>
            {ADMET_PILLARS.map((pillar) => (
              <button
                key={pillar}
                type="button"
                onClick={() => setActivePillar(pillar)}
                className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                  activePillar === pillar
                    ? "bg-electric-600 text-white"
                    : "border border-slate-200 bg-white text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-300"
                }`}
              >
                {pillar}
              </button>
            ))}
          </div>

          {/* Interactive Classification Probability Comparison Chart */}
          {clsChartData.length > 0 && (
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <h3 className="text-sm font-semibold text-slate-900 dark:text-slate-100">
                Classical vs. Hybrid Classification Probability Profile
              </h3>
              <p className="mb-3 text-xs text-slate-500">
                Raw sigmoid(logit) scores (threshold = 0.50). Probabilities are uncalibrated model outputs, not clinical certainty.
              </p>
              <div className="h-72 w-full">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={clsChartData} margin={{ top: 10, right: 20, left: 0, bottom: 55 }}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                    <XAxis dataKey="name" angle={-35} textAnchor="end" interval={0} tick={{ fontSize: 10 }} />
                    <YAxis domain={[0, 1]} tick={{ fontSize: 11 }} />
                    <Tooltip />
                    <Legend verticalAlign="top" height={28} />
                    <Bar dataKey="Classical" fill="#1D4ED8" radius={[3, 3, 0, 0]} />
                    <Bar dataKey="Hybrid" fill="#0891B2" radius={[3, 3, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>
            </div>
          )}

          {/* 13 Classification Endpoints Table */}
          {filteredCls.length > 0 && (
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <div className="mb-3 flex items-center justify-between">
                <div>
                  <h3 className="text-base font-semibold text-slate-900 dark:text-slate-100">
                    Classification Endpoints ({filteredCls.length})
                  </h3>
                  <p className="text-xs text-slate-500">
                    Sigmoid probability &ge; 0.50 maps to Positive (1). Neither model is universally superior across all endpoints.
                  </p>
                </div>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                      <th className="py-2 pr-3 font-medium">#</th>
                      <th className="py-2 pr-3 font-medium">Endpoint</th>
                      <th className="py-2 pr-3 font-medium">Pillar</th>
                      <th className="py-2 pr-3 font-medium">Classical</th>
                      <th className="py-2 pr-3 font-medium">Classical Prob.</th>
                      <th className="py-2 pr-3 font-medium">Hybrid</th>
                      <th className="py-2 pr-3 font-medium">Hybrid Prob.</th>
                      <th className="py-2 pr-3 font-medium">&Delta; Prob (H-C)</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {filteredCls.map((row) => (
                      <tr key={row.task_id}>
                        <td className="py-2.5 pr-3 font-mono text-slate-500">{row.index + 1}</td>
                        <td className="py-2.5 pr-3 font-medium text-slate-900 dark:text-slate-100">{row.endpoint}</td>
                        <td className="py-2.5 pr-3 text-slate-500">{row.pillar}</td>
                        <td className="py-2.5 pr-3"><StatusBadge status={row.classical_prediction} /></td>
                        <td className="py-2.5 pr-3 font-mono">{row.classical_probability.toFixed(4)}</td>
                        <td className="py-2.5 pr-3"><StatusBadge status={row.hybrid_prediction} /></td>
                        <td className="py-2.5 pr-3 font-mono">{row.hybrid_probability.toFixed(4)}</td>
                        <td className="py-2.5 pr-3 font-mono text-slate-600 dark:text-slate-300">
                          {row.probability_difference >= 0 ? "+" : ""}
                          {row.probability_difference.toFixed(4)}
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* 9 Regression Endpoints Table */}
          {filteredReg.length > 0 && (
            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
              <div className="mb-3">
                <h3 className="text-base font-semibold text-slate-900 dark:text-slate-100">
                  Regression Endpoints ({filteredReg.length})
                </h3>
                <p className="text-xs text-slate-500">
                  Predicted directly in the original unscaled TDC benchmark target scale.
                </p>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                      <th className="py-2 pr-3 font-medium">#</th>
                      <th className="py-2 pr-3 font-medium">Endpoint</th>
                      <th className="py-2 pr-3 font-medium">Pillar</th>
                      <th className="py-2 pr-3 font-medium">Classical</th>
                      <th className="py-2 pr-3 font-medium">Hybrid</th>
                      <th className="py-2 pr-3 font-medium">&Delta; (H-C)</th>
                      <th className="py-2 pr-3 font-medium">Verified Scale</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                    {filteredReg.map((row) => (
                      <tr key={row.task_id}>
                        <td className="py-2.5 pr-3 font-mono text-slate-500">{row.index + 1}</td>
                        <td className="py-2.5 pr-3 font-medium text-slate-900 dark:text-slate-100">{row.endpoint}</td>
                        <td className="py-2.5 pr-3 text-slate-500">{row.pillar}</td>
                        <td className="py-2.5 pr-3 font-mono font-medium text-electric-600 dark:text-electric-400">
                          {row.classical_prediction.toFixed(4)}
                        </td>
                        <td className="py-2.5 pr-3 font-mono font-medium text-qcyan-600 dark:text-qcyan-400">
                          {row.hybrid_prediction.toFixed(4)}
                        </td>
                        <td className="py-2.5 pr-3 font-mono text-slate-600 dark:text-slate-300">
                          {row.prediction_difference >= 0 ? "+" : ""}
                          {row.prediction_difference.toFixed(4)}
                        </td>
                        <td className="py-2.5 pr-3 text-slate-500">{row.unit}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          )}

          {/* Download actions footer */}
          <div className="flex flex-wrap justify-end gap-3">
            <button
              type="button"
              onClick={handleExportCsv}
              className="inline-flex items-center gap-1.5 rounded-lg border border-slate-300 bg-white px-4 py-2 text-xs font-medium text-slate-700 hover:bg-slate-50 dark:border-slate-700 dark:bg-slate-900 dark:text-slate-200"
            >
              <Download className="h-4 w-4" />
              Export 22 Endpoints (CSV)
            </button>
            <button
              type="button"
              disabled={downloadingPdf}
              onClick={handleDownloadPdf}
              className="inline-flex items-center gap-1.5 rounded-lg bg-electric-600 px-4 py-2 text-xs font-medium text-white shadow-sm hover:bg-electric-500 disabled:opacity-60"
            >
              <FileText className="h-4 w-4" />
              {downloadingPdf ? "Generating PDF..." : "Download Scientific PDF Report"}
            </button>
          </div>
        </div>
      )}
    </div>
  );
};
