"""Pydantic request and response schemas for Q-DruGenius API endpoints."""

from typing import Any, Dict, List, Optional
from pydantic import BaseModel, Field


class MoleculeInputRequest(BaseModel):
    smiles: str = Field(..., min_length=1, max_length=2000, description="Molecular SMILES string")
    molecule_name: str = Field(default="", max_length=200, description="Optional molecule name or identifier")


class SinglePredictRequest(MoleculeInputRequest):
    save_to_history: bool = Field(default=True, description="Persist successful prediction in SQLite history")
    idempotency_key: Optional[str] = Field(
        default=None,
        max_length=128,
        description="Optional client-generated request key to prevent duplicate saves on retries",
    )


class DescriptorItem(BaseModel):
    name: str
    value: float
    unit: str
    description: str
    is_training_feature: bool


class MoleculeValidationResponse(BaseModel):
    is_valid: bool
    molecule_name: str
    raw_smiles: str
    canonical_smiles: Optional[str] = None
    isomeric_smiles: Optional[str] = None
    inchi_key: Optional[str] = None
    formula: Optional[str] = None
    molecular_weight: Optional[float] = None
    exact_mass: Optional[float] = None
    heavy_atom_count: Optional[int] = None
    total_atom_count: Optional[int] = None
    bond_count: Optional[int] = None
    ring_count: Optional[int] = None
    aromatic_ring_count: Optional[int] = None
    formal_charge: Optional[int] = None
    logp: Optional[float] = None
    tpsa: Optional[float] = None
    hbd: Optional[int] = None
    hba: Optional[int] = None
    rotatable_bonds: Optional[int] = None
    qed: Optional[float] = None
    fragment_count: int = 1
    warnings: List[str] = Field(default_factory=list)
    svg: Optional[str] = None
    image_base64: Optional[str] = None


class MoleculeDescriptorsResponse(BaseModel):
    molecule: MoleculeValidationResponse
    training_descriptors: List[DescriptorItem]
    morgan_fingerprint: Dict[str, Any]


class ClassificationPredictionItem(BaseModel):
    index: int
    task_id: str
    endpoint: str
    pillar: str
    classical_probability: float
    classical_prediction: str
    hybrid_probability: float
    hybrid_prediction: str
    probability_difference: float
    threshold: float


class RegressionPredictionItem(BaseModel):
    index: int
    task_id: str
    endpoint: str
    pillar: str
    classical_prediction: float
    hybrid_prediction: float
    prediction_difference: float
    unit: str


class SinglePredictResponse(BaseModel):
    record_id: Optional[str] = None
    saved_to_history: bool = False
    molecule: MoleculeValidationResponse
    training_descriptors: List[DescriptorItem]
    morgan_fingerprint: Dict[str, Any]
    classification_results: List[ClassificationPredictionItem]
    regression_results: List[RegressionPredictionItem]
    summary: Dict[str, Any]
    warnings: List[str] = Field(default_factory=list)
    disclaimer: str


class EndpointMetadataItem(BaseModel):
    index: int
    task_id: str
    name: str
    category: str
    task_type: str
    unit: str


class BatchPredictResponse(BaseModel):
    total_molecules: int
    valid_molecules: int
    invalid_molecules: int
    processing_status: str
    source_filename: str
    endpoints: List[EndpointMetadataItem]
    invalid_rows: List[Dict[str, Any]]
    combined_rows: List[Dict[str, Any]]
    warnings: List[str] = Field(default_factory=list)
    disclaimer: str


class BatchPdfReportRequest(BaseModel):
    source_filename: str = "batch_screening.csv"
    total_molecules: int
    valid_molecules: int
    invalid_molecules: int
    processing_status: str
    invalid_rows: List[Dict[str, Any]] = Field(default_factory=list)
    combined_rows: List[Dict[str, Any]] = Field(default_factory=list)


class HistorySummaryItem(BaseModel):
    record_id: str
    molecule_name: str
    smiles: str
    date: str
    time: str
    created_at: str
    is_corrupted: bool = False


class HistoryListResponse(BaseModel):
    total: int
    records: List[HistorySummaryItem]


class HistoryDetailResponse(BaseModel):
    record_id: str
    molecule_name: str
    input_smiles: str
    canonical_smiles: str
    created_at: str
    molecule: Optional[MoleculeValidationResponse] = None
    descriptor_dict: Dict[str, float]
    classification_results: List[ClassificationPredictionItem]
    regression_results: List[RegressionPredictionItem]
    disclaimer: str


class DeleteRecordResponse(BaseModel):
    deleted: bool
    record_id: str
