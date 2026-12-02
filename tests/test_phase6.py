"""Tests for Phase 6: Research Dashboard and Prediction Analytics."""

from datetime import date, datetime
from io import BytesIO
from pathlib import Path

import pandas as pd

from utils.analytics import (
    build_dashboard_datasets,
    filter_history_records,
    get_verified_validation_metrics,
    load_all_valid_history_details,
)
from utils.history_manager import init_history_db, save_prediction_record
from utils.prediction import predict_admet


ASPIRIN_SMILES = "CC(=O)OC1=CC=CC=C1C(=O)O"
CAFFEINE_SMILES = "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"


def test_verified_validation_metrics_match_notebook():
    metrics = get_verified_validation_metrics()
    cls_df = metrics["classification_macro"]
    reg_df = metrics["regression_macro"]
    reg_tasks_df = metrics["regression_taskwise"]

    assert list(cls_df["Model"]) == ["Classical", "Hybrid"]
    assert cls_df.loc[0, "ROC_AUC"] == 0.7145
    assert cls_df.loc[1, "ROC_AUC"] == 0.7248
    assert cls_df.loc[0, "Accuracy"] == 0.7334
    assert cls_df.loc[1, "Accuracy"] == 0.7310

    assert reg_df.loc[0, "MAE"] == 10.9312
    assert reg_df.loc[1, "MAE"] == 11.1216
    assert reg_df.loc[0, "R2"] == 0.0847
    assert reg_df.loc[1, "R2"] == 0.1808
    assert len(reg_tasks_df) == 9


def test_dashboard_summary_filtering_and_csv_export(tmp_path):
    db_path = tmp_path / "dash_history.db"
    init_history_db(db_path)

    asp = predict_admet(ASPIRIN_SMILES)
    caf = predict_admet(CAFFEINE_SMILES)
    assert asp.success and caf.success

    save_prediction_record(
        asp, ASPIRIN_SMILES, "Aspirin", db_path=db_path,
        created_at=datetime(2026, 12, 1, 10, 0, 0),
    )
    save_prediction_record(
        caf, CAFFEINE_SMILES, "Caffeine", db_path=db_path,
        created_at=datetime(2026, 12, 2, 11, 0, 0),
    )
    save_prediction_record(
        asp, ASPIRIN_SMILES, "Aspirin-Repeat", db_path=db_path,
        created_at=datetime(2026, 12, 2, 12, 0, 0),
    )

    details, corrupted = load_all_valid_history_details(db_path=db_path)
    assert corrupted == 0
    assert len(details) == 3

    ds_all = build_dashboard_datasets(details)
    summary = ds_all["summary"]
    assert summary["total_records"] == 3
    assert summary["unique_molecules"] == 2
    assert summary["successful_predictions"] == 3
    assert summary["classification_endpoints"] == 13
    assert summary["regression_endpoints"] == 9
    assert len(ds_all["endpoints_df"]) == 3 * 22

    # Filter by molecule name
    asp_only = filter_history_records(details, molecule_query="aspirin")
    assert len(asp_only) == 2

    # Filter by date range
    dec2_only = filter_history_records(
        details,
        start_date=date(2026, 12, 2),
        end_date=date(2026, 12, 2),
    )
    assert len(dec2_only) == 2

    # CSV round-trip
    csv_bytes = ds_all["endpoints_df"].to_csv(index=False).encode("utf-8")
    reloaded = pd.read_csv(BytesIO(csv_bytes))
    assert len(reloaded) == 66


def test_streamlit_research_dashboard_empty_and_populated(tmp_path):
    from streamlit.testing.v1 import AppTest

    db_path = tmp_path / "ui_dash.db"
    init_history_db(db_path)
    app_path = Path(__file__).resolve().parent.parent / "app.py"

    # 1. Empty history load
    at_empty = AppTest.from_file(app_path)
    at_empty.session_state["_history_db_path"] = db_path
    at_empty.run(timeout=20)
    at_empty.sidebar.radio[0].set_value("Research Dashboard").run(timeout=20)
    assert not at_empty.exception
    assert len(at_empty.info) >= 2  # Empty history prompt + validation separation notice

    # 2. Populated history load + filter + charts
    asp = predict_admet(ASPIRIN_SMILES)
    caf = predict_admet(CAFFEINE_SMILES)
    save_prediction_record(asp, ASPIRIN_SMILES, "Aspirin", db_path=db_path)
    save_prediction_record(caf, CAFFEINE_SMILES, "Caffeine", db_path=db_path)

    at_full = AppTest.from_file(app_path)
    at_full.session_state["_history_db_path"] = db_path
    at_full.run(timeout=20)
    at_full.sidebar.radio[0].set_value("Research Dashboard").run(timeout=20)
    assert not at_full.exception

    # Filter down to Aspirin
    at_full.text_input[0].set_value("Aspirin").run(timeout=20)
    assert not at_full.exception
