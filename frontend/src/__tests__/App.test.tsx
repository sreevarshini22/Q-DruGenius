import React from "react";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { AppRoutes } from "../App";
import { ThemeProvider } from "../context/ThemeContext";
import { ToastProvider } from "../context/ToastContext";
import * as api from "../services/api";
import type {
  DashboardSummaryResponse,
  SinglePredictResponse,
  SystemStatusResponse,
} from "../types/admet";

vi.mock("../services/api", () => ({
  fetchHealth: vi.fn(),
  fetchSystemStatus: vi.fn(),
  validateMolecule: vi.fn(),
  fetchMoleculeDescriptors: vi.fn(),
  predictSingleMolecule: vi.fn(),
  predictBatchCsv: vi.fn(),
  downloadSampleLibraryCsv: vi.fn(),
  downloadSinglePdfBySmiles: vi.fn(),
  downloadRecordPdf: vi.fn(),
  downloadBatchPdf: vi.fn(),
  fetchModelComparison: vi.fn(),
  fetchHistory: vi.fn(),
  fetchHistoryDetail: vi.fn(),
  deleteHistoryRecord: vi.fn(),
  fetchDashboardSummary: vi.fn(),
  extractApiError: (err: unknown) =>
    err instanceof Error ? err.message : "Request failed",
}));

const mockedApi = vi.mocked(api);

const mockSystemStatus: SystemStatusResponse = {
  overall_status: "Operational",
  ready_checks: 7,
  total_checks: 7,
  checks: [
    { Component: "Classical Checkpoint", Status: "Ready", Details: "Loaded on CPU" },
    { Component: "Hybrid Quantum Checkpoint", Status: "Ready", Details: "Loaded on CPU" },
  ],
  execution_mode: "CPU PyTorch + PennyLane default.qubit simulator",
  project_stats: {
    admet_tasks: 22,
    classification_tasks: 13,
    regression_tasks: 9,
    qubits: 8,
    quantum_layers: 2,
    input_features: 2056,
  },
};

const mockDashboardSummary: DashboardSummaryResponse = {
  summary: {
    total_records: 2,
    unique_molecules: 2,
    successful_predictions: 2,
    successful_endpoint_outputs: 44,
    classification_endpoints: 13,
    regression_endpoints: 9,
  },
  corrupted_records_skipped: 0,
  recent_experiments: [
    {
      Record_ID: "rec-001",
      Molecule_Name: "Aspirin",
      Display_Label: "Aspirin",
      Canonical_SMILES: "CC(=O)Oc1ccccc1C(=O)O",
      Date: "2026-12-02",
      Time: "14:00:00",
      Timestamp: "2026-12-02 14:00:00",
      Classical_Positive_Endpoints: 5,
      Hybrid_Positive_Endpoints: 6,
    },
  ],
  overview_rows: [],
  endpoints_rows: [],
  validation_metrics: {
    source_notebook: "Q-DruGenius_Development.ipynb",
    validation_molecules: 8046,
    unified_dataset_molecules: 32384,
    observed_labels: 46144,
    note: "Verified notebook validation metrics",
    classification_macro: [
      {
        Model: "Classical MLP",
        Validation_Avg_Samples: 600,
        Accuracy: 0.81,
        Precision: 0.78,
        Recall: 0.79,
        F1: 0.78,
        ROC_AUC: 0.85,
      },
      {
        Model: "Hybrid Quantum",
        Validation_Avg_Samples: 600,
        Accuracy: 0.82,
        Precision: 0.8,
        Recall: 0.81,
        F1: 0.8,
        ROC_AUC: 0.86,
      },
    ],
    regression_macro: [
      { Model: "Classical MLP", Validation_Avg_Samples: 450, MAE: 0.52, RMSE: 0.71, R2: 0.64 },
      { Model: "Hybrid Quantum", Validation_Avg_Samples: 450, MAE: 0.5, RMSE: 0.69, R2: 0.66 },
    ],
    regression_taskwise: [],
    win_counts: [],
  },
  system_status: mockSystemStatus.checks,
  disclaimer: "Research-use decision support only.",
};

const mockPrediction: SinglePredictResponse = {
  record_id: "rec-aspirin",
  saved_to_history: true,
  molecule: {
    is_valid: true,
    molecule_name: "Aspirin",
    raw_smiles: "CC(=O)OC1=CC=CC=C1C(=O)O",
    canonical_smiles: "CC(=O)Oc1ccccc1C(=O)O",
    isomeric_smiles: "CC(=O)Oc1ccccc1C(=O)O",
    inchi_key: "BSYNRYMUTXBXSQ-UHFFFAOYSA-N",
    formula: "C9H8O4",
    molecular_weight: 180.16,
    exact_mass: 180.042,
    heavy_atom_count: 13,
    total_atom_count: 21,
    bond_count: 13,
    ring_count: 1,
    aromatic_ring_count: 1,
    formal_charge: 0,
    logp: 1.31,
    tpsa: 63.6,
    hbd: 1,
    hba: 3,
    rotatable_bonds: 3,
    qed: 0.55,
    fragment_count: 1,
    warnings: [],
    svg: "<svg></svg>",
    image_base64: null,
  },
  training_descriptors: [
    {
      name: "MolWt",
      value: 180.16,
      unit: "g/mol",
      description: "Molecular weight",
      is_training_feature: true,
    },
  ],
  morgan_fingerprint: {
    radius: 2,
    n_bits: 2048,
    active_bits: 24,
    density: 0.0117,
  },
  classification_results: [
    {
      index: 0,
      task_id: "ames",
      endpoint: "AMES Mutagenicity",
      pillar: "Toxicity",
      classical_probability: 0.21,
      classical_prediction: "Negative",
      hybrid_probability: 0.18,
      hybrid_prediction: "Negative",
      probability_difference: -0.03,
      threshold: 0.5,
    },
  ],
  regression_results: [
    {
      index: 0,
      task_id: "caco2_wang",
      endpoint: "Caco-2 Permeability",
      pillar: "Absorption",
      classical_prediction: -4.91,
      hybrid_prediction: -4.87,
      prediction_difference: 0.04,
      unit: "TDC Target Scale",
    },
  ],
  summary: {
    total_endpoints: 22,
    classification_count: 13,
    regression_count: 9,
    classical_positive_count: 0,
    hybrid_positive_count: 0,
    classification_agreement: 13,
    mean_abs_prob_diff: 0.03,
    x_classical_shape: [1, 2056],
    x_quantum_shape: [1, 8],
  },
  warnings: [],
  disclaimer: "For computational research use only.",
};

function renderAtRoute(route: string) {
  return render(
    <ThemeProvider>
      <ToastProvider>
        <MemoryRouter initialEntries={[route]}>
          <AppRoutes />
        </MemoryRouter>
      </ToastProvider>
    </ThemeProvider>
  );
}

describe("Q-DruGenius Frontend Platform", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    mockedApi.fetchHealth.mockResolvedValue({
      status: "ok",
      service: "Q-DruGenius API",
      models_loaded: true,
    });
    mockedApi.fetchSystemStatus.mockResolvedValue(mockSystemStatus);
    mockedApi.fetchDashboardSummary.mockResolvedValue(mockDashboardSummary);
    mockedApi.fetchHistory.mockResolvedValue({ total: 0, records: [] });
  });

  it("renders Dashboard overview with verified summary cards and recent activity", async () => {
    renderAtRoute("/");
    expect(
      await screen.findByRole("heading", { name: /Q-DruGenius Research Workspace/i })
    ).toBeInTheDocument();
    expect(await screen.findByText(/Prediction Records/i)).toBeInTheDocument();
    expect(await screen.findByText(/Aspirin/i)).toBeInTheDocument();
  });

  it("validates SMILES input on ADMET Prediction page and blocks empty/whitespace submissions", async () => {
    renderAtRoute("/predict");
    expect(
      await screen.findByRole("heading", { name: /ADMET Prediction Workspace/i })
    ).toBeInTheDocument();

    const smilesInput = screen.getByLabelText(/Molecular SMILES/i);
    fireEvent.change(smilesInput, { target: { value: "CCO extra" } });
    fireEvent.click(screen.getByRole("button", { name: /^Predict ADMET$/i }));

    expect(
      await screen.findByText(/SMILES strings cannot contain whitespace/i)
    ).toBeInTheDocument();
    expect(mockedApi.predictSingleMolecule).not.toHaveBeenCalled();
  });

  it("runs single-molecule prediction and displays classification, regression, and export actions", async () => {
    mockedApi.predictSingleMolecule.mockResolvedValue(mockPrediction);
    renderAtRoute("/predict");

    fireEvent.click(screen.getByRole("button", { name: "Aspirin" }));
    fireEvent.click(screen.getByRole("button", { name: /^Predict ADMET$/i }));

    await waitFor(() => {
      expect(mockedApi.predictSingleMolecule).toHaveBeenCalledTimes(1);
    });

    expect(await screen.findByText(/AMES Mutagenicity/i)).toBeInTheDocument();
    expect(await screen.findByText(/Caco-2 Permeability/i)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Download PDF Report/i })).toBeInTheDocument();
    expect(screen.getByRole("button", { name: /Export CSV/i })).toBeInTheDocument();
  });

  it("shows clear empty state on Prediction History when no records exist", async () => {
    renderAtRoute("/history");
    expect(
      await screen.findByRole("heading", { name: /^Prediction History$/i })
    ).toBeInTheDocument();
    expect(
      await screen.findByText(/No saved prediction records found/i)
    ).toBeInTheDocument();
  });

  it("renders System Status diagnostics from FastAPI backend", async () => {
    renderAtRoute("/status");
    expect(
      await screen.findByRole("heading", { name: /System Status & Monitoring/i })
    ).toBeInTheDocument();
    expect(await screen.findByText(/Classical Checkpoint/i)).toBeInTheDocument();
    expect(await screen.findByText(/Hybrid Quantum Checkpoint/i)).toBeInTheDocument();
  });
});
