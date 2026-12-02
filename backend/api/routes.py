"""REST API route handlers for Q-DruGenius."""

from datetime import date
from typing import Optional

from fastapi import APIRouter, File, HTTPException, Query, UploadFile
from fastapi.responses import Response

from backend.core.settings import get_max_upload_bytes
from backend.schemas.api_models import (
    BatchPdfReportRequest,
    BatchPredictResponse,
    DeleteRecordResponse,
    HistoryDetailResponse,
    HistoryListResponse,
    MoleculeDescriptorsResponse,
    MoleculeInputRequest,
    MoleculeValidationResponse,
    SinglePredictRequest,
    SinglePredictResponse,
)
from backend.services.admet_service import (
    ServiceNotFoundError,
    ServiceValidationError,
    delete_history_service,
    generate_batch_pdf_from_payload_service,
    generate_record_pdf_service,
    generate_single_pdf_from_smiles_service,
    get_dashboard_summary_service,
    get_history_detail_service,
    get_liveness_health_service,
    get_models_comparison_service,
    get_models_metrics_service,
    get_system_status_service,
    list_history_service,
    molecule_descriptors_service,
    predict_batch_service,
    predict_single_service,
    validate_molecule_service,
)
from utils.batch_prediction import build_sample_batch_csv_bytes
from utils.report_generator import ReportGenerationError

router = APIRouter(prefix="/api", tags=["Q-DruGenius ADMET API"])


@router.get("/health")
def health_check():
    return get_liveness_health_service()


@router.get("/system/status")
def system_status():
    return get_system_status_service()


@router.post("/molecule/validate", response_model=MoleculeValidationResponse)
def validate_molecule(payload: MoleculeInputRequest):
    try:
        return validate_molecule_service(payload.smiles, payload.molecule_name)
    except ServiceValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/molecule/descriptors", response_model=MoleculeDescriptorsResponse)
def molecule_descriptors(payload: MoleculeInputRequest):
    try:
        return molecule_descriptors_service(payload.smiles, payload.molecule_name)
    except ServiceValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post("/predict/single", response_model=SinglePredictResponse)
def predict_single(payload: SinglePredictRequest):
    try:
        return predict_single_service(payload)
    except ServiceValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/screening/sample-csv")
def download_sample_screening_csv():
    return Response(
        content=build_sample_batch_csv_bytes(),
        media_type="text/csv",
        headers={"Content-Disposition": 'attachment; filename="qdrugenius_sample_library.csv"'},
    )


@router.post("/predict/batch", response_model=BatchPredictResponse)
async def predict_batch(file: UploadFile = File(...)):
    filename = file.filename or "uploaded.csv"
    if not filename.lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a valid .csv file.")

    max_bytes = get_max_upload_bytes()
    content = await file.read(max_bytes + 1)
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"Uploaded CSV exceeds maximum allowed size ({max_bytes // (1024 * 1024)} MB).",
        )

    try:
        return predict_batch_service(content, filename)
    except ServiceValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc


@router.get("/models/metrics")
def models_metrics():
    return get_models_metrics_service()


@router.get("/models/comparison")
def models_comparison():
    return get_models_comparison_service()


@router.get("/history", response_model=HistoryListResponse)
def get_history(
    search: str = Query(default="", max_length=200),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
):
    return list_history_service(search=search, start_date=start_date, end_date=end_date)


@router.get("/history/{record_id}", response_model=HistoryDetailResponse)
def get_history_record(record_id: str):
    try:
        return get_history_detail_service(record_id)
    except ServiceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ServiceValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@router.delete("/history/{record_id}", response_model=DeleteRecordResponse)
def delete_history_record(record_id: str):
    try:
        deleted = delete_history_service(record_id)
        return DeleteRecordResponse(deleted=deleted, record_id=record_id)
    except ServiceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post("/reports/single")
def download_single_pdf(payload: MoleculeInputRequest):
    try:
        pdf_bytes = generate_single_pdf_from_smiles_service(payload.smiles, payload.molecule_name)
    except ServiceValidationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except ReportGenerationError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc
    except RuntimeError as exc:
        raise HTTPException(status_code=503, detail=str(exc)) from exc

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="QDruGenius_ADMET_Report.pdf"'},
    )


@router.get("/reports/{record_id}")
def download_record_pdf(record_id: str):
    try:
        pdf_bytes = generate_record_pdf_service(record_id)
    except ServiceNotFoundError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
    except ServiceValidationError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    except ReportGenerationError as exc:
        raise HTTPException(status_code=500, detail=str(exc)) from exc

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="QDruGenius_{record_id}_Report.pdf"'},
    )


@router.post("/reports/batch")
def download_batch_pdf(payload: BatchPdfReportRequest):
    try:
        pdf_bytes = generate_batch_pdf_from_payload_service(payload)
    except ReportGenerationError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    return Response(
        content=pdf_bytes,
        media_type="application/pdf",
        headers={"Content-Disposition": 'attachment; filename="QDruGenius_Batch_Summary_Report.pdf"'},
    )


@router.get("/dashboard/summary")
def dashboard_summary(
    molecule: str = Query(default="", max_length=200),
    start_date: Optional[date] = Query(default=None),
    end_date: Optional[date] = Query(default=None),
):
    return get_dashboard_summary_service(
        molecule=molecule,
        start_date=start_date,
        end_date=end_date,
    )
