import React, { useState } from "react";
import { useNavigate } from "react-router-dom";
import { useForm } from "react-hook-form";
import { zodResolver } from "@hookform/resolvers/zod";
import { z } from "zod";
import { ArrowRight, Atom, CheckCircle2, Fingerprint } from "lucide-react";
import {
  EmptyState,
  ErrorAlert,
  LoadingBanner,
  MoleculeStructureViewer,
  PageHeader,
  StatCard,
} from "../components/UiPrimitives";
import { useToast } from "../context/ToastContext";
import { extractApiError, fetchMoleculeDescriptors } from "../services/api";
import type { MoleculeDescriptorsResponse } from "../types/admet";
import { EXAMPLE_MOLECULES } from "../utils/export";

const explorerSchema = z.object({
  moleculeName: z.string().max(200, "Name must be 200 characters or fewer"),
  smiles: z
    .string()
    .trim()
    .min(1, "Please enter a SMILES string.")
    .refine((val) => !/\s/.test(val), "SMILES notation cannot contain spaces."),
});

type ExplorerFormValues = z.infer<typeof explorerSchema>;

export const MoleculeExplorerPage: React.FC = () => {
  const [result, setResult] = useState<MoleculeDescriptorsResponse | null>(null);
  const [loading, setLoading] = useState(false);
  const [apiError, setApiError] = useState<string | null>(null);
  const navigate = useNavigate();
  const { notify } = useToast();

  const {
    register,
    handleSubmit,
    setValue,
    formState: { errors },
  } = useForm<ExplorerFormValues>({
    resolver: zodResolver(explorerSchema),
    defaultValues: { moleculeName: "", smiles: "" },
  });

  const onSubmit = async (values: ExplorerFormValues) => {
    setLoading(true);
    setApiError(null);
    try {
      const data = await fetchMoleculeDescriptors(values.smiles, values.moleculeName);
      setResult(data);
      notify("success", "Molecule validated and RDKit descriptors computed.");
    } catch (err) {
      setResult(null);
      const msg = extractApiError(err);
      setApiError(msg);
      notify("error", msg);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="space-y-6">
      <PageHeader
        title="Molecule Explorer"
        subtitle="Validate SMILES notation with RDKit, inspect 2D molecular geometry, Morgan fingerprints, and the 8 training descriptors."
      />

      <form
        onSubmit={handleSubmit(onSubmit)}
        className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900"
      >
        <div className="mb-3 flex flex-wrap items-center gap-2">
          <span className="text-xs font-medium text-slate-500 dark:text-slate-400">Quick examples:</span>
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
            <label htmlFor="explorer-name" className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              Molecule Name / Identifier (optional)
            </label>
            <input
              id="explorer-name"
              type="text"
              placeholder="e.g., Aspirin or CHEMBL25"
              {...register("moleculeName")}
              className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-electric-500 focus:outline-none focus:ring-2 focus:ring-electric-500/20 dark:border-slate-700 dark:bg-slate-950"
            />
            {errors.moleculeName && (
              <p className="mt-1 text-xs text-rose-600">{errors.moleculeName.message}</p>
            )}
          </div>

          <div className="md:col-span-2">
            <label htmlFor="explorer-smiles" className="mb-1 block text-xs font-medium text-slate-700 dark:text-slate-300">
              SMILES String <span className="text-rose-500">*</span>
            </label>
            <div className="flex flex-col gap-2 sm:flex-row">
              <input
                id="explorer-smiles"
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
                <Atom className="h-4 w-4" />
                {loading ? "Analyzing..." : "Inspect Molecule"}
              </button>
            </div>
            {errors.smiles && <p className="mt-1 text-xs text-rose-600">{errors.smiles.message}</p>}
          </div>
        </div>
      </form>

      {loading && <LoadingBanner message="Parsing SMILES and computing RDKit descriptors..." />}
      {apiError && <ErrorAlert message={apiError} />}

      {!result && !loading && !apiError && (
        <EmptyState
          title="Enter a SMILES string to inspect molecular features"
          description="Q-DruGenius validates chemical syntax and valence with RDKit, depicts the 2D structure, and computes the exact 2048-bit Morgan fingerprint and 8 descriptors used by the trained models."
          icon={<Atom className="h-6 w-6" />}
        />
      )}

      {result && (
        <div className="space-y-6">
          <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-emerald-200 bg-emerald-50/70 px-4 py-3 dark:border-emerald-900 dark:bg-emerald-950/40">
            <div className="flex items-center gap-2 text-sm font-medium text-emerald-800 dark:text-emerald-200">
              <CheckCircle2 className="h-4 w-4 text-emerald-600" />
              <span>
                Valid structure verified:{" "}
                <span className="font-mono">{result.molecule.canonical_smiles}</span>
              </span>
            </div>
            <button
              type="button"
              onClick={() =>
                navigate(
                  `/predict?smiles=${encodeURIComponent(
                    result.molecule.canonical_smiles || result.molecule.raw_smiles
                  )}&name=${encodeURIComponent(result.molecule.molecule_name)}`
                )
              }
              className="inline-flex items-center gap-1.5 rounded-lg bg-electric-600 px-4 py-2 text-xs font-medium text-white shadow-sm hover:bg-electric-500"
            >
              Proceed to ADMET Prediction
              <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>

          {result.molecule.warnings.map((w, idx) => (
            <div
              key={idx}
              className="rounded-xl border border-amber-200 bg-amber-50 px-4 py-2.5 text-xs text-amber-800 dark:border-amber-900 dark:bg-amber-950/40 dark:text-amber-200"
            >
              {w}
            </div>
          ))}

          <div className="grid grid-cols-1 gap-6 lg:grid-cols-3">
            <MoleculeStructureViewer
              svg={result.molecule.svg}
              imageBase64={result.molecule.image_base64}
              caption={result.molecule.molecule_name || result.molecule.canonical_smiles || undefined}
            />

            <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900 lg:col-span-2">
              <h2 className="mb-3 text-base font-semibold text-slate-900 dark:text-slate-100">
                Molecular Identity &amp; Structural Summary
              </h2>
              <div className="grid grid-cols-2 gap-3 text-xs sm:grid-cols-3">
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/50">
                  <div className="text-slate-500">Formula</div>
                  <div className="mt-1 font-mono text-sm font-semibold">{result.molecule.formula}</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/50">
                  <div className="text-slate-500">Molecular Weight</div>
                  <div className="mt-1 font-mono text-sm font-semibold">{result.molecule.molecular_weight} g/mol</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/50">
                  <div className="text-slate-500">Exact Mass</div>
                  <div className="mt-1 font-mono text-sm font-semibold">{result.molecule.exact_mass} Da</div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/50">
                  <div className="text-slate-500">Heavy / Total Atoms</div>
                  <div className="mt-1 font-mono text-sm font-semibold">
                    {result.molecule.heavy_atom_count} / {result.molecule.total_atom_count}
                  </div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/50">
                  <div className="text-slate-500">Rings (Aromatic)</div>
                  <div className="mt-1 font-mono text-sm font-semibold">
                    {result.molecule.ring_count} ({result.molecule.aromatic_ring_count})
                  </div>
                </div>
                <div className="rounded-lg bg-slate-50 p-3 dark:bg-slate-800/50">
                  <div className="text-slate-500">RDKit QED Score</div>
                  <div className="mt-1 font-mono text-sm font-semibold">{result.molecule.qed}</div>
                </div>
              </div>

              <div className="mt-4 space-y-1.5 text-xs">
                <div>
                  <span className="font-medium text-slate-500">InChIKey: </span>
                  <span className="font-mono text-slate-800 dark:text-slate-200">{result.molecule.inchi_key || "N/A"}</span>
                </div>
                <div>
                  <span className="font-medium text-slate-500">Isomeric SMILES: </span>
                  <span className="break-all font-mono text-slate-800 dark:text-slate-200">
                    {result.molecule.isomeric_smiles}
                  </span>
                </div>
              </div>
            </div>
          </div>

          {/* Morgan Fingerprint Summary */}
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-4">
            <StatCard
              label="Morgan FP Radius"
              value={result.morgan_fingerprint.radius}
              hint="ECFP4 connectivity radius"
              accent="cyan"
              icon={<Fingerprint className="h-4 w-4" />}
            />
            <StatCard
              label="Fingerprint Bits"
              value={result.morgan_fingerprint.n_bits}
              hint="Indices 0..2047 of model vector"
              accent="blue"
            />
            <StatCard
              label="Active Bits Set"
              value={result.morgan_fingerprint.active_bits}
              hint="Non-zero circular substructure bits"
              accent="cyan"
            />
            <StatCard
              label="Bit Density"
              value={(result.morgan_fingerprint.density * 100).toFixed(2) + "%"}
              hint="Active fraction of 2048 bits"
              accent="blue"
            />
          </div>

          {/* 8 Ordered Training Descriptors Table */}
          <div className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm dark:border-slate-800 dark:bg-slate-900">
            <h2 className="mb-1 text-base font-semibold text-slate-900 dark:text-slate-100">
              Eight Verified Training Descriptors (Indices 2048..2055)
            </h2>
            <p className="mb-4 text-xs text-slate-500 dark:text-slate-400">
              Appended in exact order after the 2048-bit Morgan fingerprint for Classical inputs, and scaled via StandardScaler + MinMaxScaler [0, &pi;] for the Hybrid quantum circuit.
            </p>
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs">
                <thead>
                  <tr className="border-b border-slate-200 text-slate-500 dark:border-slate-800">
                    <th className="py-2 pr-4 font-medium">#</th>
                    <th className="py-2 pr-4 font-medium">Descriptor</th>
                    <th className="py-2 pr-4 font-medium">Value</th>
                    <th className="py-2 pr-4 font-medium">Unit / Scale</th>
                    <th className="py-2 pr-4 font-medium">Scientific Meaning</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100 dark:divide-slate-800">
                  {result.training_descriptors.map((d, idx) => (
                    <tr key={d.name}>
                      <td className="py-2.5 pr-4 font-mono text-slate-500">{idx + 1}</td>
                      <td className="py-2.5 pr-4 font-mono font-semibold text-slate-900 dark:text-slate-100">
                        {d.name}
                      </td>
                      <td className="py-2.5 pr-4 font-mono font-medium text-electric-600 dark:text-electric-400">
                        {d.value}
                      </td>
                      <td className="py-2.5 pr-4 text-slate-500">{d.unit}</td>
                      <td className="py-2.5 pr-4 text-slate-600 dark:text-slate-300">{d.description}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </div>
        </div>
      )}
    </div>
  );
};
