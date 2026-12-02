# FINAL PROJECT REPORT — Q-DruGenius

**Platform:** **Q-DruGenius — Quantum-Enhanced Multi-Task ADMET Prediction**  
**Architecture:** Full-Stack Scientific SaaS (**React + TypeScript + Vite + Tailwind CSS** Frontend + **FastAPI + Uvicorn** Backend) with preserved **Streamlit** research fallback (`app.py`)  
**Completion Date:** 2026-12-02

---

## 1. Executive Summary

Q-DruGenius has been upgraded from a multi-page Streamlit prototype (Phases 1–7) into a modular, production-style full-stack computational drug discovery SaaS platform backed by **FastAPI** and a **React + TypeScript + Tailwind CSS** single-page application. All original trained PyTorch/PennyLane models, scikit-learn scalers, RDKit preprocessing order, SQLite persistence, PDF report generation, and the existing Streamlit fallback (`app.py`, `views/`) remain intact and verified.

---

## 2. System Architecture & Repository Structure

### Backend (`backend/`)
- **`backend/main.py`**: FastAPI application entrypoint with startup `lifespan` preloading trained checkpoints/scalers (`load_models_and_scalers()`) and initializing SQLite persistence (`init_history_db()`), CORS middleware (`QDG_CORS_ORIGINS`), Pydantic validation exception handlers, and global error sanitization (never exposes Python tracebacks or host filesystem paths).
- **`backend/core/settings.py`**: Environment-driven runtime configuration (`QDG_CORS_ORIGINS`, `QDG_MAX_UPLOAD_MB`, `QDG_HISTORY_DB_PATH`).
- **`backend/schemas/api_models.py`**: Strict Pydantic v2 request and response schemas covering molecule validation, descriptor inspection, 22-task prediction outputs, batch CSV screening, model metrics/architecture metadata, history records, dashboard summaries, and system health.
- **`backend/services/admet_service.py`**: Cheminformatics & payload adapter layer wrapping `utils/prediction.py`, `utils/history_manager.py`, `utils/pdf_report.py`, and `utils/health.py` cleanly without altering training logic.
- **`backend/api/routes.py`**: REST endpoints:
  - `GET /api/health`
  - `GET /api/system/status`
  - `POST /api/molecule/validate`
  - `POST /api/molecule/descriptors`
  - `POST /api/predict/single`
  - `POST /api/predict/batch`
  - `GET /api/screening/sample-csv`
  - `GET /api/models/metrics`
  - `GET /api/models/comparison`
  - `GET /api/history`, `GET /api/history/{record_id}`, `DELETE /api/history/{record_id}`
  - `POST /api/reports/single`, `GET /api/reports/{record_id}`, `POST /api/reports/batch`
  - `GET /api/dashboard/summary`
- **`backend/Dockerfile`** & **`render.yaml`**: Containerized deployment definitions for the FastAPI API service.

### Frontend (`frontend/`)
- **Core Infrastructure:** Vite (`vite.config.ts` with `/api` dev proxy), TypeScript (`tsconfig.json`, `vite-env.d.ts`), Tailwind CSS (`tailwind.config.js`), Light/Dark theme switcher (`ThemeContext.tsx`), global notifications (`ToastContext.tsx` + `ToastContainer.tsx`), responsive collapsible sidebar & breadcrumb shell (`AppShell.tsx`), and typed Axios client (`services/api.ts`).
- **8 Interactive SaaS Pages (`frontend/src/pages/`):**
  1. `DashboardPage.tsx` (`/`) — Real SQLite activity metrics, benchmark cards, model architecture overview, and live backend health status.
  2. `MoleculeExplorerPage.tsx` (`/explorer`) — SMILES validation, canonical/isomeric SMILES, InChIKey, SVG structure viewer, RDKit physicochemical descriptors, exact 8 training descriptors, and Morgan FP statistics.
  3. `PredictionPage.tsx` (`/predict`) — Zod-validated single-molecule prediction across all 22 endpoints (13 classification + 9 regression), ADMET pillar filters, probability delta Recharts comparison chart, CSV export, and scientific PDF download.
  4. `ScreeningPage.tsx` (`/screening`) — CSV virtual screening upload, curated sample library download, row-level fault-tolerant validation, batch metrics, CSV export, and batch PDF report generation.
  5. `ModelComparisonPage.tsx` (`/models`) — Verified `ClassicalADMET` vs `HybridQuantumADMET` layer specs, notebook macro classification metrics, and task-wise regression R² comparison charts.
  6. `AnalyticsPage.tsx` (`/analytics`) — Interactive filtering over prediction history by molecule & date window, classification positive counts, and regression distribution charts.
  7. `HistoryPage.tsx` (`/history`) — Persistent SQLite experiment explorer with search, date filters, side-by-side record comparison, PDF export, and delete confirmation.
  8. `SystemStatusPage.tsx` (`/status`) — Live 7-component operational readiness matrix and CPU execution telemetry.
- **Static Hosting Config:** `frontend/vercel.json` (SPA fallback rewrites) & `frontend/.env.example`.

---

## 3. Trained Model & Preprocessing Artifact Integrity Verification

All existing trained weights, scalers, and reference notebook were verified **unchanged** by byte length and modification timestamp (`Get-Item models/saved_models/*, scalers/*, training_reference/*`):

| Artifact | Byte Size | Last Modified | Status |
|---|---:|---|---|
| `models/saved_models/best_classical_admet.pt` | `14,654,065` | `2026-12-02 10:22:59` | Verified Unmodified |
| `models/saved_models/best_hybrid_admet.pt` | `14,868,563` | `2026-12-02 10:25:47` | Verified Unmodified |
| `scalers/descriptor_standard_scaler.pkl` | `807` | `2026-12-02 10:36:07` | Verified Unmodified |
| `scalers/quantum_minmax_scaler.pkl` | `839` | `2026-12-02 10:38:42` | Verified Unmodified |
| `training_reference/Q-DruGenius_Development.ipynb` | `3,596,153` | `2026-12-02 10:30:56` | Verified Unmodified |

- **Classical Architecture (`ClassicalADMET`):** `2056 -> 512 -> 256 -> 128 -> 22` (`ReLU`, `Dropout(0.2)`).
- **Hybrid Quantum-Classical Architecture (`HybridQuantumADMET`):** Classical trunk (`2056 -> 512 -> 256 -> 128`) concatenated with an `8`-qubit, `2`-layer PennyLane `default.qubit` variational circuit (`AngleEmbedding(..., rotation="Y")`, per-wire `Rot`, cyclic `CNOT`, `PauliZ` expectations) -> `Linear(136, 128) -> ReLU -> Dropout(0.2) -> Linear(128, 22)`.
- **Exact Preprocessing:** `2,048`-bit Morgan FP (`radius=2`) + `8` descriptors (`MolWt`, `LogP`, `TPSA`, `HBD`, `HBA`, `RotatableBonds`, `RingCount`, `FractionCSP3`) standardized with `descriptor_standard_scaler.pkl`, with the `8` standardized features scaled via `quantum_minmax_scaler.pkl` for angle embedding.

---

## 4. Verification & Test Results (Executed After All Final Edits)

### A. Python Compilation Check
- Command: `python -m compileall -q app.py config models utils views tests backend`
- Result: **Exited `0`** (all Python packages and test modules compiled cleanly).

### B. Backend & ML Integration Test Suite (`pytest`)
- Command: `python -m pytest -v`
- Result: **`34 passed, 1 warning in 67.75s`** (`0` failed, `0` skipped, `0` deselected):
  - `tests/test_backend_api.py`: `4 passed` (health & status, molecule validate & descriptors, single prediction + idempotent SQLite persistence + PDF reports, batch CSV screening + model metrics/comparison + batch PDF)
  - `tests/test_phase1.py` – `tests/test_phase7.py`: `30 passed` (exact model/scaler loading, preprocessing tensor shapes, 22-endpoint CPU inference, batch CSV fault tolerance, PDF validity & pagination, SQLite CRUD & corruption resilience, benchmark metrics fidelity, environment health & README/config validation, preserved Streamlit UI navigation)
  - Non-fatal warning observed: `StarletteDeprecationWarning` inside FastAPI `TestClient` (`httpx` / `starlette.testclient`).

### C. Live FastAPI Uvicorn Server Verification
- Command: Started `python -m uvicorn backend.main:app --host 127.0.0.1 --port 8019` locally and probed endpoints in the same command session:
  - `GET /api/health` -> **`HTTP 200`**: `{"status":"ok","service":"Q-DruGenius API","models_loaded":true}`
  - `GET /api/system/status` -> **`HTTP 200`**: **`ready_checks=7/7`**

### D. Frontend Production Build & Vitest Suite
- Command: `npm run build` (`tsc && vite build`) inside `frontend/`
  - Result: **Succeeded** (`✓ 2255 modules transformed`, `✓ built in 21.57s`, generated `dist/index.html`, `dist/assets/index-DhpUTSGO.css`, `dist/assets/index-CyZf0vgs.js`). Note: Vite reports bundle chunk >500 kB due to Recharts bundling.
- Command: `npm test` (`vitest run`) inside `frontend/`
  - Result: **Succeeded (`1 passed`, `5 passed` tests in `src/__tests__/App.test.tsx`, `Duration 24.24s`)** covering Dashboard rendering, SMILES whitespace validation, single-molecule 22-endpoint prediction & PDF/CSV actions, empty Prediction History state, and System Status diagnostics.

---

## 5. Performance Considerations & Scientific / Operational Limitations

1. **Quantum Simulation Overhead:** `HybridQuantumADMET` runs PennyLane's `default.qubit` statevector simulator on CPU (not physical quantum hardware) and makes no claim of quantum speedup. Single-molecule latency is interactive, whereas large batch CSV files (`100+` molecules) scale linearly with CPU circuit evaluations.
2. **Uncertainty & Calibration:** Binary classification endpoints (`0..12`) emit uncalibrated `sigmoid(logit)` probabilities evaluated against a fixed `0.50` threshold; regression endpoints (`13..21`) emit raw predicted values on TDC target scales without conformal/Bayesian error bars.
3. **Scikit-Learn Pickle Compatibility:** `descriptor_standard_scaler.pkl` and `quantum_minmax_scaler.pkl` were serialized with `scikit-learn 1.6.1` and work numerically on newer versions (may emit `InconsistentVersionWarning` logs on startup).
4. **Local Persistence Scope:** SQLite storage (`data/qdrugenius_history.db`) has no multi-user authentication; on stateless container hosts without persistent disk mounts, history resets on container restart (or uses OS temp storage if the workspace directory is read-only).

---

## 6. Deployment Readiness & Manual User Actions Remaining

As requested, Git initialization and public deployment were **not** executed automatically. When ready to publish:

1. **Initialize Git & Push to GitHub:** Ensure `models/saved_models/*.pt` and `scalers/*.pkl` (~28.2 MB combined, under GitHub's 100 MB per-file limit) are committed while `.gitignore` excludes `frontend/node_modules/`, `frontend/dist/`, `.env*`, and local `data/*.db`.
2. **Host FastAPI Backend (Render / Railway / Docker):** Deploy with `render.yaml` or `backend/Dockerfile`, set `QDG_CORS_ORIGINS` to your production frontend origin, and attach a persistent volume if preserving SQLite history across deploys (`QDG_HISTORY_DB_PATH`).
3. **Host React Frontend (Vercel / Netlify):** Point root directory to `frontend/`, build command `npm run build`, output directory `dist`, set `VITE_API_BASE_URL` to your deployed FastAPI URL, and rely on `frontend/vercel.json` for client-side routing.
