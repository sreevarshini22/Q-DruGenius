"""Service functions delegating to verified Q-DruGenius ML, RDKit, SQLite, and PDF modules."""

import base64
from collections import OrderedDict
from datetime import date
from io import BytesIO
import math
from typing import Any, Dict, List, Optional

import numpy as np
import pandas as pd

from backend.core.settings import get_history_db_path
from backend.schemas.api_models import (
    BatchPdfReportRequest,
    BatchPredictResponse,
    ClassificationPredictionItem,
    DescriptorItem,
    EndpointMetadataItem,
    HistoryDetailResponse,
    HistoryListResponse,
    HistorySummaryItem,
    MoleculeDescriptorsResponse,
    MoleculeValidationResponse,
    RegressionPredictionItem,
    SinglePredictRequest,
    SinglePredictResponse,
)
from config.settings import (
    ADMET_ENDPOINTS,
    MORGAN_NBITS,
    MORGAN_RADIUS,
    PROJECT_STATS,
    TRAINING_DESCRIPTOR_NAMES,
)
from models.model_interface import get_model_architecture_summary
from utils.analytics import (
    build_dashboard_datasets,
    filter_history_records,
    get_verified_validation_metrics,
    load_all_valid_history_details,
)
from utils.batch_prediction import (
    BatchPredictionResult,
    parse_and_validate_batch_csv,
    run_batch_admet_prediction,
)
from utils.chemistry import MoleculeValidationResult, validate_smiles
from utils.health import get_system_health_status
from utils.history_manager import (
    HistoryManagerError,
    delete_record,
    get_record,
    list_records,
    save_prediction_record,
)
from utils.prediction import load_models_and_scalers, predict_admet
from utils.report_generator import (
    SCIENTIFIC_DISCLAIMER,
    generate_batch_summary_pdf,
    generate_single_molecule_pdf,
)

DESCRIPTOR_METADATA: Dict[str, Dict[str, str]] = {
    "MolWt": {"unit": "g/mol", "description": "Average molecular weight calculated from atomic masses."},
    "LogP": {"unit": "RDKit Crippen", "description": "Wildman-Crippen octanol-water partition coefficient estimate (lipophilicity)."},
    "TPSA": {"unit": "A^2", "description": "Topological polar surface area summed over polar atoms."},
    "HBD": {"unit": "Count", "description": "Number of hydrogen bond donor groups."},
    "HBA": {"unit": "Count", "description": "Number of hydrogen bond acceptor sites."},
    "RotatableBonds": {"unit": "Count", "description": "Number of rotatable single bonds affecting molecular flexibility."},
    "RingCount": {"unit": "Count", "description": "Total number of chemical rings in the structure."},
    "FractionCSP3": {"unit": "Ratio (0-1)", "description": "Fraction of sp3-hybridized carbons (molecular saturation)."},
}

# Bounded in-memory idempotency cache to prevent duplicate history inserts on network retries
_IDEMPOTENCY_CACHE: "OrderedDict[str, str]" = OrderedDict()
_MAX_IDEMPOTENCY_KEYS = 256


class ServiceValidationError(Exception):
    """Raised when user input (SMILES, CSV, query params) fails validation."""


class ServiceNotFoundError(Exception):
    """Raised when a requested record does not exist."""


def _pil_to_base64_data_url(image_obj: Any) -> Optional[str]:
    if image_obj is None:
        return None
    try:
        buf = BytesIO()
        image_obj.save(buf, format="PNG")
        encoded = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/png;base64,{encoded}"
    except Exception:
        return None


def _to_validation_response(res: MoleculeValidationResult) -> MoleculeValidationResponse:
    return MoleculeValidationResponse(
        is_valid=res.is_valid,
        molecule_name=res.molecule_name,
        raw_smiles=res.raw_smiles,
        canonical_smiles=res.canonical_smiles,
        isomeric_smiles=res.isomeric_smiles,
        inchi_key=res.inchi_key,
        formula=res.formula,
        molecular_weight=res.molecular_weight,
        exact_mass=res.exact_mass,
        heavy_atom_count=res.heavy_atom_count,
        total_atom_count=res.total_atom_count,
        bond_count=res.bond_count,
        ring_count=res.ring_count,
        aromatic_ring_count=res.aromatic_ring_count,
        formal_charge=res.formal_charge,
        logp=res.logp,
        tpsa=res.tpsa,
        hbd=res.hbd,
        hba=res.hba,
        rotatable_bonds=res.rotatable_bonds,
        qed=res.qed,
        fragment_count=res.fragment_count,
        warnings=list(res.warnings),
        svg=res.svg,
        image_base64=_pil_to_base64_data_url(res.image),
    )


def _compute_training_descriptors_and_fp(canonical_smiles: str) -> Dict[str, Any]:
    """Compute exact 8 training RDKit descriptors and Morgan FP summary via RDKit."""
    from rdkit import Chem, DataStructs
    from rdkit.Chem import AllChem, Descriptors, rdMolDescriptors

    mol = Chem.MolFromSmiles(canonical_smiles)
    if mol is None:
        raise ServiceValidationError("Could not parse canonical SMILES for descriptor calculation.")

    fp = AllChem.GetMorganFingerprintAsBitVect(mol, radius=MORGAN_RADIUS, nBits=MORGAN_NBITS)
    fp_arr = np.zeros((MORGAN_NBITS,), dtype=np.float32)
    DataStructs.ConvertToNumpyArray(fp, fp_arr)
    active_bits = int(fp_arr.sum())

    funcs = [
        Descriptors.MolWt,
        Descriptors.MolLogP,
        Descriptors.TPSA,
        Descriptors.NumHDonors,
        Descriptors.NumHAcceptors,
        Descriptors.NumRotatableBonds,
        rdMolDescriptors.CalcNumRings,
        rdMolDescriptors.CalcFractionCSP3,
    ]
    items: List[DescriptorItem] = []
    for name, fn in zip(TRAINING_DESCRIPTOR_NAMES, funcs):
        val = float(fn(mol))
        meta = DESCRIPTOR_METADATA[name]
        items.append(
            DescriptorItem(
                name=name,
                value=round(val, 4),
                unit=meta["unit"],
                description=meta["description"],
                is_training_feature=True,
            )
        )

    return {
        "training_descriptors": items,
        "morgan_fingerprint": {
            "radius": MORGAN_RADIUS,
            "n_bits": MORGAN_NBITS,
            "active_bits": active_bits,
            "density": round(active_bits / float(MORGAN_NBITS), 4),
        },
    }


def _sanitize_json_records(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """Convert DataFrame rows into JSON-safe dicts with NaN/inf replaced by None."""
    if df is None or df.empty:
        return []
    records = df.to_dict(orient="records")
    cleaned: List[Dict[str, Any]] = []
    for row in records:
        safe_row: Dict[str, Any] = {}
        for k, v in row.items():
            if v is None or (isinstance(v, float) and (math.isnan(v) or math.isinf(v))):
                safe_row[str(k)] = None
            elif pd.isna(v):
                safe_row[str(k)] = None
            elif isinstance(v, (np.floating, np.integer)):
                safe_row[str(k)] = v.item()
            else:
                safe_row[str(k)] = v
        cleaned.append(safe_row)
    return cleaned


def validate_molecule_service(smiles: str, molecule_name: str = "") -> MoleculeValidationResponse:
    res = validate_smiles(smiles, molecule_name=molecule_name, generate_image=True)
    if not res.is_valid:
        raise ServiceValidationError(res.error_message or "Invalid SMILES string.")
    return _to_validation_response(res)


def molecule_descriptors_service(smiles: str, molecule_name: str = "") -> MoleculeDescriptorsResponse:
    val_res = validate_smiles(smiles, molecule_name=molecule_name, generate_image=True)
    if not val_res.is_valid or not val_res.canonical_smiles:
        raise ServiceValidationError(val_res.error_message or "Invalid SMILES string.")
    extra = _compute_training_descriptors_and_fp(val_res.canonical_smiles)
    return MoleculeDescriptorsResponse(
        molecule=_to_validation_response(val_res),
        training_descriptors=extra["training_descriptors"],
        morgan_fingerprint=extra["morgan_fingerprint"],
    )


def _format_cls_items(rows: List[Dict[str, Any]]) -> List[ClassificationPredictionItem]:
    items: List[ClassificationPredictionItem] = []
    for r in rows:
        c_prob = float(r["Classical Probability"])
        h_prob = float(r["Hybrid Probability"])
        items.append(
            ClassificationPredictionItem(
                index=int(r["Index"]),
                task_id=str(r["Task ID"]),
                endpoint=str(r["Endpoint"]),
                pillar=str(r["ADMET Pillar"]),
                classical_probability=c_prob,
                classical_prediction=str(r["Classical Prediction"]),
                hybrid_probability=h_prob,
                hybrid_prediction=str(r["Hybrid Prediction"]),
                probability_difference=round(h_prob - c_prob, 4),
                threshold=float(r.get("Threshold", 0.5)),
            )
        )
    return items


def _format_reg_items(rows: List[Dict[str, Any]]) -> List[RegressionPredictionItem]:
    items: List[RegressionPredictionItem] = []
    for r in rows:
        c_val = float(r["Classical Prediction"])
        h_val = float(r["Hybrid Prediction"])
        items.append(
            RegressionPredictionItem(
                index=int(r["Index"]),
                task_id=str(r["Task ID"]),
                endpoint=str(r["Endpoint"]),
                pillar=str(r["ADMET Pillar"]),
                classical_prediction=c_val,
                hybrid_prediction=h_val,
                prediction_difference=round(h_val - c_val, 4),
                unit=str(r.get("Unit / Scale", "TDC Target Scale")),
            )
        )
    return items


def predict_single_service(req: SinglePredictRequest) -> SinglePredictResponse:
    val_res = validate_smiles(req.smiles, molecule_name=req.molecule_name, generate_image=True)
    if not val_res.is_valid or not val_res.canonical_smiles:
        raise ServiceValidationError(val_res.error_message or "Invalid SMILES string.")

    pred_bundle = predict_admet(val_res.canonical_smiles)
    if not pred_bundle.success:
        raise RuntimeError(pred_bundle.error_message or "Model inference failed.")

    extra = _compute_training_descriptors_and_fp(val_res.canonical_smiles)
    cls_items = _format_cls_items(pred_bundle.classification_results)
    reg_items = _format_reg_items(pred_bundle.regression_results)

    agree_count = sum(1 for c in cls_items if c.classical_prediction == c.hybrid_prediction)
    mean_abs_prob_diff = (
        round(float(np.mean([abs(c.probability_difference) for c in cls_items])), 4)
        if cls_items
        else 0.0
    )

    record_id: Optional[str] = None
    saved = False
    if req.save_to_history:
        db_path = get_history_db_path()
        idem_key = (req.idempotency_key or "").strip()
        if idem_key and idem_key in _IDEMPOTENCY_CACHE:
            record_id = _IDEMPOTENCY_CACHE[idem_key]
            saved = True
        else:
            record_id = save_prediction_record(
                prediction=pred_bundle,
                input_smiles=req.smiles,
                molecule_name=req.molecule_name,
                db_path=db_path,
            )
            saved = True
            if idem_key:
                _IDEMPOTENCY_CACHE[idem_key] = record_id
                if len(_IDEMPOTENCY_CACHE) > _MAX_IDEMPOTENCY_KEYS:
                    _IDEMPOTENCY_CACHE.popitem(last=False)

    return SinglePredictResponse(
        record_id=record_id,
        saved_to_history=saved,
        molecule=_to_validation_response(val_res),
        training_descriptors=extra["training_descriptors"],
        morgan_fingerprint=extra["morgan_fingerprint"],
        classification_results=cls_items,
        regression_results=reg_items,
        summary={
            "total_endpoints": PROJECT_STATS["admet_tasks"],
            "classification_count": len(cls_items),
            "regression_count": len(reg_items),
            "classical_positive_count": sum(1 for c in cls_items if c.classical_prediction == "Positive (1)"),
            "hybrid_positive_count": sum(1 for c in cls_items if c.hybrid_prediction == "Positive (1)"),
            "classification_agreement": agree_count,
            "mean_abs_prob_diff": mean_abs_prob_diff,
            "x_classical_shape": list(pred_bundle.x_classical_shape or (1, 2056)),
            "x_quantum_shape": list(pred_bundle.x_quantum_shape or (1, 8)),
        },
        warnings=list(pred_bundle.warnings),
        disclaimer=SCIENTIFIC_DISCLAIMER,
    )


def predict_batch_service(csv_bytes: bytes, filename: str) -> BatchPredictResponse:
    df, csv_err = parse_and_validate_batch_csv(BytesIO(csv_bytes))
    if csv_err is not None or df is None:
        raise ServiceValidationError(csv_err or "Invalid CSV file.")

    result = run_batch_admet_prediction(df)
    if not result.success:
        raise RuntimeError(result.error_message or "Batch ADMET prediction failed.")

    endpoints = [
        EndpointMetadataItem(
            index=int(e["index"]),
            task_id=str(e["task_id"]),
            name=str(e["name"]),
            category=str(e["category"]),
            task_type=str(e["task_type"]),
            unit=str(e["unit"]),
        )
        for e in ADMET_ENDPOINTS
    ]

    return BatchPredictResponse(
        total_molecules=result.total_molecules,
        valid_molecules=result.valid_molecules,
        invalid_molecules=result.invalid_molecules,
        processing_status=result.processing_status,
        source_filename=filename or "uploaded_library.csv",
        endpoints=endpoints,
        invalid_rows=_sanitize_json_records(result.invalid_df),
        combined_rows=_sanitize_json_records(result.combined_df),
        warnings=list(result.warnings),
        disclaimer=SCIENTIFIC_DISCLAIMER,
    )


def get_models_metrics_service() -> Dict[str, Any]:
    metrics = get_verified_validation_metrics()
    return {
        "source_notebook": "training_reference/Q-DruGenius_Development.ipynb",
        "validation_molecules": 8046,
        "unified_dataset_molecules": 32384,
        "observed_labels": 50075,
        "note": (
            "These metrics are held-out validation benchmark results from the original training "
            "experiment, distinct from single-molecule predictions on new compounds."
        ),
        "classification_macro": _sanitize_json_records(metrics["classification_macro"]),
        "regression_macro": _sanitize_json_records(metrics["regression_macro"]),
        "regression_taskwise": _sanitize_json_records(metrics["regression_taskwise"]),
        "win_counts": _sanitize_json_records(metrics["win_counts"]),
    }


def get_models_comparison_service() -> Dict[str, Any]:
    arch = get_model_architecture_summary()
    metrics = get_models_metrics_service()
    return {
        "architectures": arch,
        "project_stats": PROJECT_STATS,
        "quantum_simulation_note": (
            "The HybridQuantumADMET model executes an 8-qubit, 2-layer variational circuit "
            "(RY AngleEmbedding, trainable Rot gates, ring CNOT entanglement, Pauli-Z measurements) "
            "using PennyLane's CPU default.qubit simulator. It was not executed on physical quantum "
            "hardware and does not establish quantum advantage."
        ),
        "metrics": metrics,
    }


def list_history_service(
    search: str = "",
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> HistoryListResponse:
    db_path = get_history_db_path()
    rows = list_records(search_query=search, db_path=db_path)

    filtered_items: List[HistorySummaryItem] = []
    for r in rows:
        if start_date is not None or end_date is not None:
            try:
                rec_d = date.fromisoformat(r.date_str)
            except ValueError:
                continue
            if start_date is not None and rec_d < start_date:
                continue
            if end_date is not None and rec_d > end_date:
                continue
        filtered_items.append(
            HistorySummaryItem(
                record_id=r.record_id,
                molecule_name=r.molecule_name,
                smiles=r.smiles,
                date=r.date_str,
                time=r.time_str,
                created_at=r.created_at,
                is_corrupted=r.is_corrupted,
            )
        )
    return HistoryListResponse(total=len(filtered_items), records=filtered_items)


def get_history_detail_service(record_id: str) -> HistoryDetailResponse:
    db_path = get_history_db_path()
    try:
        detail = get_record(record_id, db_path=db_path)
    except HistoryManagerError as exc:
        msg = str(exc)
        if "not found" in msg.lower():
            raise ServiceNotFoundError(msg) from exc
        raise ServiceValidationError(msg) from exc

    val_res = validate_smiles(
        detail.canonical_smiles or detail.input_smiles,
        molecule_name=detail.molecule_name,
        generate_image=True,
    )
    mol_resp = _to_validation_response(val_res) if val_res.is_valid else None

    return HistoryDetailResponse(
        record_id=detail.record_id,
        molecule_name=detail.molecule_name,
        input_smiles=detail.input_smiles,
        canonical_smiles=detail.canonical_smiles,
        created_at=detail.created_at,
        molecule=mol_resp,
        descriptor_dict=detail.descriptor_dict,
        classification_results=_format_cls_items(detail.classification_results),
        regression_results=_format_reg_items(detail.regression_results),
        disclaimer=SCIENTIFIC_DISCLAIMER,
    )


def delete_history_service(record_id: str) -> bool:
    db_path = get_history_db_path()
    deleted = delete_record(record_id, db_path=db_path)
    if not deleted:
        raise ServiceNotFoundError(f"Saved prediction record '{record_id}' was not found.")
    return True


def generate_record_pdf_service(record_id: str) -> bytes:
    db_path = get_history_db_path()
    try:
        detail = get_record(record_id, db_path=db_path)
    except HistoryManagerError as exc:
        msg = str(exc)
        if "not found" in msg.lower():
            raise ServiceNotFoundError(msg) from exc
        raise ServiceValidationError(msg) from exc

    val_res = validate_smiles(
        detail.canonical_smiles or detail.input_smiles,
        molecule_name=detail.molecule_name,
        generate_image=True,
    )
    if not val_res.is_valid:
        raise ServiceValidationError("Stored molecule SMILES could not be validated for PDF generation.")

    return generate_single_molecule_pdf(
        validation=val_res,
        prediction=detail.to_prediction_bundle(),
        molecule_name=detail.molecule_name,
    )


def generate_single_pdf_from_smiles_service(smiles: str, molecule_name: str = "") -> bytes:
    val_res = validate_smiles(smiles, molecule_name=molecule_name, generate_image=True)
    if not val_res.is_valid or not val_res.canonical_smiles:
        raise ServiceValidationError(val_res.error_message or "Invalid SMILES string.")
    pred_bundle = predict_admet(val_res.canonical_smiles)
    if not pred_bundle.success:
        raise RuntimeError(pred_bundle.error_message or "Prediction failed for PDF report.")
    return generate_single_molecule_pdf(
        validation=val_res,
        prediction=pred_bundle,
        molecule_name=molecule_name,
    )


def generate_batch_pdf_from_payload_service(req: BatchPdfReportRequest) -> bytes:
    batch_res = BatchPredictionResult(
        success=True,
        total_molecules=req.total_molecules,
        valid_molecules=req.valid_molecules,
        invalid_molecules=req.invalid_molecules,
        processing_status=req.processing_status,
        combined_df=pd.DataFrame(req.combined_rows),
        invalid_df=pd.DataFrame(req.invalid_rows),
    )
    return generate_batch_summary_pdf(batch_res, source_filename=req.source_filename)


def get_dashboard_summary_service(
    molecule: str = "",
    start_date: Optional[date] = None,
    end_date: Optional[date] = None,
) -> Dict[str, Any]:
    db_path = get_history_db_path()
    details, corrupted_count = load_all_valid_history_details(db_path=db_path)
    filtered = filter_history_records(
        details,
        molecule_query=molecule,
        start_date=start_date,
        end_date=end_date,
    )
    datasets = build_dashboard_datasets(filtered)
    overview_rows = _sanitize_json_records(datasets["overview_df"])
    endpoints_rows = _sanitize_json_records(datasets["endpoints_df"])

    return {
        "summary": datasets["summary"],
        "corrupted_records_skipped": corrupted_count,
        "recent_experiments": overview_rows[:10],
        "overview_rows": overview_rows,
        "endpoints_rows": endpoints_rows,
        "validation_metrics": get_models_metrics_service(),
        "system_status": get_system_health_status(db_path=db_path, verify_engine_load=False),
        "disclaimer": SCIENTIFIC_DISCLAIMER,
    }


def get_system_status_service() -> Dict[str, Any]:
    db_path = get_history_db_path()
    checks = get_system_health_status(db_path=db_path, verify_engine_load=True)
    ready_count = sum(1 for row in checks if row["Status"] == "Ready")
    return {
        "overall_status": "Ready" if ready_count == len(checks) else "Degraded",
        "ready_checks": ready_count,
        "total_checks": len(checks),
        "checks": checks,
        "execution_mode": "CPU (PyTorch + PennyLane default.qubit simulator)",
        "project_stats": PROJECT_STATS,
    }


def get_liveness_health_service() -> Dict[str, Any]:
    try:
        artifacts = load_models_and_scalers()
        models_loaded = len(artifacts.task_names) == PROJECT_STATS["admet_tasks"]
    except Exception:
        models_loaded = False
    return {
        "status": "ok",
        "service": "Q-DruGenius API",
        "models_loaded": models_loaded,
    }
