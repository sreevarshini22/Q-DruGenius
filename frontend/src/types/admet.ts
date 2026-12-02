export interface DescriptorItem {
  name: string;
  value: number;
  unit: string;
  description: string;
  is_training_feature: boolean;
}

export interface MorganFingerprintInfo {
  radius: number;
  n_bits: number;
  active_bits: number;
  density: number;
}

export interface MoleculeValidationResponse {
  is_valid: boolean;
  molecule_name: string;
  raw_smiles: string;
  canonical_smiles: string | null;
  isomeric_smiles: string | null;
  inchi_key: string | null;
  formula: string | null;
  molecular_weight: number | null;
  exact_mass: number | null;
  heavy_atom_count: number | null;
  total_atom_count: number | null;
  bond_count: number | null;
  ring_count: number | null;
  aromatic_ring_count: number | null;
  formal_charge: number | null;
  logp: number | null;
  tpsa: number | null;
  hbd: number | null;
  hba: number | null;
  rotatable_bonds: number | null;
  qed: number | null;
  fragment_count: number;
  warnings: string[];
  svg: string | null;
  image_base64: string | null;
}

export interface MoleculeDescriptorsResponse {
  molecule: MoleculeValidationResponse;
  training_descriptors: DescriptorItem[];
  morgan_fingerprint: MorganFingerprintInfo;
}

export interface ClassificationPredictionItem {
  index: number;
  task_id: string;
  endpoint: string;
  pillar: string;
  classical_probability: number;
  classical_prediction: string;
  hybrid_probability: number;
  hybrid_prediction: string;
  probability_difference: number;
  threshold: number;
}

export interface RegressionPredictionItem {
  index: number;
  task_id: string;
  endpoint: string;
  pillar: string;
  classical_prediction: number;
  hybrid_prediction: number;
  prediction_difference: number;
  unit: string;
}

export interface SinglePredictResponse {
  record_id: string | null;
  saved_to_history: boolean;
  molecule: MoleculeValidationResponse;
  training_descriptors: DescriptorItem[];
  morgan_fingerprint: MorganFingerprintInfo;
  classification_results: ClassificationPredictionItem[];
  regression_results: RegressionPredictionItem[];
  summary: {
    total_endpoints: number;
    classification_count: number;
    regression_count: number;
    classical_positive_count: number;
    hybrid_positive_count: number;
    classification_agreement: number;
    mean_abs_prob_diff: number;
    x_classical_shape: number[];
    x_quantum_shape: number[];
  };
  warnings: string[];
  disclaimer: string;
}

export interface EndpointMetadataItem {
  index: number;
  task_id: string;
  name: string;
  category: string;
  task_type: "classification" | "regression";
  unit: string;
}

export interface BatchRow {
  Row: number;
  Identifier?: string;
  Input_SMILES: string;
  Canonical_SMILES: string;
  Status: "Valid" | "Invalid";
  Error: string;
  [key: string]: string | number | null | undefined;
}

export interface BatchPredictResponse {
  total_molecules: number;
  valid_molecules: number;
  invalid_molecules: number;
  processing_status: string;
  source_filename: string;
  endpoints: EndpointMetadataItem[];
  invalid_rows: Array<{ Row: number; Input_SMILES: string; Error_Reason: string }>;
  combined_rows: BatchRow[];
  warnings: string[];
  disclaimer: string;
}

export interface HistorySummaryItem {
  record_id: string;
  molecule_name: string;
  smiles: string;
  date: string;
  time: string;
  created_at: string;
  is_corrupted: boolean;
}

export interface HistoryDetailResponse {
  record_id: string;
  molecule_name: string;
  input_smiles: string;
  canonical_smiles: string;
  created_at: string;
  molecule: MoleculeValidationResponse | null;
  descriptor_dict: Record<string, number>;
  classification_results: ClassificationPredictionItem[];
  regression_results: RegressionPredictionItem[];
  disclaimer: string;
}

export interface SystemCheckRow {
  Component: string;
  Status: "Ready" | "Missing" | "Unavailable" | "Degraded";
  Details: string;
}

export interface SystemStatusResponse {
  overall_status: string;
  ready_checks: number;
  total_checks: number;
  checks: SystemCheckRow[];
  execution_mode: string;
  project_stats: {
    admet_tasks: number;
    classification_tasks: number;
    regression_tasks: number;
    qubits: number;
    quantum_layers: number;
    input_features: number;
  };
}

export interface DashboardSummaryResponse {
  summary: {
    total_records: number;
    unique_molecules: number;
    successful_predictions: number;
    successful_endpoint_outputs: number;
    classification_endpoints: number;
    regression_endpoints: number;
  };
  corrupted_records_skipped: number;
  recent_experiments: Array<{
    Record_ID: string;
    Molecule_Name: string;
    Display_Label: string;
    Canonical_SMILES: string;
    Date: string;
    Time: string;
    Timestamp: string;
    Classical_Positive_Endpoints: number;
    Hybrid_Positive_Endpoints: number;
  }>;
  overview_rows: Array<Record<string, string | number>>;
  endpoints_rows: Array<{
    Record_ID: string;
    Molecule_Name: string;
    Display_Label: string;
    Canonical_SMILES: string;
    Date: string;
    Timestamp: string;
    Index: number;
    Task_ID: string;
    Endpoint: string;
    ADMET_Pillar: string;
    Task_Type: "Classification" | "Regression";
    Unit: string;
    Classical_Value: number;
    Hybrid_Value: number;
    Difference_H_minus_C: number;
    Classical_Label: string;
    Hybrid_Label: string;
  }>;
  validation_metrics: {
    source_notebook: string;
    validation_molecules: number;
    unified_dataset_molecules: number;
    observed_labels: number;
    note: string;
    classification_macro: Array<{
      Model: string;
      Validation_Avg_Samples: number;
      Accuracy: number;
      Precision: number;
      Recall: number;
      F1: number;
      ROC_AUC: number;
    }>;
    regression_macro: Array<{
      Model: string;
      Validation_Avg_Samples: number;
      MAE: number;
      RMSE: number;
      R2: number;
    }>;
    regression_taskwise: Array<Record<string, string | number>>;
    win_counts: Array<Record<string, string | number>>;
  };
  system_status: SystemCheckRow[];
  disclaimer: string;
}

export interface ModelComparisonResponse {
  architectures: Record<string, Record<string, string>>;
  project_stats: SystemStatusResponse["project_stats"];
  quantum_simulation_note: string;
  metrics: DashboardSummaryResponse["validation_metrics"];
}
