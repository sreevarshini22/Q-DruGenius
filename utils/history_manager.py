"""Local SQLite prediction history manager for Q-DruGenius (Phase 5).

Stores successful single-molecule ADMET prediction records locally on disk
so records persist across Streamlit restarts. Does not perform cloud sync
or store personal user data.
"""

from dataclasses import dataclass, field
from datetime import datetime
import json
from pathlib import Path
import sqlite3
import tempfile
from typing import Dict, List, Optional
import uuid

from config.settings import BASE_DIR
from utils.prediction import ADMETPredictionBundle

DEFAULT_HISTORY_DB_PATH = BASE_DIR / "data" / "qdrugenius_history.db"


class HistoryManagerError(Exception):
    """User-safe error raised for SQLite or record serialization issues."""


@dataclass
class HistoryRecordSummary:
    """Lightweight summary row for displaying history tables."""

    record_id: str
    molecule_name: str
    smiles: str
    date_str: str
    time_str: str
    created_at: str
    is_corrupted: bool = False


@dataclass
class HistoryRecordDetail:
    """Complete saved prediction record reconstructed from SQLite."""

    record_id: str
    molecule_name: str
    input_smiles: str
    canonical_smiles: str
    created_at: str
    descriptor_dict: Dict[str, float] = field(default_factory=dict)
    classical_predictions: List[float] = field(default_factory=list)
    hybrid_predictions: List[float] = field(default_factory=list)
    classification_results: List[Dict[str, object]] = field(default_factory=list)
    regression_results: List[Dict[str, object]] = field(default_factory=list)

    def to_prediction_bundle(self) -> ADMETPredictionBundle:
        """Reconstruct an ADMETPredictionBundle compatible with PDF reporting and UI tables."""
        import numpy as np

        return ADMETPredictionBundle(
            success=True,
            canonical_smiles=self.canonical_smiles,
            descriptor_dict=self.descriptor_dict,
            classical_raw_outputs=np.asarray(self.classical_predictions, dtype=np.float32),
            hybrid_raw_outputs=np.asarray(self.hybrid_predictions, dtype=np.float32),
            classification_results=self.classification_results,
            regression_results=self.regression_results,
            all_results=self.classification_results + self.regression_results,
        )


def _open_and_init(target: Path) -> sqlite3.Connection:
    target.parent.mkdir(parents=True, exist_ok=True)
    conn = sqlite3.connect(str(target), timeout=10.0)
    conn.row_factory = sqlite3.Row
    conn.execute(
        """
        CREATE TABLE IF NOT EXISTS prediction_history (
            record_id TEXT PRIMARY KEY,
            molecule_name TEXT NOT NULL,
            input_smiles TEXT NOT NULL,
            canonical_smiles TEXT NOT NULL,
            created_at TEXT NOT NULL,
            descriptor_json TEXT NOT NULL,
            classical_predictions_json TEXT NOT NULL,
            hybrid_predictions_json TEXT NOT NULL,
            classification_results_json TEXT NOT NULL,
            regression_results_json TEXT NOT NULL
        )
        """
    )
    conn.commit()
    return conn


def _get_connection(db_path: Optional[Path] = None) -> sqlite3.Connection:
    """Open a SQLite connection and ensure the history table exists."""
    target = Path(db_path or DEFAULT_HISTORY_DB_PATH)
    try:
        return _open_and_init(target)
    except (OSError, sqlite3.Error) as primary_exc:
        if db_path is None:
            fallback = Path(tempfile.gettempdir()) / "qdrugenius_history.db"
            try:
                return _open_and_init(fallback)
            except (OSError, sqlite3.Error):
                pass
        raise HistoryManagerError(
            "Unable to access local prediction history storage."
        ) from primary_exc


def init_history_db(db_path: Optional[Path] = None) -> Path:
    """Initialize the local SQLite database and return its path."""
    target = Path(db_path or DEFAULT_HISTORY_DB_PATH)
    with _get_connection(target) as conn:
        conn.commit()
    return target


def save_prediction_record(
    prediction: ADMETPredictionBundle,
    input_smiles: str,
    molecule_name: str = "",
    db_path: Optional[Path] = None,
    created_at: Optional[datetime] = None,
) -> str:
    """Persist a successful single-molecule prediction record to local SQLite.

    Failed or incomplete predictions are rejected and never stored.
    """
    if prediction is None or not prediction.success:
        raise HistoryManagerError("Cannot save failed or incomplete prediction results.")
    if (
        prediction.classical_raw_outputs is None
        or prediction.hybrid_raw_outputs is None
        or len(prediction.classification_results) != 13
        or len(prediction.regression_results) != 9
    ):
        raise HistoryManagerError("Prediction record is missing required 22-endpoint outputs.")

    clean_input = (input_smiles or "").strip()
    canon = (prediction.canonical_smiles or clean_input).strip()
    if not canon:
        raise HistoryManagerError("Cannot save a prediction record without a valid SMILES string.")

    ts_dt = created_at or datetime.now()
    ts_str = ts_dt.strftime("%Y-%m-%d %H:%M:%S")
    record_id = f"QDG-{ts_dt.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
    clean_name = (molecule_name or "").strip()

    classical_list = [float(x) for x in prediction.classical_raw_outputs.tolist()]
    hybrid_list = [float(x) for x in prediction.hybrid_raw_outputs.tolist()]
    if len(classical_list) != 22 or len(hybrid_list) != 22:
        raise HistoryManagerError("Expected 22 model outputs for both Classical and Hybrid models.")

    try:
        with _get_connection(db_path) as conn:
            conn.execute(
                """
                INSERT INTO prediction_history (
                    record_id,
                    molecule_name,
                    input_smiles,
                    canonical_smiles,
                    created_at,
                    descriptor_json,
                    classical_predictions_json,
                    hybrid_predictions_json,
                    classification_results_json,
                    regression_results_json
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    record_id,
                    clean_name,
                    clean_input or canon,
                    canon,
                    ts_str,
                    json.dumps(prediction.descriptor_dict),
                    json.dumps(classical_list),
                    json.dumps(hybrid_list),
                    json.dumps(prediction.classification_results),
                    json.dumps(prediction.regression_results),
                ),
            )
            conn.commit()
        return record_id
    except sqlite3.Error as exc:
        raise HistoryManagerError("Failed to save prediction record to local SQLite storage.") from exc


def list_records(
    search_query: str = "",
    db_path: Optional[Path] = None,
) -> List[HistoryRecordSummary]:
    """List saved prediction records ordered newest-first, filtered by name or SMILES."""
    query = (search_query or "").strip().lower()
    try:
        with _get_connection(db_path) as conn:
            if query:
                like_pattern = f"%{query}%"
                rows = conn.execute(
                    """
                    SELECT record_id, molecule_name, input_smiles, canonical_smiles, created_at,
                           descriptor_json, classical_predictions_json, hybrid_predictions_json,
                           classification_results_json, regression_results_json
                    FROM prediction_history
                    WHERE LOWER(molecule_name) LIKE ?
                       OR LOWER(input_smiles) LIKE ?
                       OR LOWER(canonical_smiles) LIKE ?
                    ORDER BY created_at DESC, rowid DESC
                    """,
                    (like_pattern, like_pattern, like_pattern),
                ).fetchall()
            else:
                rows = conn.execute(
                    """
                    SELECT record_id, molecule_name, input_smiles, canonical_smiles, created_at,
                           descriptor_json, classical_predictions_json, hybrid_predictions_json,
                           classification_results_json, regression_results_json
                    FROM prediction_history
                    ORDER BY created_at DESC, rowid DESC
                    """
                ).fetchall()
    except sqlite3.Error as exc:
        raise HistoryManagerError("Unable to read saved prediction history.") from exc

    summaries: List[HistoryRecordSummary] = []
    for r in rows:
        created = str(r["created_at"] or "")
        parts = created.split(" ", 1)
        date_str = parts[0] if parts else created
        time_str = parts[1] if len(parts) > 1 else ""

        corrupted = False
        try:
            desc_obj = json.loads(r["descriptor_json"])
            c_list = json.loads(r["classical_predictions_json"])
            h_list = json.loads(r["hybrid_predictions_json"])
            cls_list = json.loads(r["classification_results_json"])
            reg_list = json.loads(r["regression_results_json"])
            if (
                not isinstance(desc_obj, dict)
                or not isinstance(c_list, list)
                or not isinstance(h_list, list)
                or not isinstance(cls_list, list)
                or not isinstance(reg_list, list)
                or len(c_list) != 22
                or len(h_list) != 22
                or len(cls_list) != 13
                or len(reg_list) != 9
            ):
                corrupted = True
        except Exception:
            corrupted = True

        summaries.append(
            HistoryRecordSummary(
                record_id=str(r["record_id"]),
                molecule_name=str(r["molecule_name"] or ""),
                smiles=str(r["canonical_smiles"] or r["input_smiles"] or ""),
                date_str=date_str,
                time_str=time_str,
                created_at=created,
                is_corrupted=corrupted,
            )
        )
    return summaries


def get_record(record_id: str, db_path: Optional[Path] = None) -> HistoryRecordDetail:
    """Retrieve and validate one complete prediction record by ID."""
    clean_id = (record_id or "").strip()
    if not clean_id:
        raise HistoryManagerError("No record ID was provided.")

    try:
        with _get_connection(db_path) as conn:
            row = conn.execute(
                """
                SELECT *
                FROM prediction_history
                WHERE record_id = ?
                """,
                (clean_id,),
            ).fetchone()
    except sqlite3.Error as exc:
        raise HistoryManagerError("Unable to query the local prediction history database.") from exc

    if row is None:
        raise HistoryManagerError(f"Saved prediction record '{clean_id}' was not found.")

    try:
        descriptors = json.loads(row["descriptor_json"])
        classical_preds = json.loads(row["classical_predictions_json"])
        hybrid_preds = json.loads(row["hybrid_predictions_json"])
        cls_res = json.loads(row["classification_results_json"])
        reg_res = json.loads(row["regression_results_json"])

        if (
            not isinstance(descriptors, dict)
            or not isinstance(classical_preds, list)
            or not isinstance(hybrid_preds, list)
            or len(classical_preds) != 22
            or len(hybrid_preds) != 22
            or len(cls_res) != 13
            or len(reg_res) != 9
        ):
            raise ValueError("Invalid record payload structure")
    except Exception as exc:
        raise HistoryManagerError(
            f"Saved record '{clean_id}' is corrupted or incomplete and cannot be opened."
        ) from exc

    return HistoryRecordDetail(
        record_id=str(row["record_id"]),
        molecule_name=str(row["molecule_name"] or ""),
        input_smiles=str(row["input_smiles"] or ""),
        canonical_smiles=str(row["canonical_smiles"] or ""),
        created_at=str(row["created_at"] or ""),
        descriptor_dict={str(k): float(v) for k, v in descriptors.items()},
        classical_predictions=[float(x) for x in classical_preds],
        hybrid_predictions=[float(x) for x in hybrid_preds],
        classification_results=cls_res,
        regression_results=reg_res,
    )


def delete_record(record_id: str, db_path: Optional[Path] = None) -> bool:
    """Delete a saved prediction record by ID. Returns True if a row was deleted."""
    clean_id = (record_id or "").strip()
    if not clean_id:
        return False
    try:
        with _get_connection(db_path) as conn:
            cur = conn.execute(
                "DELETE FROM prediction_history WHERE record_id = ?",
                (clean_id,),
            )
            conn.commit()
            return cur.rowcount > 0
    except sqlite3.Error as exc:
        raise HistoryManagerError("Unable to delete the selected prediction record.") from exc
