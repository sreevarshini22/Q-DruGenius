# Q-DruGenius — Quantum-Enhanced Multi-Task ADMET Prediction

**Q-DruGenius** is a full-stack computational drug discovery and **ADMET** (Absorption, Distribution, Metabolism, Excretion, Toxicity) research platform built with **React + TypeScript + Tailwind CSS**, **FastAPI**, **PyTorch**, **PennyLane**, **RDKit**, and **SQLite**, while preserving the original **Streamlit** research interface (`app.py`) as an optional fallback.

---

## 1. Project Overview

Q-DruGenius pairs a trained **Classical Multi-Task Neural Network (`ClassicalADMET`)** baseline with a **Hybrid Quantum-Classical Neural Network (`HybridQuantumADMET`)** (`8` qubits, `2` variational quantum layers simulated on CPU via PennyLane `default.qubit`) to predict **`22` ADMET endpoints** (`13` classification + `9` regression) directly from molecular **SMILES** strings.

---

## 2. Problem Statement

Early-stage drug discovery requires evaluating Absorption, Distribution, Metabolism, Excretion, and Toxicity across dozens of heterogeneous assays simultaneously. Q-DruGenius integrates multi-task classical deep learning and parameterized quantum-classical feature fusion to analyze arbitrary candidate molecules cleanly via an interactive research workspace and REST API.

---

## 3. Key Features

1. **Dashboard Overview (`/`)**: KPI telemetry cards, recent prediction activity, validated benchmark snapshots, and live backend health status.
2. **Molecule Explorer (`/explorer`)**: Canonical & isomeric SMILES normalization, InChIKey generation, SVG 2D molecular structure rendering, Lipinski / Veber / QED descriptors, exact `8` model descriptors, and Morgan fingerprint density (`radius=2`, `2048` bits).
3. **ADMET Prediction Workspace (`/predict`)**: Single-molecule real CPU inference across all `22` ADMET endpoints from both models, ADMET pillar tabs (`All`, `Absorption`, `Distribution`, `Metabolism`, `Excretion`, `Toxicity`), probability delta charts, CSV export, and scientific PDF report generation.
4. **Virtual Screening (`/screening`)**: Batch CSV upload (`SMILES` column + optional `Name`/`ID`/`Identifier`), downloadable curated sample library CSV, per-row fault tolerance, batch metrics, full CSV export, and batch PDF summary reports.
5. **Model Comparison (`/models`)**: Transparent side-by-side architecture inspection, macro classification metrics, and task-wise regression R² benchmarks sourced from the training notebook.
6. **Research Analytics (`/analytics`)**: Interactive filtering by molecule and date window over SQLite prediction history, model delta distributions, positive-endpoint frequency charts, and endpoint-wise comparison views.
7. **Prediction History (`/history`)**: Persistent local SQLite database (`data/qdrugenius_history.db`) with search, date filtering, full record inspection, side-by-side molecule comparison, delete management, and PDF download.
8. **System Status (`/status`)**: Live operational checks for trained PyTorch checkpoints, scikit-learn scalers, RDKit, PennyLane CPU simulator, and SQLite persistence.

---

## 4. Dataset Information and Attribution

- **Source:** Unified **Therapeutics Data Commons (TDC)** ADMET benchmark (`32,384` unique molecules, `46,144` observed labels across `22` endpoints; `8,046` validation benchmark evaluations in `training_reference/Q-DruGenius_Development.ipynb`).
- **Features (`2,056` total):**
  - `2,048`-bit Morgan circular fingerprint (`radius = 2`) generated via RDKit.
  - `8` physicochemical descriptors (`MolWt`, `LogP`, `TPSA`, `HBD`, `HBA`, `RotatableBonds`, `RingCount`, `FractionCSP3`) standardized with `descriptor_standard_scaler.pkl`.
  - First `8` standardized features scaled to `[0, pi]` via `quantum_minmax_scaler.pkl` for angle embedding into the `8`-qubit circuit.

---

## 5. Technology Stack

- **Frontend SaaS UI:** React 18, TypeScript, Vite, Tailwind CSS, React Router, React Hook Form + Zod, Recharts, Lucide Icons, Vitest + React Testing Library
- **Backend REST API:** FastAPI, Uvicorn, Pydantic v2, Python-Multipart
- **ML / Quantum / Cheminformatics:** PyTorch (CPU), PennyLane (`default.qubit`), RDKit, Scikit-learn, Joblib, Pandas, NumPy
- **Reporting & Persistence:** Matplotlib + Pillow + PyPDF (scientific PDF generation), SQLite3
- **Preserved Research UI Fallback:** Streamlit + Altair (`app.py`)

---

## 6. Project Structure

```text
Q-DruGenius/
├── backend/                      # FastAPI REST API package
│   ├── api/routes.py             # API endpoints (/api/health, /api/predict/*, /api/history, /api/reports/*, ...)
│   ├── core/settings.py          # Environment-driven CORS, upload limit, DB path settings
│   ├── schemas/api_models.py     # Pydantic v2 request & response schemas
│   ├── services/admet_service.py # Cheminformatics & payload adapters reusing utils/
│   ├── main.py                   # FastAPI entrypoint with model preload lifespan
│   └── Dockerfile                # Container image definition for cloud API hosting
├── frontend/                     # React + TypeScript + Tailwind SaaS frontend
│   ├── src/
│   │   ├── components/           # Reusable scientific UI cards, badges, molecule SVG viewer, toasts
│   │   ├── context/              # Theme (Light/Dark) and Toast notification providers
│   │   ├── layouts/              # Responsive SaaS sidebar & top navigation bar
│   │   ├── pages/                # 8 full pages (Dashboard, Explorer, Predict, Screening, Models, Analytics, History, Status)
│   │   ├── services/api.ts       # Typed Axios API client
│   │   ├── types/admet.ts        # Full TypeScript domain models
│   │   ├── utils/export.ts       # Client CSV & Blob download helpers
│   │   └── __tests__/            # Vitest + Testing Library unit tests
│   ├── vercel.json               # SPA routing rewrites for static hosting
│   └── vite.config.ts            # Vite + Vitest configuration with /api dev proxy
├── config/settings.py            # Canonical 22 ADMET endpoints, training descriptor order, verified metrics
├── models/
│   ├── architectures.py          # Exact ClassicalADMET & HybridQuantumADMET definitions
│   └── saved_models/             # Pretrained best_classical_admet.pt & best_hybrid_admet.pt (~28.2 MB total)
├── scalers/                      # Pre-fitted descriptor_standard_scaler.pkl & quantum_minmax_scaler.pkl
├── utils/
│   ├── prediction.py             # Modular CPU inference engine, RDKit preprocessing, scaler/checkpoint loading
│   ├── pdf_report.py             # Single-molecule & batch scientific PDF generators
│   ├── history_manager.py        # Persistent local SQLite history CRUD + search + analytics aggregation
│   └── health.py                 # Runtime environment & artifact diagnostics
├── views/ & app.py               # Preserved Streamlit multi-page fallback UI
├── tests/                        # Backend pytest suite (test_phase1..7.py + test_backend_api.py)
├── .env.example                  # Backend environment template
├── render.yaml                   # Render Docker deployment blueprint for FastAPI backend
└── requirements.txt              # Full Python dependency manifest
```

---

## 7. Classical Model Architecture

- **Model Class:** `ClassicalADMET` (`models/architectures.py`)
- **Checkpoint:** `models/saved_models/best_classical_admet.pt`
- **Architecture:** Multi-layer perceptron taking `2,056` concatenated features (`2048` Morgan FP bits + `8` scaled descriptors):
  - `2056 -> 512` (`ReLU`, `Dropout(0.2)`)
  - `512 -> 256` (`ReLU`, `Dropout(0.2)`)
  - `256 -> 128` (`ReLU`)
  - `128 -> 22` multi-task output head

---

## 8. Quantum Model Architecture

- **Model Class:** `HybridQuantumADMET` (`models/architectures.py`)
- **Checkpoint:** `models/saved_models/best_hybrid_admet.pt`
- **Architecture:**
  - **Classical branch:** `2056 -> 512 -> 256 -> 128` (`ReLU`, `Dropout(0.2)`)
  - **Quantum branch (`QuantumFeatureLayer`):** `8`-qubit, `2`-layer parameterized variational quantum circuit executed on PennyLane `default.qubit` CPU simulator:
    - Y-rotation `AngleEmbedding` on the `8` min-max scaled descriptors
    - `2` variational layers of per-wire `qml.Rot` rotations + cyclic `qml.CNOT` entanglement
    - Expectation values `<PauliZ>` measured on each of the `8` wires -> `8`-dimensional quantum feature vector
  - **Fusion & output head:** Concatenates `128` classical + `8` quantum features -> `Linear(136, 128) -> ReLU -> Dropout(0.2) -> Linear(128, 22)`

---

## 9. API Endpoints Overview

- `GET /api/health` — Backend liveness and preloaded artifact check
- `GET /api/system/status` — Detailed 7-component operational health matrix & verified architecture stats
- `POST /api/molecule/validate` — SMILES canonicalization, RDKit SVG, and physicochemical properties
- `POST /api/molecule/descriptors` — Full physicochemical descriptors + exact `8` training descriptors + Morgan FP stats
- `POST /api/predict/single` — 22-endpoint inference (Classical + Hybrid) with optional idempotent SQLite persistence
- `POST /api/predict/batch` & `GET /api/screening/sample-csv` — Batch CSV virtual screening & curated library download
- `GET /api/models/metrics` & `GET /api/models/comparison` — Verified notebook validation metrics & model specifications
- `GET /api/history`, `GET /api/history/{record_id}`, `DELETE /api/history/{record_id}` — Persistent SQLite experiment history CRUD
- `POST /api/reports/single`, `GET /api/reports/{record_id}`, `POST /api/reports/batch` — Scientific PDF report generation
- `GET /api/dashboard/summary` — Research workspace & analytics summary with molecule/date filters

---

## 10. Installation

### Prerequisites
- Python `3.10–3.12` with RDKit, PyTorch, and PennyLane
- Node.js `18+` (verified on Node `20.20.0`)

### Install Python & Frontend Dependencies
```bash
python -m pip install -r requirements.txt
cd frontend
npm install
cd ..
```

---

## 11. Running Locally

### Start the FastAPI Backend (`http://127.0.0.1:8000`)
```bash
uvicorn backend.main:app --host 127.0.0.1 --port 8000 --reload
```
Interactive OpenAPI documentation is available at `http://127.0.0.1:8000/docs`.

### Start the React Frontend (`http://localhost:5173`)
In a second terminal:
```bash
cd frontend
npm run dev
```
Vite automatically proxies `/api/*` requests to `http://127.0.0.1:8000`.

### Optional: Preserved Streamlit Research UI
```bash
streamlit run app.py
```

---

## 12. Automated Verification

```bash
# Backend + ML integration & Phase 1-7 tests
python -m pytest -v

# Frontend TypeScript check & production bundle
cd frontend
npm run build

# Frontend Vitest unit tests
npm test
```

---

## 13. Evaluation Methodology

- **Classification (`0..12`):** Raw logits converted with `sigmoid(logit)` at threshold `0.50`; evaluated in the training notebook using Accuracy, Precision, Recall, F1, and ROC-AUC (`8,046` validation benchmark rows).
- **Regression (`13..21`):** Evaluated directly in original unscaled TDC target units using MAE, RMSE, and R².
- Individual molecule predictions do not have ground-truth labels and are clearly separated from validation benchmark metrics.

---

## 14. Scientific Limitations

- Predictions are computational research estimates and require experimental validation.
- The hybrid model runs on PennyLane's `default.qubit` CPU simulator, not real quantum hardware, and does not claim quantum advantage.
- Classification probabilities are uncalibrated `sigmoid(logit)` outputs at threshold `0.50`.
- Existing `.pkl` scalers were serialized with `scikit-learn 1.6.1`, which triggers an `InconsistentVersionWarning` on newer `scikit-learn` versions while retaining identical numeric transforms.

---

## 15. Deployment Instructions

1. **GitHub Preparation:** Ensure trained artifacts (`models/saved_models/best_classical_admet.pt`, `models/saved_models/best_hybrid_admet.pt`, `scalers/descriptor_standard_scaler.pkl`, `scalers/quantum_minmax_scaler.pkl`) are committed (`~28.2 MB` combined checkpoints, under GitHub's `100 MB` file limit).
2. **Deploy FastAPI Backend (Render / Railway / Docker):**
   - Use `render.yaml` or `backend/Dockerfile` (`uvicorn backend.main:app --host 0.0.0.0 --port ${PORT:-8000}`).
   - Configure `QDG_CORS_ORIGINS` with your deployed frontend domain (e.g., `https://q-drugenius.vercel.app`).
   - Note: On stateless hosts with ephemeral containers, SQLite prediction history resets unless a persistent volume is mounted and `QDG_HISTORY_DB_PATH` points to it (falling back automatically to `tempfile.gettempdir()` if read-only).
3. **Deploy React Frontend (Vercel / Netlify):**
   - Set Root Directory to `frontend/`, Build Command `npm run build`, Output Directory `dist`.
   - Set environment variable `VITE_API_BASE_URL` to your deployed FastAPI backend URL (e.g., `https://qdrugenius-api.onrender.com`).
   - `frontend/vercel.json` provides client-side React Router SPA rewrites.
4. **Optional Streamlit Cloud Fallback:** Deploy with Python `3.10–3.12`, `requirements.txt`, and entrypoint `app.py` (`.streamlit/config.toml` preconfigured).
