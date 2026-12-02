"""Unit tests for Phase 1: Molecule input, SMILES validation, visualization, and artifact inspection."""

from pathlib import Path
import pytest

from models.artifact_registry import inspect_required_artifacts
from utils.chemistry import compute_training_features, validate_smiles


def test_empty_smiles_returns_meaningful_error():
    res = validate_smiles("   ")
    assert not res.is_valid
    assert res.error_message
    assert "enter a SMILES" in res.error_message


def test_whitespace_inside_smiles_returns_meaningful_error():
    res = validate_smiles("CCO extra")
    assert not res.is_valid
    assert res.error_message
    assert "spaces" in res.error_message.lower()


def test_missing_training_preprocessing_refuses_to_guess():
    status = compute_training_features("CCO")
    assert status["ready"] is False
    assert "not yet present" in status["error"]


def test_artifact_registry_reports_all_six_checks():
    checks = inspect_required_artifacts()
    assert len(checks) == 6
    by_name = {c.name: c for c in checks}
    assert by_name["Classical PyTorch Checkpoint"].is_present is True
    assert by_name["Hybrid Quantum-Classical PyTorch Checkpoint"].is_present is True
    assert by_name["Exact Model Architecture Definitions"].is_present is True
    assert by_name["Training Scalers (Standard + Quantum MinMax)"].is_present is True
    assert by_name["22 ADMET Task Metadata & Ordering"].is_present is True
    assert isinstance(by_name["Existing Validation Performance Metrics (Phase 4)"].is_present, bool)


def test_valid_and_invalid_smiles_with_rdkit_if_installed():
    probe = validate_smiles("CC(=O)OC1=CC=CC=C1C(=O)O", molecule_name="Aspirin")
    if not probe.rdkit_available:
        pytest.skip("RDKit not installed in active Python environment")

    assert probe.is_valid
    assert probe.molecule_name == "Aspirin"
    assert probe.formula == "C9H8O4"
    assert probe.canonical_smiles == "CC(=O)Oc1ccccc1C(=O)O"
    assert probe.heavy_atom_count == 13
    assert probe.image is not None or probe.svg is not None

    invalid = validate_smiles("C1CC")
    assert not invalid.is_valid
    assert invalid.error_message

    salt = validate_smiles("CC(=O)O.[Na+]")
    assert salt.is_valid
    assert salt.fragment_count == 2
    assert len(salt.warnings) == 1


def test_streamlit_phase1_ui_flow():
    from streamlit.testing.v1 import AppTest

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(app_path)
    at.run(timeout=20)
    assert not at.exception

    # Navigate to ADMET Prediction (Phase 1)
    at.sidebar.radio[0].set_value("ADMET Prediction").run(timeout=20)
    assert not at.exception

    # Test valid SMILES submission
    at.text_input[0].set_value("Aspirin")
    at.text_input[1].set_value("CC(=O)OC1=CC=CC=C1C(=O)O")
    at.button[0].click().run(timeout=20)
    assert not at.exception
    assert len(at.success) == 1

    # Test invalid SMILES submission
    at.text_input[1].set_value("C1CC")
    at.button[0].click().run(timeout=20)
    assert not at.exception
    assert len(at.error) == 1

    # Verify remaining pages still render cleanly
    for page in ("Model Comparison", "About Project"):
        at.sidebar.radio[0].set_value(page).run(timeout=20)
        assert not at.exception

