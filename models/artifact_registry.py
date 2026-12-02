"""Registry for verifying required trained model and preprocessing artifacts."""

from dataclasses import dataclass
from pathlib import Path
from typing import List

from config.settings import (
    BASE_DIR,
    CLASSICAL_CHECKPOINT_PATH,
    HYBRID_CHECKPOINT_PATH,
    QUANTUM_SCALER_FILENAME,
    SCALER_SEARCH_DIRS,
    STANDARD_SCALER_FILENAME,
)


@dataclass
class ArtifactCheck:
    """Represents the presence or absence of a required model/preprocessing artifact."""

    name: str
    expected_location: str
    purpose: str
    is_present: bool
    detected_files: List[str]


def _find_scaler(filename: str) -> List[str]:
    hits: List[str] = []
    for d in SCALER_SEARCH_DIRS:
        candidate = d / filename
        if candidate.is_file():
            hits.append(str(candidate.relative_to(BASE_DIR)))
    return hits


def inspect_required_artifacts() -> List[ArtifactCheck]:
    """Inspect the workspace for all artifacts needed for exact Phase 2 inference."""
    arch_file = BASE_DIR / "models" / "architectures.py"
    std_hits = _find_scaler(STANDARD_SCALER_FILENAME)
    mm_hits = _find_scaler(QUANTUM_SCALER_FILENAME)

    val_metrics_hits = [
        str(p.relative_to(BASE_DIR))
        for p in (
            BASE_DIR / "models" / "validation_metrics.json",
            BASE_DIR / "models" / "validation_metrics.csv",
            BASE_DIR / "results" / "classical_vs_hybrid_metrics_22tasks.csv",
        )
        if p.exists()
    ]

    return [
        ArtifactCheck(
            name="Classical PyTorch Checkpoint",
            expected_location="models/saved_models/best_classical_admet.pt",
            purpose="Trained weights for the 22-task ClassicalADMET model.",
            is_present=CLASSICAL_CHECKPOINT_PATH.is_file(),
            detected_files=(
                [str(CLASSICAL_CHECKPOINT_PATH.relative_to(BASE_DIR))]
                if CLASSICAL_CHECKPOINT_PATH.is_file()
                else []
            ),
        ),
        ArtifactCheck(
            name="Hybrid Quantum-Classical PyTorch Checkpoint",
            expected_location="models/saved_models/best_hybrid_admet.pt",
            purpose="Trained weights for the 8-qubit, 2-layer HybridQuantumADMET model.",
            is_present=HYBRID_CHECKPOINT_PATH.is_file(),
            detected_files=(
                [str(HYBRID_CHECKPOINT_PATH.relative_to(BASE_DIR))]
                if HYBRID_CHECKPOINT_PATH.is_file()
                else []
            ),
        ),
        ArtifactCheck(
            name="Exact Model Architecture Definitions",
            expected_location="models/architectures.py",
            purpose="Reconstructed ClassicalADMET and HybridQuantumADMET definitions.",
            is_present=arch_file.is_file(),
            detected_files=[str(arch_file.relative_to(BASE_DIR))] if arch_file.is_file() else [],
        ),
        ArtifactCheck(
            name="Training Scalers (Standard + Quantum MinMax)",
            expected_location="scalers/ (or models/scalers/)",
            purpose="descriptor_standard_scaler.pkl and quantum_minmax_scaler.pkl for 8 RDKit descriptors.",
            is_present=len(std_hits) > 0 and len(mm_hits) > 0,
            detected_files=std_hits + mm_hits,
        ),
        ArtifactCheck(
            name="22 ADMET Task Metadata & Ordering",
            expected_location="config/settings.py (verified against best_classical_admet.pt)",
            purpose="Exact names, index ordering (0..21), 13 classification and 9 regression tasks.",
            is_present=True,
            detected_files=["config/settings.py"],
        ),
        ArtifactCheck(
            name="Existing Validation Performance Metrics (Phase 4)",
            expected_location="results/classical_vs_hybrid_metrics_22tasks.csv (optional for Phase 2)",
            purpose="Recorded validation metrics for Classical vs. Hybrid comparison.",
            is_present=len(val_metrics_hits) > 0,
            detected_files=val_metrics_hits,
        ),
    ]
