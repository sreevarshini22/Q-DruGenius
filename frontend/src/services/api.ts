import axios, { AxiosError } from "axios";
import type {
  BatchPredictResponse,
  DashboardSummaryResponse,
  HistoryDetailResponse,
  HistorySummaryItem,
  ModelComparisonResponse,
  MoleculeDescriptorsResponse,
  MoleculeValidationResponse,
  SinglePredictResponse,
  SystemStatusResponse,
} from "../types/admet";

const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "";

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  timeout: 120000,
});

export function extractApiError(err: unknown): string {
  if (axios.isAxiosError(err)) {
    const axErr = err as AxiosError<{ detail?: string }>;
    if (axErr.response?.data?.detail) {
      return axErr.response.data.detail;
    }
    if (axErr.code === "ERR_NETWORK") {
      return "Unable to connect to the Q-DruGenius FastAPI backend. Ensure the API server is running.";
    }
    return axErr.message || "Request failed.";
  }
  if (err instanceof Error) {
    return err.message;
  }
  return "An unexpected error occurred.";
}

export async function fetchHealth() {
  const res = await apiClient.get<{ status: string; service: string; models_loaded: boolean }>("/api/health");
  return res.data;
}

export async function fetchSystemStatus() {
  const res = await apiClient.get<SystemStatusResponse>("/api/system/status");
  return res.data;
}

export async function validateMolecule(smiles: string, moleculeName = "") {
  const res = await apiClient.post<MoleculeValidationResponse>("/api/molecule/validate", {
    smiles,
    molecule_name: moleculeName,
  });
  return res.data;
}

export async function fetchMoleculeDescriptors(smiles: string, moleculeName = "") {
  const res = await apiClient.post<MoleculeDescriptorsResponse>("/api/molecule/descriptors", {
    smiles,
    molecule_name: moleculeName,
  });
  return res.data;
}

export async function predictSingleMolecule(params: {
  smiles: string;
  molecule_name: string;
  save_to_history?: boolean;
  idempotency_key?: string;
}) {
  const res = await apiClient.post<SinglePredictResponse>("/api/predict/single", params);
  return res.data;
}

export async function predictBatchCsv(file: File) {
  const formData = new FormData();
  formData.append("file", file);
  const res = await apiClient.post<BatchPredictResponse>("/api/predict/batch", formData, {
    headers: { "Content-Type": "multipart/form-data" },
  });
  return res.data;
}

export async function downloadSampleLibraryCsv(): Promise<Blob> {
  const res = await apiClient.get("/api/screening/sample-csv", { responseType: "blob" });
  return res.data;
}

export async function downloadSinglePdfBySmiles(smiles: string, moleculeName = ""): Promise<Blob> {
  const res = await apiClient.post(
    "/api/reports/single",
    { smiles, molecule_name: moleculeName },
    { responseType: "blob" }
  );
  return res.data;
}

export async function downloadRecordPdf(recordId: string): Promise<Blob> {
  const res = await apiClient.get(`/api/reports/${encodeURIComponent(recordId)}`, {
    responseType: "blob",
  });
  return res.data;
}

export async function downloadBatchPdf(payload: {
  source_filename: string;
  total_molecules: number;
  valid_molecules: number;
  invalid_molecules: number;
  processing_status: string;
  invalid_rows: Array<Record<string, unknown>>;
  combined_rows: Array<Record<string, unknown>>;
}): Promise<Blob> {
  const res = await apiClient.post("/api/reports/batch", payload, {
    responseType: "blob",
  });
  return res.data;
}

export async function fetchModelComparison() {
  const res = await apiClient.get<ModelComparisonResponse>("/api/models/comparison");
  return res.data;
}

export async function fetchHistory(params?: { search?: string; start_date?: string; end_date?: string }) {
  const res = await apiClient.get<{ total: number; records: HistorySummaryItem[] }>("/api/history", {
    params,
  });
  return res.data;
}

export async function fetchHistoryDetail(recordId: string) {
  const res = await apiClient.get<HistoryDetailResponse>(`/api/history/${encodeURIComponent(recordId)}`);
  return res.data;
}

export async function deleteHistoryRecord(recordId: string) {
  const res = await apiClient.delete<{ deleted: boolean; record_id: string }>(
    `/api/history/${encodeURIComponent(recordId)}`
  );
  return res.data;
}

export async function fetchDashboardSummary(params?: {
  molecule?: string;
  start_date?: string;
  end_date?: string;
}) {
  const res = await apiClient.get<DashboardSummaryResponse>("/api/dashboard/summary", {
    params,
  });
  return res.data;
}
