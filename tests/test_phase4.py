"""Tests for Phase 4: Professional PDF Report Generation."""

from io import BytesIO
from pathlib import Path

import pytest
from pypdf import PdfReader

from config.settings import ADMET_ENDPOINTS
from utils.batch_prediction import (
    BatchPredictionResult,
    parse_and_validate_batch_csv,
    run_batch_admet_prediction,
)
from utils.chemistry import MoleculeValidationResult, validate_smiles
from utils.prediction import ADMETPredictionBundle, predict_admet
from utils.report_generator import (
    SCIENTIFIC_DISCLAIMER,
    ReportGenerationError,
    generate_batch_summary_pdf,
    generate_single_molecule_pdf,
)


ASPIRIN_SMILES = "CC(=O)OC1=CC=CC=C1C(=O)O"


def test_single_molecule_pdf_validity_structure_and_22_endpoints():
    validation = validate_smiles(ASPIRIN_SMILES, molecule_name="Aspirin", generate_image=True)
    assert validation.is_valid
    assert validation.image is not None

    prediction = predict_admet(ASPIRIN_SMILES)
    assert prediction.success

    pdf_bytes = generate_single_molecule_pdf(
        validation=validation,
        prediction=prediction,
        molecule_name="Aspirin",
    )
    assert pdf_bytes.startswith(b"%PDF")

    reader = PdfReader(BytesIO(pdf_bytes))
    assert len(reader.pages) == 2

    # Page 1 must embed the RDKit 2D molecular structure image
    assert len(reader.pages[0].images) >= 1

    full_text = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "Q-DruGenius" in full_text
    assert "Aspirin" in full_text
    assert ASPIRIN_SMILES in full_text
    assert "MolWt" in full_text
    assert "FractionCSP3" in full_text
    assert SCIENTIFIC_DISCLAIMER in " ".join(full_text.split())

    # Verify all 22 endpoint names are present in the PDF text (ignoring PDF kerning spaces)
    compact_text = "".join(full_text.split())
    for endpoint in ADMET_ENDPOINTS:
        assert "".join(str(endpoint["name"]).split()) in compact_text


def test_batch_pdf_generation_and_pagination():
    csv_bytes = (
        b"Name,SMILES\n"
        b"Aspirin,CC(=O)OC1=CC=CC=C1C(=O)O\n"
        b"BadMol,C1CC\n"
        b"Caffeine,CN1C=NC2=C1C(=O)N(C(=O)N2C)C\n"
    )
    df, err = parse_and_validate_batch_csv(BytesIO(csv_bytes))
    assert err is None and df is not None

    batch_res = run_batch_admet_prediction(df)
    assert batch_res.success

    pdf_bytes = generate_batch_summary_pdf(batch_res, source_filename="sample_test.csv")
    assert pdf_bytes.startswith(b"%PDF")

    reader = PdfReader(BytesIO(pdf_bytes))
    assert len(reader.pages) >= 1

    text = "\n".join(page.extract_text() or "" for page in reader.pages)
    assert "Batch ADMET Summary Report" in text
    assert "sample_test.csv" in text
    assert "Invalid Molecules Summary" in text
    assert SCIENTIFIC_DISCLAIMER in " ".join(text.split())


def test_invalid_or_missing_report_data_handling():
    invalid_val = MoleculeValidationResult(is_valid=False, error_message="Bad SMILES")
    failed_pred = ADMETPredictionBundle(success=False, error_message="No prediction")

    with pytest.raises(ReportGenerationError):
        generate_single_molecule_pdf(invalid_val, failed_pred)

    valid_val = validate_smiles(ASPIRIN_SMILES, generate_image=True)
    with pytest.raises(ReportGenerationError):
        generate_single_molecule_pdf(valid_val, failed_pred)

    with pytest.raises(ReportGenerationError):
        generate_batch_summary_pdf(BatchPredictionResult(success=False))


def test_streamlit_single_molecule_pdf_download_button():
    from streamlit.testing.v1 import AppTest

    app_path = Path(__file__).resolve().parent.parent / "app.py"
    at = AppTest.from_file(app_path)
    at.run(timeout=20)
    assert not at.exception

    at.sidebar.radio[0].set_value("ADMET Prediction").run(timeout=20)
    assert not at.exception

    at.text_input[0].set_value("Aspirin")
    at.text_input[1].set_value(ASPIRIN_SMILES)
    at.button[0].click().run(timeout=30)
    assert not at.exception
    assert len(at.error) == 0
    # Verify Download PDF Report section rendered cleanly
    assert any("Export Scientific PDF Report" in sub.value for sub in at.subheader)
