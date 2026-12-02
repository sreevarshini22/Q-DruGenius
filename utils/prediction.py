"""Modular ADMET prediction engine for Q-DruGenius (Phase 2).

Loads existing trained Classical and Hybrid Quantum-Classical PyTorch
checkpoints and scikit-learn scalers on CPU, reproduces the exact 2056-feature
and 8-feature preprocessing from Q-DruGenius_Development.ipynb, and returns
predictions for all 22 ADMET endpoints (13 classification, 9 regression).
"""

from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple
import warnings

import joblib
import numpy as np
import torch

from config.settings import (
    ADMET_ENDPOINTS,
    CLASSICAL_CHECKPOINT_PATH,
    CLASSIFICATION_THRESHOLD,
    HYBRID_CHECKPOINT_PATH,
    MORGAN_NBITS,
    MORGAN_RADIUS,
    PROJECT_STATS,
    QUANTUM_SCALER_FILENAME,
    SCALER_SEARCH_DIRS,
    STANDARD_SCALER_FILENAME,
    TRAINING_DESCRIPTOR_NAMES,
)
from models.architectures import ClassicalADMET, HybridQuantumADMET


class PredictionEngineError(Exception):
    """User-safe error raised when model loading, preprocessing, or inference fails."""


@dataclass
class LoadedArtifacts:
    """Container holding verified CPU models, scalers, and compatibility notes."""

    classical_model: ClassicalADMET
    hybrid_model: HybridQuantumADMET
    descriptor_scaler: object
    quantum_scaler: object
    task_names: List[str]
    classical_epoch: Optional[int] = None
    hybrid_epoch: Optional[int] = None
    warnings: List[str] = field(default_factory=list)


@dataclass
class PreprocessedInputs:
    """Exact classical (1, 2056) and quantum (1, 8) model inputs."""

    canonical_smiles: str
    fingerprints: np.ndarray  # shape (1, 2048), float32
    raw_descriptors: np.ndarray  # shape (1, 8), float32
    scaled_descriptors: np.ndarray  # shape (1, 8), float32
    x_classical: np.ndarray  # shape (1, 2056), float32
    x_quantum: np.ndarray  # shape (1, 8), float32 in [0, pi]
    descriptor_dict: Dict[str, float]


@dataclass
class ADMETPredictionBundle:
    """Structured predictions across all 22 ADMET endpoints for one molecule."""

    success: bool
    canonical_smiles: Optional[str] = None
    descriptor_dict: Dict[str, float] = field(default_factory=dict)
    x_classical_shape: Optional[Tuple[int, int]] = None
    x_quantum_shape: Optional[Tuple[int, int]] = None
    classical_raw_outputs: Optional[np.ndarray] = None
    hybrid_raw_outputs: Optional[np.ndarray] = None
    classification_results: List[Dict[str, object]] = field(default_factory=list)
    regression_results: List[Dict[str, object]] = field(default_factory=list)
    all_results: List[Dict[str, object]] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)
    error_message: Optional[str] = None


_CACHED_ARTIFACTS: Optional[LoadedArtifacts] = None


def resolve_scaler_path(filename: str) -> Optional[Path]:
    """Locate a scaler file across configured directories without moving files."""
    for directory in SCALER_SEARCH_DIRS:
        candidate = directory / filename
        if candidate.is_file():
            return candidate
    return None


def _load_scaler_safely(path: Path, expected_class_name: str, compat_warnings: List[str]):
    """Load a verified scikit-learn scaler and check expected dimensions."""
    from sklearn.exceptions import InconsistentVersionWarning

    with warnings.catch_warnings(record=True) as caught:
        warnings.simplefilter("always", InconsistentVersionWarning)
        scaler = joblib.load(path)

    for w in caught:
        if issubclass(w.category, InconsistentVersionWarning):
            compat_warnings.append(
                f"{path.name}: {w.message}"
            )

    if type(scaler).__name__ != expected_class_name:
        raise PredictionEngineError(
            f"Incompatible scaler in '{path.name}': expected {expected_class_name}, "
            f"found {type(scaler).__name__}."
        )

    n_features = getattr(scaler, "n_features_in_", None)
    if n_features != len(TRAINING_DESCRIPTOR_NAMES):
        raise PredictionEngineError(
            f"Incompatible scaler feature count in '{path.name}': expected 8, got {n_features}."
        )
    return scaler


def load_models_and_scalers(force_reload: bool = False) -> LoadedArtifacts:
    """Load both trained PyTorch checkpoints and both scalers on CPU in eval mode."""
    global _CACHED_ARTIFACTS
    if _CACHED_ARTIFACTS is not None and not force_reload:
        return _CACHED_ARTIFACTS

    missing_items: List[str] = []
    if not CLASSICAL_CHECKPOINT_PATH.is_file():
        missing_items.append(f"models/saved_models/{CLASSICAL_CHECKPOINT_PATH.name}")
    if not HYBRID_CHECKPOINT_PATH.is_file():
        missing_items.append(f"models/saved_models/{HYBRID_CHECKPOINT_PATH.name}")

    std_scaler_path = resolve_scaler_path(STANDARD_SCALER_FILENAME)
    mm_scaler_path = resolve_scaler_path(QUANTUM_SCALER_FILENAME)
    if std_scaler_path is None:
        missing_items.append(f"scalers/{STANDARD_SCALER_FILENAME} (or models/scalers/)")
    if mm_scaler_path is None:
        missing_items.append(f"scalers/{QUANTUM_SCALER_FILENAME} (or models/scalers/)")

    if missing_items:
        raise PredictionEngineError(
            "Required trained model or scaler file(s) are missing: "
            + ", ".join(missing_items)
        )

    compat_warnings: List[str] = []

    try:
        classical_ckpt = torch.load(
            CLASSICAL_CHECKPOINT_PATH,
            map_location=torch.device("cpu"),
            weights_only=True,
        )
        hybrid_ckpt = torch.load(
            HYBRID_CHECKPOINT_PATH,
            map_location=torch.device("cpu"),
            weights_only=True,
        )
    except Exception as exc:
        raise PredictionEngineError(
            "Unable to load trained PyTorch checkpoints safely on CPU."
        ) from exc

    expected_task_names = [str(item["task_id"]) for item in ADMET_ENDPOINTS]
    ckpt_task_names = classical_ckpt.get("task_names") if isinstance(classical_ckpt, dict) else None
    if ckpt_task_names is not None and list(ckpt_task_names) != expected_task_names:
        raise PredictionEngineError(
            "Task ordering mismatch between classical checkpoint metadata and application config."
        )

    classical_state = (
        classical_ckpt["model_state_dict"]
        if isinstance(classical_ckpt, dict) and "model_state_dict" in classical_ckpt
        else classical_ckpt
    )
    hybrid_state = (
        hybrid_ckpt["model_state_dict"]
        if isinstance(hybrid_ckpt, dict) and "model_state_dict" in hybrid_ckpt
        else hybrid_ckpt
    )

    try:
        classical_model = ClassicalADMET(
            input_dim=PROJECT_STATS["input_features"],
            hidden_dim=512,
            num_tasks=PROJECT_STATS["admet_tasks"],
        )
        classical_model.load_state_dict(classical_state, strict=True)
        classical_model.to(torch.device("cpu"))
        classical_model.eval()

        hybrid_model = HybridQuantumADMET(
            input_dim=PROJECT_STATS["input_features"],
            quantum_dim=PROJECT_STATS["qubits"],
            output_dim=PROJECT_STATS["admet_tasks"],
            n_layers=PROJECT_STATS["quantum_layers"],
        )
        hybrid_model.load_state_dict(hybrid_state, strict=True)
        hybrid_model.to(torch.device("cpu"))
        hybrid_model.eval()
    except Exception as exc:
        raise PredictionEngineError(
            "Checkpoint weights do not match the verified ClassicalADMET or HybridQuantumADMET architecture."
        ) from exc

    try:
        descriptor_scaler = _load_scaler_safely(
            std_scaler_path, "StandardScaler", compat_warnings
        )
        quantum_scaler = _load_scaler_safely(
            mm_scaler_path, "MinMaxScaler", compat_warnings
        )
    except PredictionEngineError:
        raise
    except Exception as exc:
        raise PredictionEngineError(
            "Unable to load preprocessing scaler files."
        ) from exc

    _CACHED_ARTIFACTS = LoadedArtifacts(
        classical_model=classical_model,
        hybrid_model=hybrid_model,
        descriptor_scaler=descriptor_scaler,
        quantum_scaler=quantum_scaler,
        task_names=expected_task_names,
        classical_epoch=classical_ckpt.get("epoch") if isinstance(classical_ckpt, dict) else None,
        hybrid_epoch=hybrid_ckpt.get("epoch") if isinstance(hybrid_ckpt, dict) else None,
        warnings=compat_warnings,
    )
    return _CACHED_ARTIFACTS


def preprocess_smiles(smiles: str, artifacts: LoadedArtifacts) -> PreprocessedInputs:
    """Reproduce exact training preprocessing for a single SMILES string.

    Follows Cells 193, 196, and 197 of Q-DruGenius_Development.ipynb:
    - Canonicalize SMILES with RDKit
    - Compute 2048-bit Morgan fingerprint (radius=2)
    - Compute the 8 ordered RDKit descriptors
    - Concatenate [2048 FP bits, 8 raw descriptors] -> (1, 2056) classical input
    - Transform 8 descriptors via StandardScaler -> MinMaxScaler(0, pi) -> clip[0, pi]
      for the (1, 8) quantum branch input
    """
    cleaned = (smiles or "").strip()
    if not cleaned:
        raise PredictionEngineError("Please enter a molecular SMILES string.")
    if any(ch.isspace() for ch in cleaned):
        raise PredictionEngineError("SMILES strings cannot contain spaces or whitespace.")

    try:
        from rdkit import Chem, DataStructs
        from rdkit.Chem import AllChem, Descriptors, rdMolDescriptors
    except ImportError as exc:
        raise PredictionEngineError(
            "RDKit is required for molecular preprocessing but is not available."
        ) from exc

    mol = Chem.MolFromSmiles(cleaned)
    if mol is None or mol.GetNumAtoms() == 0:
        raise PredictionEngineError(
            "Invalid SMILES string. Please check the chemical notation and try again."
        )

    # Match Cell 193 + Cell 196 canonicalization step
    canonical_smiles = Chem.MolToSmiles(mol, canonical=True)
    canon_mol = Chem.MolFromSmiles(canonical_smiles)
    if canon_mol is None:
        raise PredictionEngineError("Could not canonicalize the provided molecule.")

    # Morgan fingerprint: radius 2, 2048 bits (Cell 196)
    fp = AllChem.GetMorganFingerprintAsBitVect(
        canon_mol, radius=MORGAN_RADIUS, nBits=MORGAN_NBITS
    )
    fp_array = np.zeros((MORGAN_NBITS,), dtype=np.float32)
    DataStructs.ConvertToNumpyArray(fp, fp_array)

    # Eight RDKit descriptors in exact training order (Cell 196)
    descriptor_functions = [
        Descriptors.MolWt,
        Descriptors.MolLogP,
        Descriptors.TPSA,
        Descriptors.NumHDonors,
        Descriptors.NumHAcceptors,
        Descriptors.NumRotatableBonds,
        rdMolDescriptors.CalcNumRings,
        rdMolDescriptors.CalcFractionCSP3,
    ]
    raw_desc_1d = np.array(
        [func(canon_mol) for func in descriptor_functions],
        dtype=np.float32,
    )

    if not np.isfinite(fp_array).all() or not np.isfinite(raw_desc_1d).all():
        raise PredictionEngineError(
            "Computed molecular features contain non-finite values for this structure."
        )

    fp_2d = fp_array.reshape(1, MORGAN_NBITS)
    desc_2d = raw_desc_1d.reshape(1, len(TRAINING_DESCRIPTOR_NAMES))

    # Classical input: [fingerprints (2048), raw descriptors (8)] -> (1, 2056)
    x_classical = np.concatenate([fp_2d, desc_2d], axis=1).astype(np.float32)

    # Quantum input: StandardScaler -> MinMaxScaler(0, pi) -> clip(0, pi) -> (1, 8)
    desc_scaled = artifacts.descriptor_scaler.transform(desc_2d).astype(np.float32)
    x_quantum = artifacts.quantum_scaler.transform(desc_scaled)
    x_quantum = np.clip(x_quantum, 0.0, np.pi).astype(np.float32)

    if not np.isfinite(x_classical).all() or not np.isfinite(x_quantum).all():
        raise PredictionEngineError(
            "Scaled model input features contain non-finite values."
        )

    descriptor_dict = {
        name: float(raw_desc_1d[idx])
        for idx, name in enumerate(TRAINING_DESCRIPTOR_NAMES)
    }

    return PreprocessedInputs(
        canonical_smiles=canonical_smiles,
        fingerprints=fp_2d,
        raw_descriptors=desc_2d,
        scaled_descriptors=desc_scaled,
        x_classical=x_classical,
        x_quantum=x_quantum,
        descriptor_dict=descriptor_dict,
    )


def _sigmoid(logit: float) -> float:
    """Numerically stable sigmoid matching Cell 220 evaluation code."""
    clipped = float(np.clip(logit, -50.0, 50.0))
    return float(1.0 / (1.0 + np.exp(-clipped)))


def predict_admet(smiles: str) -> ADMETPredictionBundle:
    """Run CPU inference for both Classical and Hybrid models on a single SMILES string."""
    try:
        artifacts = load_models_and_scalers()
        inputs = preprocess_smiles(smiles, artifacts)

        x_classical_t = torch.tensor(inputs.x_classical, dtype=torch.float32)
        x_quantum_t = torch.tensor(inputs.x_quantum, dtype=torch.float32)

        artifacts.classical_model.eval()
        artifacts.hybrid_model.eval()

        with torch.no_grad():
            classical_out = artifacts.classical_model(x_classical_t).cpu().numpy()
            hybrid_out = artifacts.hybrid_model(x_classical_t, x_quantum_t).cpu().numpy()

        expected_shape = (1, PROJECT_STATS["admet_tasks"])
        if classical_out.shape != expected_shape or hybrid_out.shape != expected_shape:
            return ADMETPredictionBundle(
                success=False,
                error_message="Model output shape did not match the expected 22 ADMET endpoints.",
            )

        classical_vec = classical_out[0]
        hybrid_vec = hybrid_out[0]

        if not np.isfinite(classical_vec).all() or not np.isfinite(hybrid_vec).all():
            return ADMETPredictionBundle(
                success=False,
                error_message="Model inference produced non-finite prediction values.",
            )

        classification_results: List[Dict[str, object]] = []
        regression_results: List[Dict[str, object]] = []
        all_results: List[Dict[str, object]] = []

        for endpoint in ADMET_ENDPOINTS:
            idx = int(endpoint["index"])
            task_type = str(endpoint["task_type"])
            c_raw = float(classical_vec[idx])
            h_raw = float(hybrid_vec[idx])

            if task_type == "classification":
                c_prob = _sigmoid(c_raw)
                h_prob = _sigmoid(h_raw)
                c_label = "Positive (1)" if c_prob >= CLASSIFICATION_THRESHOLD else "Negative (0)"
                h_label = "Positive (1)" if h_prob >= CLASSIFICATION_THRESHOLD else "Negative (0)"

                cls_row = {
                    "Index": idx,
                    "Task ID": endpoint["task_id"],
                    "Endpoint": endpoint["name"],
                    "ADMET Pillar": endpoint["category"],
                    "Classical Probability": round(c_prob, 4),
                    "Classical Prediction": c_label,
                    "Hybrid Probability": round(h_prob, 4),
                    "Hybrid Prediction": h_label,
                    "Threshold": CLASSIFICATION_THRESHOLD,
                }
                classification_results.append(cls_row)
                all_results.append(
                    {
                        "Index": idx,
                        "Task ID": endpoint["task_id"],
                        "Endpoint": endpoint["name"],
                        "ADMET Pillar": endpoint["category"],
                        "Task Type": "Classification",
                        "Classical Output": f"{c_label} (p={c_prob:.4f})",
                        "Hybrid Output": f"{h_label} (p={h_prob:.4f})",
                        "Unit / Scale": endpoint["unit"],
                    }
                )
            else:
                reg_row = {
                    "Index": idx,
                    "Task ID": endpoint["task_id"],
                    "Endpoint": endpoint["name"],
                    "ADMET Pillar": endpoint["category"],
                    "Classical Prediction": round(c_raw, 4),
                    "Hybrid Prediction": round(h_raw, 4),
                    "Unit / Scale": endpoint["unit"],
                }
                regression_results.append(reg_row)
                all_results.append(
                    {
                        "Index": idx,
                        "Task ID": endpoint["task_id"],
                        "Endpoint": endpoint["name"],
                        "ADMET Pillar": endpoint["category"],
                        "Task Type": "Regression",
                        "Classical Output": f"{c_raw:.4f}",
                        "Hybrid Output": f"{h_raw:.4f}",
                        "Unit / Scale": endpoint["unit"],
                    }
                )

        return ADMETPredictionBundle(
            success=True,
            canonical_smiles=inputs.canonical_smiles,
            descriptor_dict=inputs.descriptor_dict,
            x_classical_shape=tuple(inputs.x_classical.shape),
            x_quantum_shape=tuple(inputs.x_quantum.shape),
            classical_raw_outputs=classical_vec,
            hybrid_raw_outputs=hybrid_vec,
            classification_results=classification_results,
            regression_results=regression_results,
            all_results=all_results,
            warnings=artifacts.warnings,
        )

    except PredictionEngineError as exc:
        return ADMETPredictionBundle(
            success=False,
            error_message=str(exc),
        )
    except Exception:
        return ADMETPredictionBundle(
            success=False,
            error_message=(
                "An unexpected issue occurred while running ADMET model inference. "
                "Please verify the SMILES input and model artifact availability."
            ),
        )
