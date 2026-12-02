"""Analytics and verified validation metrics helpers for Q-DruGenius (Phase 6).

Provides:
1. Verified validation metrics extracted directly from Q-DruGenius_Development.ipynb
   (Cells 220, 222, 223, 229). Never fabricated or computed from single predictions.
2. Aggregation, filtering, and tidy dataframe builders over local SQLite prediction
   history records.
"""

from datetime import date
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import pandas as pd

from config.settings import PROJECT_STATS
from utils.history_manager import (
    HistoryManagerError,
    HistoryRecordDetail,
    get_record,
    list_records,
)

# Verified macro-averaged validation metrics from Q-DruGenius_Development.ipynb
# (Cell 220 STEP 19H & Cell 229 STEP 20A, evaluated on 8,046 validation molecules).
VERIFIED_CLASSIFICATION_MACRO = [
    {
        "Model": "Classical",
        "Validation_Avg_Samples": 631.8462,
        "Accuracy": 0.7334,
        "Precision": 0.5861,
        "Recall": 0.5479,
        "F1": 0.5218,
        "ROC_AUC": 0.7145,
    },
    {
        "Model": "Hybrid",
        "Validation_Avg_Samples": 631.8462,
        "Accuracy": 0.7310,
        "Precision": 0.6244,
        "Recall": 0.5583,
        "F1": 0.5314,
        "ROC_AUC": 0.7248,
    },
]

VERIFIED_REGRESSION_MACRO = [
    {
        "Model": "Classical",
        "Validation_Avg_Samples": 503.7778,
        "MAE": 10.9312,
        "RMSE": 18.0298,
        "R2": 0.0847,
    },
    {
        "Model": "Hybrid",
        "Validation_Avg_Samples": 503.7778,
        "MAE": 11.1216,
        "RMSE": 21.7737,
        "R2": 0.1808,
    },
]

# Verified task-wise regression validation metrics from Cell 222 (STEP 19J outputs)
VERIFIED_REGRESSION_TASKWISE = [
    {"Task": "caco2_wang", "Samples": 155, "MAE_Classical": 0.8075, "MAE_Hybrid": 0.6400, "RMSE_Classical": 1.0185, "RMSE_Hybrid": 0.7941, "R2_Classical": -0.4861, "R2_Hybrid": 0.0968},
    {"Task": "clearance_hepatocyte_az", "Samples": 167, "MAE_Classical": 34.4689, "MAE_Hybrid": 39.1502, "RMSE_Classical": 47.3612, "RMSE_Hybrid": 52.7387, "R2_Classical": 0.2299, "R2_Hybrid": 0.0451},
    {"Task": "clearance_microsome_az", "Samples": 199, "MAE_Classical": 27.7290, "MAE_Hybrid": 25.6535, "RMSE_Classical": 41.0859, "RMSE_Hybrid": 38.7459, "R2_Classical": 0.0447, "R2_Hybrid": 0.1504},
    {"Task": "half_life_obach", "Samples": 97, "MAE_Classical": 14.8604, "MAE_Hybrid": 17.1105, "RMSE_Classical": 42.2745, "RMSE_Hybrid": 76.3370, "R2_Classical": 0.6883, "R2_Hybrid": -0.0165},
    {"Task": "ld50_zhu", "Samples": 1178, "MAE_Classical": 0.6982, "MAE_Hybrid": 0.5428, "RMSE_Classical": 0.8858, "RMSE_Hybrid": 0.7042, "R2_Classical": 0.0540, "R2_Hybrid": 0.4021},
    {"Task": "lipophilicity_astrazeneca", "Samples": 702, "MAE_Classical": 0.8757, "MAE_Hybrid": 0.7829, "RMSE_Classical": 1.0885, "RMSE_Hybrid": 1.0107, "R2_Classical": 0.1599, "R2_Hybrid": 0.2757},
    {"Task": "ppbr_az", "Samples": 295, "MAE_Classical": 12.6546, "MAE_Hybrid": 11.1453, "RMSE_Classical": 15.9085, "RMSE_Hybrid": 15.3653, "R2_Classical": 0.1098, "R2_Hybrid": 0.1696},
    {"Task": "solubility_aqsoldb", "Samples": 1567, "MAE_Classical": 1.3433, "MAE_Hybrid": 1.1286, "RMSE_Classical": 1.7417, "RMSE_Hybrid": 1.8613, "R2_Classical": 0.4802, "R2_Hybrid": 0.4063},
    {"Task": "vdss_lombardo", "Samples": 174, "MAE_Classical": 4.9432, "MAE_Hybrid": 3.9406, "RMSE_Classical": 10.9030, "RMSE_Hybrid": 8.4056, "R2_Classical": -0.5183, "R2_Hybrid": 0.0976},
]

# Verified task win/loss counts from Cell 223 & Cell 229
VERIFIED_TASK_WIN_COUNTS = [
    {"Task Group": "Classification (13 tasks)", "Metric": "ROC-AUC", "Hybrid Better": 8, "Classical Better": 5, "Tied": 0},
    {"Task Group": "Classification (13 tasks)", "Metric": "F1-Score (threshold 0.50)", "Hybrid Better": 6, "Classical Better": 5, "Tied": 2},
    {"Task Group": "Classification (13 tasks)", "Metric": "Recall", "Hybrid Better": 5, "Classical Better": 5, "Tied": 3},
    {"Task Group": "Regression (9 tasks)", "Metric": "MAE (lower is better)", "Hybrid Better": 7, "Classical Better": 2, "Tied": 0},
    {"Task Group": "Regression (9 tasks)", "Metric": "RMSE (lower is better)", "Hybrid Better": 6, "Classical Better": 3, "Tied": 0},
    {"Task Group": "Regression (9 tasks)", "Metric": "R2 (higher is better)", "Hybrid Better": 6, "Classical Better": 3, "Tied": 0},
]


def get_verified_validation_metrics() -> Dict[str, pd.DataFrame]:
    """Return verified notebook validation performance DataFrames (no fabricated scores)."""
    return {
        "classification_macro": pd.DataFrame(VERIFIED_CLASSIFICATION_MACRO),
        "regression_macro": pd.DataFrame(VERIFIED_REGRESSION_MACRO),
        "regression_taskwise": pd.DataFrame(VERIFIED_REGRESSION_TASKWISE),
        "win_counts": pd.DataFrame(VERIFIED_TASK_WIN_COUNTS),
    }


def load_all_valid_history_details(
    db_path: Optional[Path] = None,
) -> Tuple[List[HistoryRecordDetail], int]:
    """Load all non-corrupted saved records from SQLite plus corrupted count."""
    summaries = list_records(db_path=db_path)
    details: List[HistoryRecordDetail] = []
    corrupted_count = 0

    for item in summaries:
        if item.is_corrupted:
            corrupted_count += 1
            continue
        try:
            details.append(get_record(item.record_id, db_path=db_path))
        except HistoryManagerError:
            corrupted_count += 1
    return details, corrupted_count


def filter_history_records(
    records: List[HistoryRecordDetail],
    molecule_query: str = "",
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> List[HistoryRecordDetail]:
    """Filter saved prediction records by molecule name/SMILES and date bounds."""
    q = (molecule_query or "").strip().lower()
    filtered: List[HistoryRecordDetail] = []

    for rec in records:
        if q:
            haystack = " ".join(
                [rec.molecule_name or "", rec.input_smiles or "", rec.canonical_smiles or ""]
            ).lower()
            if q not in haystack:
                continue

        rec_date_str = (rec.created_at or "").split(" ", 1)[0]
        if rec_date_str and (start_date is not None or end_date is not None):
            try:
                rec_date = date.fromisoformat(rec_date_str)
            except ValueError:
                continue
            if start_date is not None and rec_date < start_date:
                continue
            if end_date is not None and rec_date > end_date:
                continue

        filtered.append(rec)

    return filtered


def build_dashboard_datasets(records: List[HistoryRecordDetail]) -> Dict[str, object]:
    """Build summary statistics, record overview, and tidy 22-endpoint DataFrames."""
    unique_smiles = {r.canonical_smiles or r.input_smiles for r in records if (r.canonical_smiles or r.input_smiles)}
    total_records = len(records)

    summary_stats = {
        "total_records": total_records,
        "unique_molecules": len(unique_smiles),
        "successful_predictions": total_records,
        "successful_endpoint_outputs": total_records * PROJECT_STATS["admet_tasks"],
        "classification_endpoints": PROJECT_STATS["classification_tasks"],
        "regression_endpoints": PROJECT_STATS["regression_tasks"],
    }

    overview_rows: List[Dict[str, object]] = []
    endpoint_rows: List[Dict[str, object]] = []

    for rec in records:
        date_part, time_part = (rec.created_at.split(" ", 1) + [""])[:2]
        label = rec.molecule_name.strip() if rec.molecule_name.strip() else rec.canonical_smiles
        c_pos = sum(1 for r in rec.classification_results if r.get("Classical Prediction") == "Positive (1)")
        h_pos = sum(1 for r in rec.classification_results if r.get("Hybrid Prediction") == "Positive (1)")

        overview_rows.append(
            {
                "Record_ID": rec.record_id,
                "Molecule_Name": rec.molecule_name or "Not provided",
                "Display_Label": label,
                "Canonical_SMILES": rec.canonical_smiles,
                "Date": date_part,
                "Time": time_part,
                "Timestamp": rec.created_at,
                "Classical_Positive_Endpoints": c_pos,
                "Hybrid_Positive_Endpoints": h_pos,
            }
        )

        for r in rec.classification_results:
            c_prob = float(r["Classical Probability"])
            h_prob = float(r["Hybrid Probability"])
            endpoint_rows.append(
                {
                    "Record_ID": rec.record_id,
                    "Molecule_Name": rec.molecule_name or "Not provided",
                    "Display_Label": label,
                    "Canonical_SMILES": rec.canonical_smiles,
                    "Date": date_part,
                    "Timestamp": rec.created_at,
                    "Index": int(r["Index"]),
                    "Task_ID": str(r["Task ID"]),
                    "Endpoint": str(r["Endpoint"]),
                    "ADMET_Pillar": str(r["ADMET Pillar"]),
                    "Task_Type": "Classification",
                    "Unit": "Binary (Sigmoid Prob.)",
                    "Classical_Value": c_prob,
                    "Hybrid_Value": h_prob,
                    "Difference_H_minus_C": round(h_prob - c_prob, 4),
                    "Classical_Label": str(r["Classical Prediction"]),
                    "Hybrid_Label": str(r["Hybrid Prediction"]),
                }
            )

        for r in rec.regression_results:
            c_val = float(r["Classical Prediction"])
            h_val = float(r["Hybrid Prediction"])
            endpoint_rows.append(
                {
                    "Record_ID": rec.record_id,
                    "Molecule_Name": rec.molecule_name or "Not provided",
                    "Display_Label": label,
                    "Canonical_SMILES": rec.canonical_smiles,
                    "Date": date_part,
                    "Timestamp": rec.created_at,
                    "Index": int(r["Index"]),
                    "Task_ID": str(r["Task ID"]),
                    "Endpoint": str(r["Endpoint"]),
                    "ADMET_Pillar": str(r["ADMET Pillar"]),
                    "Task_Type": "Regression",
                    "Unit": str(r.get("Unit / Scale", "TDC Target Scale")),
                    "Classical_Value": c_val,
                    "Hybrid_Value": h_val,
                    "Difference_H_minus_C": round(h_val - c_val, 4),
                    "Classical_Label": "",
                    "Hybrid_Label": "",
                }
            )

    return {
        "summary": summary_stats,
        "overview_df": pd.DataFrame(overview_rows),
        "endpoints_df": pd.DataFrame(endpoint_rows),
    }
