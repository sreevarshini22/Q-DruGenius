"""FastAPI application entrypoint for Q-DruGenius – Quantum-Enhanced ADMET Prediction."""

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.api.routes import router as api_router
from backend.core.settings import get_cors_origins, get_history_db_path
from utils.history_manager import HistoryManagerError, init_history_db
from utils.prediction import PredictionEngineError, load_models_and_scalers


@asynccontextmanager
async def lifespan(_app: FastAPI):
    """Preload trained PyTorch models, scalers, and local SQLite DB once on startup."""
    try:
        load_models_and_scalers()
    except PredictionEngineError:
        # Allow /api/health and /api/system/status to report degraded artifact state cleanly
        pass
    try:
        init_history_db(db_path=get_history_db_path())
    except HistoryManagerError:
        pass
    yield


app = FastAPI(
    title="Q-DruGenius API",
    description="Quantum-Enhanced Multi-Task ADMET Prediction Backend (PyTorch + PennyLane + RDKit)",
    version="2.0.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=False,
    allow_methods=["GET", "POST", "DELETE", "OPTIONS"],
    allow_headers=["Content-Type", "Authorization", "Accept", "Origin", "X-Requested-With"],
    expose_headers=["Content-Disposition"],
)


@app.exception_handler(RequestValidationError)
async def validation_exception_handler(_request: Request, exc: RequestValidationError):
    """Return concise validation errors without exposing internal traces."""
    first_err = exc.errors()[0] if exc.errors() else {}
    msg = first_err.get("msg", "Invalid request payload.")
    return JSONResponse(status_code=422, content={"detail": msg})


@app.exception_handler(Exception)
async def unhandled_exception_handler(_request: Request, _exc: Exception):
    """Prevent leaking internal Python tracebacks or file paths."""
    return JSONResponse(
        status_code=500,
        content={"detail": "An internal processing error occurred. Check System Status for diagnostics."},
    )


app.include_router(api_router)
