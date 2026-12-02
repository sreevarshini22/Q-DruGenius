"""Non-sensitive system health checks for Q-DruGenius deployment readiness."""

import importlib.util
from pathlib import Path
from typing import Dict, List, Optional

from config.settings import (
    CLASSICAL_CHECKPOINT_PATH,
    HYBRID_CHECKPOINT_PATH,
    QUANTUM_SCALER_FILENAME,
    STANDARD_SCALER_FILENAME,
)
from utils.history_manager import HistoryManagerError, init_history_db
from utils.prediction import (
    PredictionEngineError,
    load_models_and_scalers,
    resolve_scaler_path,
)


def _module_available(module_name: str) -> bool:
    return importlib.util.find_spec(module_name) is not None


def get_system_health_status(
    db_path: Optional[Path] = None,
    verify_engine_load: bool = True,
) -> List[Dict[str, str]]:
    """Return non-sensitive health status rows for checkpoints, scalers, DB, and engine.

    Never exposes local absolute file paths, OS usernames, or credentials.
    """
    rows: List[Dict[str, str]] = []

    if CLASSICAL_CHECKPOINT_PATH.is_file():
        size_mb = CLASSICAL_CHECKPOINT_PATH.stat().st_size / (1024 * 1024)
        rows.append(
            {
                "Component": "Classical Checkpoint",
                "Status": "Ready",
                "Details": f"best_classical_admet.pt available ({size_mb:.2f} MB)",
            }
        )
    else:
        rows.append(
            {
                "Component": "Classical Checkpoint",
                "Status": "Missing",
                "Details": "best_classical_admet.pt not detected",
            }
        )

    if HYBRID_CHECKPOINT_PATH.is_file():
        size_mb = HYBRID_CHECKPOINT_PATH.stat().st_size / (1024 * 1024)
        rows.append(
            {
                "Component": "Hybrid Checkpoint",
                "Status": "Ready",
                "Details": f"best_hybrid_admet.pt available ({size_mb:.2f} MB)",
            }
        )
    else:
        rows.append(
            {
                "Component": "Hybrid Checkpoint",
                "Status": "Missing",
                "Details": "best_hybrid_admet.pt not detected",
            }
        )

    std_ok = resolve_scaler_path(STANDARD_SCALER_FILENAME) is not None
    rows.append(
        {
            "Component": "Descriptor Scaler",
            "Status": "Ready" if std_ok else "Missing",
            "Details": (
                "descriptor_standard_scaler.pkl available"
                if std_ok
                else "descriptor_standard_scaler.pkl not detected"
            ),
        }
    )

    mm_ok = resolve_scaler_path(QUANTUM_SCALER_FILENAME) is not None
    rows.append(
        {
            "Component": "Quantum MinMax Scaler",
            "Status": "Ready" if mm_ok else "Missing",
            "Details": (
                "quantum_minmax_scaler.pkl available"
                if mm_ok
                else "quantum_minmax_scaler.pkl not detected"
            ),
        }
    )

    try:
        init_history_db(db_path=db_path)
        rows.append(
            {
                "Component": "SQLite History Database",
                "Status": "Ready",
                "Details": "Local SQLite storage initialized and writable",
            }
        )
    except HistoryManagerError:
        rows.append(
            {
                "Component": "SQLite History Database",
                "Status": "Unavailable",
                "Details": "Unable to initialize writable local SQLite storage",
            }
        )

    if verify_engine_load:
        try:
            artifacts = load_models_and_scalers()
            rows.append(
                {
                    "Component": "Prediction Engine Initialization",
                    "Status": "Ready",
                    "Details": (
                        f"CPU models initialized ({len(artifacts.task_names)} endpoints verified)"
                    ),
                }
            )
        except PredictionEngineError:
            rows.append(
                {
                    "Component": "Prediction Engine Initialization",
                    "Status": "Unavailable",
                    "Details": "Trained checkpoints or scalers could not be initialized",
                }
            )
        except Exception:
            rows.append(
                {
                    "Component": "Prediction Engine Initialization",
                    "Status": "Unavailable",
                    "Details": "Prediction engine failed initialization check",
                }
            )

    runtime_checks = {
        "PyTorch": _module_available("torch"),
        "RDKit": _module_available("rdkit"),
        "PennyLane": _module_available("pennylane"),
        "Altair": _module_available("altair"),
        "Matplotlib": _module_available("matplotlib"),
    }
    missing_pkgs = [name for name, ok in runtime_checks.items() if not ok]
    rows.append(
        {
            "Component": "Core Scientific Runtimes",
            "Status": "Ready" if not missing_pkgs else "Degraded",
            "Details": (
                "PyTorch, RDKit, PennyLane, Altair, Matplotlib available"
                if not missing_pkgs
                else f"Missing package(s): {', '.join(missing_pkgs)}"
            ),
        }
    )

    return rows
