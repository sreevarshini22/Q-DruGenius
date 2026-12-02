"""Tests for Phase 5: Prediction History and Local SQLite Record Management."""

from io import BytesIO
from pathlib import Path
import sqlite3

import pytest
from pypdf import PdfReader

from utils.chemistry import validate_smiles
from utils.history_manager import (
    HistoryManagerError,
    delete_record,
    get_record,
    init_history_db,
    list_records,
    save_prediction_record,
)
from utils.prediction import ADMETPredictionBundle, predict_admet
from utils.report_generator import generate_single_molecule_pdf


ASPIRIN_SMILES = "CC(=O)OC1=CC=CC=C1C(=O)O"
CAFFEINE_SMILES = "CN1C=NC2=C1C(=O)N(C(=O)N2C)C"


def test_save_retrieve_search_persistence_and_delete(tmp_path):
    db_path = tmp_path / "history.db"
    init_history_db(db_path)

    aspirin_pred = predict_admet(ASPIRIN_SMILES)
    caffeine_pred = predict_admet(CAFFEINE_SMILES)
    assert aspirin_pred.success and caffeine_pred.success

    rid1 = save_prediction_record(aspirin_pred, ASPIRIN_SMILES, "Aspirin", db_path=db_path)
    rid2 = save_prediction_record(caffeine_pred, CAFFEINE_SMILES, "Caffeine", db_path=db_path)
    assert rid1 != rid2

    # Confirm persistence by reopening against the same SQLite file
    all_rows = list_records(db_path=db_path)
    assert len(all_rows) == 2

    # Search by molecule name and by SMILES
    by_name = list_records(search_query="aspirin", db_path=db_path)
    assert len(by_name) == 1 and by_name[0].record_id == rid1

    by_smiles = list_records(search_query="CN1C=NC2", db_path=db_path)
    assert len(by_smiles) == 1 and by_smiles[0].record_id == rid2

    # Retrieve complete 22-endpoint detail
    detail = get_record(rid1, db_path=db_path)
    assert detail.molecule_name == "Aspirin"
    assert len(detail.classical_predictions) == 22
    assert len(detail.hybrid_predictions) == 22
    assert len(detail.classification_results) == 13
    assert len(detail.regression_results) == 9

    # Generate PDF from saved record
    val = validate_smiles(detail.canonical_smiles, molecule_name=detail.molecule_name, generate_image=True)
    pdf_bytes = generate_single_molecule_pdf(
        validation=val,
        prediction=detail.to_prediction_bundle(),
        molecule_name=detail.molecule_name,
    )
    assert pdf_bytes.startswith(b"%PDF")
    reader = PdfReader(BytesIO(pdf_bytes))
    assert len(reader.pages) == 2

    # Delete record and verify clean error when retrieving deleted ID
    assert delete_record(rid1, db_path=db_path) is True
    assert delete_record(rid1, db_path=db_path) is False
    assert len(list_records(db_path=db_path)) == 1
    with pytest.raises(HistoryManagerError):
        get_record(rid1, db_path=db_path)


def test_failed_prediction_not_saved_and_corrupted_record_handled(tmp_path):
    db_path = tmp_path / "history.db"
    init_history_db(db_path)

    failed = ADMETPredictionBundle(success=False, error_message="Invalid SMILES")
    with pytest.raises(HistoryManagerError):
        save_prediction_record(failed, "C1CC", "Broken", db_path=db_path)
    assert list_records(db_path=db_path) == []

    # Simulate a corrupted row in SQLite and verify graceful handling
    with sqlite3.connect(str(db_path)) as conn:
        conn.execute(
            """
            INSERT INTO prediction_history VALUES (
                'QDG-CORRUPT-1', 'BadRow', 'CCO', 'CCO', '2026-12-02 11:00:00',
                'not-json', '[]', '[]', '[]', '[]'
            )
            """
        )
        conn.commit()

    summaries = list_records(db_path=db_path)
    assert len(summaries) == 1
    assert summaries[0].is_corrupted is True
    with pytest.raises(HistoryManagerError):
        get_record("QDG-CORRUPT-1", db_path=db_path)


def test_streamlit_auto_save_no_rerun_duplicates_and_history_ui(tmp_path):
    from streamlit.testing.v1 import AppTest

    db_path = tmp_path / "ui_history.db"
    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(app_path)
    at.session_state["_history_db_path"] = db_path
    at.run(timeout=20)
    assert not at.exception

    # Navigate to ADMET Prediction
    at.sidebar.radio[0].set_value("ADMET Prediction").run(timeout=20)
    assert not at.exception

    # 1. Invalid SMILES must NOT create any history record
    at.text_input[0].set_value("BrokenMol")
    at.text_input[1].set_value("C1CC")
    at.button[0].click().run(timeout=20)
    assert len(at.error) == 1
    assert list_records(db_path=db_path) == []

    # 2. Valid SMILES prediction creates exactly 1 record
    at.text_input[0].set_value("Aspirin")
    at.text_input[1].set_value(ASPIRIN_SMILES)
    at.button[0].click().run(timeout=30)
    assert not at.exception
    assert len(list_records(db_path=db_path)) == 1

    # 3. Trigger additional Streamlit reruns -> must NOT create duplicates
    at.run(timeout=20)
    at.run(timeout=20)
    assert len(list_records(db_path=db_path)) == 1

    # 4. Navigate to Prediction History and verify table, search, inspect, and delete
    at.sidebar.radio[0].set_value("Prediction History").run(timeout=20)
    assert not at.exception
    assert any("Saved Prediction Records (1)" in sub.value for sub in at.subheader)

    # Trigger Delete -> Confirm Delete
    at.button[0].click().run(timeout=20)
    assert len(at.warning) >= 1
    # Confirm Delete button is now rendered
    confirm_btns = [b for b in at.button if b.label == "Confirm Delete"]
    assert len(confirm_btns) == 1
    confirm_btns[0].click().run(timeout=20)
    assert not at.exception
    assert list_records(db_path=db_path) == []
