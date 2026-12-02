"""Batch ADMET prediction pipeline reusing the Phase 2 prediction engine.

Processes CSV uploads containing a `SMILES` column, loads trained checkpoints
and scalers once per batch, evaluates each molecule individually so invalid
SMILES never halt the batch, and builds Classical, Hybrid, and Combined result
DataFrames across all 22 ADMET endpoints in exact verified ordering.
"""

from dataclasses import dataclass, field
from io import BytesIO
from typing import Callable, Dict, List, Optional, Tuple

import pandas as pd

from config.settings import ADMET_ENDPOINTS, EXAMPLE_SMILES
from utils.prediction import (
    PredictionEngineError,
    load_models_and_scalers,
    predict_admet,
)

OPTIONAL_ID_COLUMNS = (
    "Name",
    "Molecule_Name",
    "Compound_Name",
    "Molecule_ID",
    "Drug_ID",
    "ID",
)


@dataclass
class BatchPredictionResult:
    """Structured output returned after processing a batch CSV."""

    success: bool
    total_molecules: int = 0
    valid_molecules: int = 0
    invalid_molecules: int = 0
    processing_status: str = "Not Started"
    classical_df: pd.DataFrame = field(default_factory=pd.DataFrame)
    hybrid_df: pd.DataFrame = field(default_factory=pd.DataFrame)
    combined_df: pd.DataFrame = field(default_factory=pd.DataFrame)
    invalid_df: pd.DataFrame = field(default_factory=pd.DataFrame)
    warnings: List[str] = field(default_factory=list)
    error_message: Optional[str] = None


def parse_and_validate_batch_csv(
    file_obj,
) -> Tuple[Optional[pd.DataFrame], Optional[str]]:
    """Read and validate an uploaded CSV file for the required `SMILES` column."""
    if file_obj is None:
        return None, "Please upload a CSV file before running batch prediction."

    try:
        if hasattr(file_obj, "seek"):
            file_obj.seek(0)
        raw_bytes = file_obj.read() if hasattr(file_obj, "read") else None
        if raw_bytes is not None:
            if isinstance(raw_bytes, str):
                raw_bytes = raw_bytes.encode("utf-8")
            if len(raw_bytes.strip()) == 0:
                return None, "The uploaded CSV file is empty."
            df = pd.read_csv(BytesIO(raw_bytes))
        else:
            df = pd.read_csv(file_obj)
    except pd.errors.EmptyDataError:
        return None, "The uploaded CSV file is empty or has no header row."
    except pd.errors.ParserError:
        return None, "Unable to parse the CSV file. Please check delimiter and quote formatting."
    except UnicodeDecodeError:
        return None, "Unable to decode the CSV file. Please save it using UTF-8 encoding."
    except Exception:
        return None, "Unable to read the uploaded CSV file."

    if df.empty:
        return None, "The uploaded CSV contains zero molecule rows."

    if "SMILES" not in df.columns:
        case_matches = [col for col in df.columns if str(col).strip().lower() == "smiles"]
        if case_matches:
            return (
                None,
                f"Missing required 'SMILES' column (found '{case_matches[0]}'). "
                "Please rename the column header to exact 'SMILES'.",
            )
        return (
            None,
            "Missing required 'SMILES' column. The CSV must include a column named 'SMILES'.",
        )

    return df, None


def _detect_identifier_column(df: pd.DataFrame) -> Optional[str]:
    """Return the first recognized optional molecule identifier column, if present."""
    col_map = {str(c).strip().lower(): c for c in df.columns}
    for candidate in OPTIONAL_ID_COLUMNS:
        match = col_map.get(candidate.lower())
        if match is not None and match != "SMILES":
            return match
    return None


def _empty_endpoint_row(base_meta: Dict[str, object], mode: str) -> Dict[str, object]:
    """Build a row with empty (None) endpoint values for invalid molecules."""
    row = dict(base_meta)
    for endpoint in ADMET_ENDPOINTS:
        task_id = str(endpoint["task_id"])
        is_cls = endpoint["task_type"] == "classification"
        if mode in ("classical", "combined"):
            if is_cls:
                row[f"{task_id}__Classical_Prob"] = None
                row[f"{task_id}__Classical_Class"] = None
            else:
                row[f"{task_id}__Classical_Pred"] = None
        if mode in ("hybrid", "combined"):
            if is_cls:
                row[f"{task_id}__Hybrid_Prob"] = None
                row[f"{task_id}__Hybrid_Class"] = None
            else:
                row[f"{task_id}__Hybrid_Pred"] = None
    return row


def run_batch_admet_prediction(
    df: pd.DataFrame,
    progress_callback: Optional[Callable[[int, int, str], None]] = None,
) -> BatchPredictionResult:
    """Run Phase 2 ADMET prediction across all rows of a validated CSV DataFrame."""
    if df is None or df.empty:
        return BatchPredictionResult(
            success=False,
            processing_status="Validation Failed",
            error_message="The uploaded CSV contains zero rows.",
        )

    if "SMILES" not in df.columns:
        return BatchPredictionResult(
            success=False,
            processing_status="Validation Failed",
            error_message="Missing required 'SMILES' column.",
        )

    # Load models and scalers ONCE before iterating over molecules
    try:
        artifacts = load_models_and_scalers()
    except PredictionEngineError as exc:
        return BatchPredictionResult(
            success=False,
            processing_status="Model Loading Failed",
            error_message=str(exc),
        )
    except Exception:
        return BatchPredictionResult(
            success=False,
            processing_status="Model Loading Failed",
            error_message="Unable to load trained ADMET models for batch processing.",
        )

    id_col = _detect_identifier_column(df)
    total = len(df)
    valid_count = 0
    invalid_count = 0

    classical_rows: List[Dict[str, object]] = []
    hybrid_rows: List[Dict[str, object]] = []
    combined_rows: List[Dict[str, object]] = []
    invalid_rows: List[Dict[str, object]] = []

    for pos, (_, series) in enumerate(df.iterrows(), start=1):
        raw_val = series["SMILES"]
        raw_smiles = "" if pd.isna(raw_val) else str(raw_val).strip()

        base_meta: Dict[str, object] = {"Row": pos}
        if id_col is not None:
            id_val = series[id_col]
            base_meta["Identifier"] = "" if pd.isna(id_val) else str(id_val).strip()
        base_meta["Input_SMILES"] = raw_smiles

        if not raw_smiles:
            invalid_count += 1
            reason = "Empty or missing SMILES value."
            meta_err = {
                **base_meta,
                "Canonical_SMILES": "",
                "Status": "Invalid",
                "Error": reason,
            }
            classical_rows.append(_empty_endpoint_row(meta_err, "classical"))
            hybrid_rows.append(_empty_endpoint_row(meta_err, "hybrid"))
            combined_rows.append(_empty_endpoint_row(meta_err, "combined"))
            invalid_rows.append(
                {"Row": pos, "Input_SMILES": raw_smiles, "Error_Reason": reason}
            )
        else:
            bundle = predict_admet(raw_smiles)
            if not bundle.success:
                invalid_count += 1
                reason = bundle.error_message or "Invalid SMILES string."
                meta_err = {
                    **base_meta,
                    "Canonical_SMILES": "",
                    "Status": "Invalid",
                    "Error": reason,
                }
                classical_rows.append(_empty_endpoint_row(meta_err, "classical"))
                hybrid_rows.append(_empty_endpoint_row(meta_err, "hybrid"))
                combined_rows.append(_empty_endpoint_row(meta_err, "combined"))
                invalid_rows.append(
                    {"Row": pos, "Input_SMILES": raw_smiles, "Error_Reason": reason}
                )
            else:
                valid_count += 1
                meta_ok = {
                    **base_meta,
                    "Canonical_SMILES": bundle.canonical_smiles or "",
                    "Status": "Valid",
                    "Error": "",
                }
                c_row = dict(meta_ok)
                h_row = dict(meta_ok)
                comb_row = dict(meta_ok)

                cls_by_idx = {int(r["Index"]): r for r in bundle.classification_results}
                reg_by_idx = {int(r["Index"]): r for r in bundle.regression_results}

                for endpoint in ADMET_ENDPOINTS:
                    idx = int(endpoint["index"])
                    task_id = str(endpoint["task_id"])
                    if endpoint["task_type"] == "classification":
                        r = cls_by_idx[idx]
                        c_row[f"{task_id}__Classical_Prob"] = r["Classical Probability"]
                        c_row[f"{task_id}__Classical_Class"] = r["Classical Prediction"]
                        h_row[f"{task_id}__Hybrid_Prob"] = r["Hybrid Probability"]
                        h_row[f"{task_id}__Hybrid_Class"] = r["Hybrid Prediction"]

                        comb_row[f"{task_id}__Classical_Prob"] = r["Classical Probability"]
                        comb_row[f"{task_id}__Classical_Class"] = r["Classical Prediction"]
                        comb_row[f"{task_id}__Hybrid_Prob"] = r["Hybrid Probability"]
                        comb_row[f"{task_id}__Hybrid_Class"] = r["Hybrid Prediction"]
                    else:
                        r = reg_by_idx[idx]
                        c_row[f"{task_id}__Classical_Pred"] = r["Classical Prediction"]
                        h_row[f"{task_id}__Hybrid_Pred"] = r["Hybrid Prediction"]

                        comb_row[f"{task_id}__Classical_Pred"] = r["Classical Prediction"]
                        comb_row[f"{task_id}__Hybrid_Pred"] = r["Hybrid Prediction"]

                classical_rows.append(c_row)
                hybrid_rows.append(h_row)
                combined_rows.append(comb_row)

        if progress_callback is not None:
            progress_callback(pos, total, raw_smiles)

    if valid_count == 0:
        status = "Completed (No Valid Molecules)"
    elif invalid_count > 0:
        status = "Completed with Invalid Rows"
    else:
        status = "Completed"

    return BatchPredictionResult(
        success=True,
        total_molecules=total,
        valid_molecules=valid_count,
        invalid_molecules=invalid_count,
        processing_status=status,
        classical_df=pd.DataFrame(classical_rows),
        hybrid_df=pd.DataFrame(hybrid_rows),
        combined_df=pd.DataFrame(combined_rows),
        invalid_df=pd.DataFrame(invalid_rows),
        warnings=list(artifacts.warnings),
    )


def build_sample_batch_csv_bytes() -> bytes:
    """Return a clean sample CSV containing example molecules for quick testing."""
    sample_df = pd.DataFrame(
        [
            {"Name": name, "SMILES": smiles}
            for name, smiles in EXAMPLE_SMILES.items()
        ]
    )
    return sample_df.to_csv(index=False).encode("utf-8")
