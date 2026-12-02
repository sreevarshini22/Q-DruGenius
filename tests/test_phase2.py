"""Tests for Phase 2: Model loading, exact preprocessing, 22-task CPU inference, and UI."""

from pathlib import Path
import numpy as np
import torch

from config.settings import ADMET_ENDPOINTS, PROJECT_STATS
from utils.prediction import (
    load_models_and_scalers,
    predict_admet,
    preprocess_smiles,
)


ASPIRIN_SMILES = "CC(=O)OC1=CC=CC=C1C(=O)O"


def test_1_model_and_scaler_loading():
    artifacts = load_models_and_scalers(force_reload=True)
    assert not artifacts.classical_model.training
    assert not artifacts.hybrid_model.training
    assert artifacts.descriptor_scaler.n_features_in_ == 8
    assert artifacts.quantum_scaler.n_features_in_ == 8
    assert artifacts.task_names == [str(e["task_id"]) for e in ADMET_ENDPOINTS]
    assert len(artifacts.task_names) == 22


def test_2_preprocessing_dimensions_and_ranges():
    artifacts = load_models_and_scalers()
    prep = preprocess_smiles(ASPIRIN_SMILES, artifacts)

    assert prep.canonical_smiles == "CC(=O)Oc1ccccc1C(=O)O"
    assert prep.fingerprints.shape == (1, 2048)
    assert prep.raw_descriptors.shape == (1, 8)
    assert prep.scaled_descriptors.shape == (1, 8)
    assert prep.x_classical.shape == (1, 2056)
    assert prep.x_quantum.shape == (1, 8)

    assert prep.x_classical.dtype == np.float32
    assert prep.x_quantum.dtype == np.float32
    assert set(np.unique(prep.fingerprints).tolist()).issubset({0.0, 1.0})
    assert np.allclose(prep.x_classical[:, :2048], prep.fingerprints)
    assert np.allclose(prep.x_classical[:, 2048:], prep.raw_descriptors)
    assert np.all(prep.x_quantum >= 0.0) and np.all(prep.x_quantum <= np.pi + 1e-6)
    assert list(prep.descriptor_dict.keys()) == [
        "MolWt",
        "LogP",
        "TPSA",
        "HBD",
        "HBA",
        "RotatableBonds",
        "RingCount",
        "FractionCSP3",
    ]


def test_3_single_molecule_22_endpoint_inference():
    bundle = predict_admet(ASPIRIN_SMILES)
    assert bundle.success, bundle.error_message
    assert bundle.x_classical_shape == (1, 2056)
    assert bundle.x_quantum_shape == (1, 8)
    assert bundle.classical_raw_outputs is not None
    assert bundle.hybrid_raw_outputs is not None
    assert bundle.classical_raw_outputs.shape == (22,)
    assert bundle.hybrid_raw_outputs.shape == (22,)
    assert np.isfinite(bundle.classical_raw_outputs).all()
    assert np.isfinite(bundle.hybrid_raw_outputs).all()

    assert len(bundle.all_results) == PROJECT_STATS["admet_tasks"] == 22
    assert len(bundle.classification_results) == 13
    assert len(bundle.regression_results) == 9

    for row in bundle.classification_results:
        assert 0.0 <= row["Classical Probability"] <= 1.0
        assert 0.0 <= row["Hybrid Probability"] <= 1.0
        assert row["Classical Prediction"] in ("Positive (1)", "Negative (0)")
        assert row["Hybrid Prediction"] in ("Positive (1)", "Negative (0)")

    # Verify deterministic eval() output on repeat call
    bundle_repeat = predict_admet(ASPIRIN_SMILES)
    assert np.allclose(bundle.classical_raw_outputs, bundle_repeat.classical_raw_outputs)
    assert np.allclose(bundle.hybrid_raw_outputs, bundle_repeat.hybrid_raw_outputs)


def test_4_invalid_smiles_returns_clean_user_error():
    bundle = predict_admet("C1CC")
    assert not bundle.success
    assert bundle.error_message
    assert "Traceback" not in bundle.error_message


def test_5_streamlit_predict_admet_ui():
    from streamlit.testing.v1 import AppTest

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(app_path)
    at.run(timeout=20)
    assert not at.exception

    at.sidebar.radio[0].set_value("ADMET Prediction").run(timeout=20)
    assert not at.exception

    at.text_input[0].set_value("Aspirin")
    at.text_input[1].set_value(ASPIRIN_SMILES)
    # Click "Predict ADMET"
    at.button[0].click().run(timeout=30)
    assert not at.exception
    assert len(at.success) == 1
    assert len(at.error) == 0
    # Expect identity, phys summary, cls (13), reg (9), and artifact status dataframes
    assert len(at.dataframe) >= 4
