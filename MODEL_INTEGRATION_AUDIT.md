# Q-DruGenius – Model Integration Audit (Pre-Phase 2)

**Audit Date:** 2026-12-01  
**Workspace Audited:** `c:\Users\sreev\OneDrive\Desktop\Q-DruGenius`  
**Audit Scope:** Read-only inspection of existing project files, checkpoint availability, preprocessing requirements, task definitions, and local Python runtime compatibility prior to Phase 2 integration.

---

## 1. Files Found in Workspace

No trained checkpoints, original training scripts, preprocessing code, scalers, or task metadata files were found in `c:\Users\sreev\OneDrive\Desktop\Q-DruGenius`. Only the Phase 1 application files exist:

- **Application Entry & Config**
  - `app.py` — Streamlit entrypoint and sidebar navigation.
  - `config/settings.py` — App metadata, `PROJECT_STATS` (`admet_tasks=22`, `qubits=8`, `quantum_layers=2`), and 22 generic placeholder endpoint entries (`ADMET_ENDPOINTS`).
  - `requirements.txt` — Project dependencies (`streamlit`, `torch`, `rdkit`, `pandas`, `numpy`, `plotly`, `pennylane`, `matplotlib`, `pillow`, `pytest`).
  - `README.md` — Local setup and Phase 1 overview.
- **Model Integration Stubs (Placeholders Only)**  
  - `models/model_interface.py` — Placeholder ADMET output and comparison table helpers; does not load checkpoints or fabricate values.
  - `models/artifact_registry.py` — Artifact presence checker (`inspect_required_artifacts()`).
  - `models/saved_models/.gitkeep` — Empty checkpoint directory (no `.pt` or `.pth` files present).
- **Phase 1 Chemistry & UI**
  - `utils/chemistry.py` — RDKit SMILES validation, error diagnostics, 2D SVG/PNG rendering, general RDKit physicochemical summary, and gated `compute_training_features()` hook.
  - `utils/ui_helpers.py`, `assets/styles.css` — Blue/white/subtle-cyan scientific theme and card helpers.
  - `views/home.py`, `views/prediction.py`, `views/comparison.py`, `views/about.py` — Current Streamlit page views.
- **Tests**
  - `tests/test_phase1.py` — 6 automated unit/UI tests for Phase 1.

---

## 2. Files Missing (Required Before Phase 2)

All 10 items requested for Phase 2 integration were checked against the workspace:

| # | Item | Status | What Is Missing / Unverified |
| --- | --- | --- | --- |
| 1 | Existing Python model architecture definitions | **Missing** | No `.py` or `.ipynb` training/model file exists in the workspace defining the exact PyTorch `nn.Module` classes and PennyLane QNode/TorchLayer. |
| 2 | Classical model checkpoint (`best_classical_admet.pt`) | **Missing** | File `best_classical_admet.pt` is not in `models/saved_models/` or anywhere in the workspace. |
| 3 | Hybrid model checkpoint (`best_hybrid_admet.pt`) | **Missing** | File `best_hybrid_admet.pt` is not in `models/saved_models/` or anywhere in the workspace. |
| 4 | Original feature preprocessing implementation | **Missing** | No training featurization script exists to verify exact vector construction for the `2056`-dimensional input. |
| 5 | Morgan fingerprint configuration | **Partial (User-Specified)** | `radius=2`, `2048` bits is known from your specification, but exact RDKit options (`useChirality`, `useBondTypes`, `useFeatures`, generator vs `AllChem.GetMorganFingerprintAsBitVect`, and concatenation order relative to the 8 descriptors) are not in code. |
| 6 | Eight RDKit molecular descriptors | **Missing** | The exact list, order, and NaN/outlier handling of the **8 RDKit descriptors** (`2056 - 2048 = 8`) are missing. |
| 7 | Input normalization / scaling parameters | **Missing** | No scaler file (e.g., `.pkl`, `.joblib`, `.npz`, `.pt`) or embedded scaling stats, and unknown whether scaling applies to the 8 descriptors only or all 2056 features. |
| 8 | Exact ordering of all 22 ADMET tasks | **Missing** | No task manifest mapping output indices `0..21` to exact endpoint names, categories, and the **13 classification + 9 regression** assignment. |
| 9 | Classification & regression output processing | **Missing** | Unknown whether classification outputs in checkpoints are raw logits (requiring `sigmoid`) or probabilities, whether custom decision thresholds apply, and whether regression outputs require inverse scaling/un-logging and what units each uses. |
| 10 | Additional loading & evaluation artifacts | **Missing** | Checkpoint internal schema (`state_dict` keys vs wrapped dict metadata) cannot be inspected until `.pt` files are placed in `models/saved_models/`. Validation metrics JSON/CSV is also absent. |

---

## 3. Model Loading Requirements

Based on your provided architecture summary, loading the existing checkpoints cleanly without altering trained weights requires:

1. **Place Checkpoints Without Modification**
   - Copy `best_classical_admet.pt` and `best_hybrid_admet.pt` into `models/saved_models/` (read-only during inference).
2. **Exact Classical Architecture (`2056 -> 512 -> 256 -> 128 -> 22`)**
   - To avoid `state_dict` key/shape mismatches, we need the exact PyTorch layer definitions from training:
     - Layer attribute names (e.g., `self.net = nn.Sequential(...)` vs named `fc1`, `fc2`, `fc3`, `out` or separate shared trunk + 22 task heads).
     - Exact activation functions (`ReLU`, `LeakyReLU`, `GELU`, `SiLU`, etc.), normalization layers (`BatchNorm1d`, `LayerNorm`, or none), and `Dropout` layers (presence affects `Sequential` indices!).
3. **Exact Hybrid Quantum-Classical Architecture (`classical branch + 8-qubit quantum circuit`)**
   - Confirmed quantum components: `8` qubits, `2` layers, `RY` `AngleEmbedding`, trainable `Rot` gates, ring `CNOT` entanglement, and `PauliZ` expectation measurements (`8` outputs).
   - Unverified details needed from original model code (or `state_dict` inspection once `best_hybrid_admet.pt` is present):
     - Exact classical pre-quantum compression layer dimensions feeding `AngleEmbedding` (must project to 8 features, with or without `tanh`/`sigmoid`/scaling to `[0, pi]` or `[-pi, pi]`).
     - Whether the classical branch (`512 -> 256 -> 128` or similar) runs in parallel with the 8-qubit quantum branch (concatenated fusion before the 22-output layer) or sequentially.
     - Exact PennyLane QNode parameter name/shape (e.g., `qml.qnn.TorchLayer` weight key and shape `(2, 8, 3)` for `Rot(phi, theta, omega)` across 2 layers × 8 qubits) and quantum device (`default.qubit` vs `lightning.qubit`).
4. **Checkpoint Loading Strategy**
   - Inspect checkpoint keys (`torch.load(..., map_location="cpu")`) before constructing final inference wrappers so we know whether each `.pt` file is a raw `state_dict`, a dictionary (`{"model_state_dict": ..., ...}`), or a serialized model object.

---

## 4. Preprocessing Requirements

To reproduce the exact `2056`-dimensional input tensor `[1, 2056]` (`torch.float32`):

1. **Morgan Fingerprint (2048 bits)**
   - Exact RDKit call (`AllChem.GetMorganFingerprintAsBitVect` vs `rdFingerprintGenerator.GetMorganGenerator`), `radius=2`, `nBits=2048`, plus exact flags (`useChirality`, `useFeatures`, `useBondTypes`).
2. **8 RDKit Molecular Descriptors**
   - Exact ordered list of the 8 RDKit descriptor functions and exact handling of edge cases (e.g., `NaN`/`inf` replacement or salt stripping before featurization).
3. **Feature Concatenation Order**
   - Exact order: `[Morgan 2048, Descriptors 8]` vs `[Descriptors 8, Morgan 2048]`.
4. **Feature Normalization / Scaling**
   - Exact scaler object or `mean`/`std` (or `min`/`max`) parameters saved from the training split, plus which slice of the 2056 vector is scaled.
5. **Output Post-Processing & Task Manifest**
   - Exact index mapping `0..21`:
     - Which 13 indices are classification (and whether to apply `torch.sigmoid`, plus any task-specific threshold).
     - Which 9 indices are regression (and any inverse transform, unit, and scientific description).

---

## 5. Compatibility Issues Observed in Local Environment

Verified directly in the active Python environment (`C:\Users\sreev\AppData\Local\Programs\Python\Python312\python.exe`):

| Package / Component | Installed Version | Potential Compatibility Issue & Mitigation |
| --- | --- | --- |
| **PyTorch** | `2.14.1+cpu` (`cuda: False`) | 1. **CPU-only runtime:** Checkpoints trained on CUDA must be loaded with `map_location=torch.device("cpu")`.<br>2. **`weights_only` default (PyTorch >= 2.6):** `torch.load` defaults to `weights_only=True`. If a `.pt` checkpoint contains non-tensor Python objects (e.g., NumPy arrays, `sklearn` scalers, or pickled classes), loading will fail with `UnpicklingError` unless handled explicitly after inspecting the checkpoint format. |
| **PennyLane** | `0.45.1` (`pennylane_lightning 0.45.0`) | Verify whether the hybrid model used `default.qubit` or `lightning.qubit` and confirm `qml.qnn.TorchLayer` parameter names/shapes match `best_hybrid_admet.pt` cleanly under `pennylane 0.45.1`. |
| **RDKit** | `2026.9.3` | Both `AllChem.GetMorganFingerprintAsBitVect` and `rdFingerprintGenerator.GetMorganGenerator(radius=2, fpSize=2048)` are available. Verify exact bit equivalence with the original training RDKit version once preprocessing code is provided. |
| **NumPy / Pandas / scikit-learn** | `numpy 2.5.2`, `pandas 3.0.5`, `sklearn 1.9.0` | If a training scaler was pickled under `numpy 1.x` or an older `scikit-learn` version, `pickle`/`joblib` loading may emit `InconsistentVersionWarning` or fail on NumPy 2.x internals. Extracting numeric `mean_` / `scale_` values or saving scaler stats in JSON/PyTorch tensors is safer. |
| **Phase 4 / 6 Dependencies** | `plotly` not installed | `plotly` (listed in `requirements.txt`) is not yet installed in `Python312` (not needed for Phase 2 inference, required for Phase 4 interactive charts). PDF generation library (e.g., `reportlab` or `fpdf2`) will also be needed in Phase 6. |

---

## 6. Recommended Next Steps to Unblock Phase 2

1. Copy `best_classical_admet.pt` and `best_hybrid_admet.pt` into `models/saved_models/`.
2. Share or copy into the project:
   - The original Python model definition file (or training script/notebook).
   - The original preprocessing/featurization code (showing the 8 RDKit descriptors, Morgan FP options, concatenation order, and scaling).
   - Any saved scaler file (`.pkl`/`.joblib`/`.pt`/`.json`) and the 22-task ordering/metadata (and validation metrics, if available).
3. Once added, I will inspect the checkpoint keys (read-only) to verify 100% architecture and shape alignment before writing any Phase 2 prediction code.
