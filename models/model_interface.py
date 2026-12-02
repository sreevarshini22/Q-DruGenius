"""Model interface helpers providing verified architecture status for Q-DruGenius."""

from pathlib import Path
from typing import Dict, List

from config.settings import (
    CLASSICAL_CHECKPOINT_PATH,
    HYBRID_CHECKPOINT_PATH,
    PROJECT_STATS,
    SAVED_MODELS_DIR,
)


def check_pytorch_available() -> bool:
    """Return True if PyTorch can be imported, without crashing if missing."""
    try:
        import torch  # noqa: F401
        return True
    except ImportError:
        return False


def list_saved_model_files() -> List[Path]:
    """List any existing .pt or .pth checkpoint files in models/saved_models/."""
    if not SAVED_MODELS_DIR.exists():
        return []
    files = list(SAVED_MODELS_DIR.glob("*.pt")) + list(SAVED_MODELS_DIR.glob("*.pth"))
    return sorted(files)


def get_model_architecture_summary() -> Dict[str, Dict[str, str]]:
    """Return verified structural descriptions and live integration status."""
    tasks = PROJECT_STATS["admet_tasks"]
    qubits = PROJECT_STATS["qubits"]
    layers = PROJECT_STATS["quantum_layers"]

    c_ready = CLASSICAL_CHECKPOINT_PATH.is_file()
    h_ready = HYBRID_CHECKPOINT_PATH.is_file()

    return {
        "Classical Baseline Model": {
            "framework": "PyTorch (ClassicalADMET: 2056 -> 512 -> 256 -> 128 -> 22)",
            "learning_paradigm": f"Multi-Task Classical Neural Network ({tasks} ADMET tasks)",
            "quantum_circuit": "None (0 qubits, 0 quantum layers)",
            "integration_status": "Ready (CPU Inference)" if c_ready else "Checkpoint Missing",
        },
        "Hybrid Quantum-Classical Model": {
            "framework": "PyTorch + PennyLane (HybridQuantumADMET)",
            "learning_paradigm": f"Multi-Task Hybrid Neural Network ({tasks} ADMET tasks)",
            "quantum_circuit": f"{qubits} Qubits, {layers} Quantum Layers (RY AngleEmbedding, Rot, Ring CNOT, Pauli-Z)",
            "integration_status": "Ready (CPU Simulator)" if h_ready else "Checkpoint Missing",
        },
    }
