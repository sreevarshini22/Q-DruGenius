"""Tests for Phase 3: Batch ADMET Prediction."""

from io import BytesIO
from pathlib import Path
from unittest.mock import patch

import pandas as pd

from config.settings import ADMET_ENDPOINTS
from utils.batch_prediction import (
    build_sample_batch_csv_bytes,
    parse_and_validate_batch_csv,
    run_batch_admet_prediction,
)
from utils.prediction import load_models_and_scalers, predict_admet


def test_empty_and_missing_smiles_csv_validation():
    # Empty 0-byte CSV
    df_empty, err_empty = parse_and_validate_batch_csv(BytesIO(b""))
    assert df_empty is None
    assert err_empty and "empty" in err_empty.lower()

    # Header-only 0-row CSV
    df_zero, err_zero = parse_and_validate_batch_csv(BytesIO(b"Name,SMILES\n"))
    assert df_zero is None
    assert err_zero and "zero" in err_zero.lower()

    # Missing SMILES column
    df_missing, err_missing = parse_and_validate_batch_csv(
        BytesIO(b"Name,Formula\nAspirin,C9H8O4\n")
    )
    assert df_missing is None
    assert err_missing and "SMILES" in err_missing

    # Lowercase smiles column gives helpful message
    df_lower, err_lower = parse_and_validate_batch_csv(
        BytesIO(b"smiles\nCCO\n")
    )
    assert df_lower is None
    assert err_lower and "rename" in err_lower.lower()


def test_valid_csv_multiple_molecules_and_exact_22_endpoints():
    sample_bytes = build_sample_batch_csv_bytes()
    df, err = parse_and_validate_batch_csv(BytesIO(sample_bytes))
    assert err is None
    assert df is not None and len(df) == 4

    progress_calls = []

    def on_progress(curr, total, smi):
        progress_calls.append((curr, total, smi))

    # Ensure load_models_and_scalers is warmed once, and not forced to reload per molecule
    load_models_and_scalers()
    with patch("utils.batch_prediction.load_models_and_scalers", wraps=load_models_and_scalers) as spy_load:
        result = run_batch_admet_prediction(df, progress_callback=on_progress)
        assert spy_load.call_count == 1

    assert result.success
    assert result.total_molecules == 4
    assert result.valid_molecules == 4
    assert result.invalid_molecules == 0
    assert result.processing_status == "Completed"
    assert len(progress_calls) == 4
    assert progress_calls[-1][:2] == (4, 4)

    # Verify exact 22 endpoints per model (13 cls * 2 cols + 9 reg * 1 col = 35 cols each)
    cls_tasks = [e["task_id"] for e in ADMET_ENDPOINTS if e["task_type"] == "classification"]
    reg_tasks = [e["task_id"] for e in ADMET_ENDPOINTS if e["task_type"] == "regression"]
    assert len(cls_tasks) == 13 and len(reg_tasks) == 9

    for t in cls_tasks:
        assert f"{t}__Classical_Prob" in result.classical_df.columns
        assert f"{t}__Classical_Class" in result.classical_df.columns
        assert f"{t}__Hybrid_Prob" in result.hybrid_df.columns
        assert f"{t}__Hybrid_Class" in result.hybrid_df.columns
        assert f"{t}__Classical_Prob" in result.combined_df.columns
        assert f"{t}__Hybrid_Prob" in result.combined_df.columns

    for t in reg_tasks:
        assert f"{t}__Classical_Pred" in result.classical_df.columns
        assert f"{t}__Hybrid_Pred" in result.hybrid_df.columns
        assert f"{t}__Classical_Pred" in result.combined_df.columns
        assert f"{t}__Hybrid_Pred" in result.combined_df.columns

    # Verify first row (Aspirin) matches single-molecule Phase 2 prediction exactly
    single = predict_admet("CC(=O)OC1=CC=CC=C1C(=O)O")
    assert result.combined_df.loc[0, "ames__Classical_Prob"] == single.classification_results[0]["Classical Probability"]
    assert result.combined_df.loc[0, "caco2_wang__Hybrid_Pred"] == single.regression_results[0]["Hybrid Prediction"]


def test_mixed_valid_and_invalid_smiles_and_downloadable_csvs():
    csv_bytes = (
        b"Name,SMILES\n"
        b"BadFirst,C1CC\n"
        b"Aspirin,CC(=O)OC1=CC=CC=C1C(=O)O\n"
        b"EmptyRow,\n"
        b"Caffeine,CN1C=NC2=C1C(=O)N(C(=O)N2C)C\n"
    )
    df, err = parse_and_validate_batch_csv(BytesIO(csv_bytes))
    assert err is None and df is not None

    result = run_batch_admet_prediction(df)
    assert result.success
    assert result.total_molecules == 4
    assert result.valid_molecules == 2
    assert result.invalid_molecules == 2
    assert result.processing_status == "Completed with Invalid Rows"
    assert len(result.invalid_df) == 2
    assert list(result.combined_df["Status"]) == ["Invalid", "Valid", "Invalid", "Valid"]

    # Invalid rows must not contain fabricated predictions
    assert pd.isna(result.classical_df.loc[0, "ames__Classical_Prob"])
    assert pd.isna(result.hybrid_df.loc[2, "caco2_wang__Hybrid_Pred"])

    # Verify downloadable CSV strings parse cleanly back via pandas
    for out_df in (result.classical_df, result.hybrid_df, result.combined_df):
        csv_text = out_df.to_csv(index=False)
        reloaded = pd.read_csv(BytesIO(csv_text.encode("utf-8")))
        assert len(reloaded) == 4


def test_streamlit_batch_page_navigation_and_render():
    from streamlit.testing.v1 import AppTest

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(app_path)
    at.run(timeout=20)
    assert not at.exception

    at.sidebar.radio[0].set_value("Batch ADMET Prediction").run(timeout=20)
    assert not at.exception
    assert len(at.info) >= 1
