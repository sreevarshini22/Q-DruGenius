# Q-DruGenius – Model Verification Report (Pre-Phase 2)

**Verification Date:** 2026-12-02  
**Workspace:** `c:\Users\sreev\OneDrive\Desktop\Q-DruGenius`  
**Verification Scope:** Read-only inspection of the training notebook, PyTorch checkpoints (loaded on CPU with `weights_only=True`), scikit-learn scalers, feature preprocessing, and 22-task ordering. No models were retrained, no checkpoints or Phase 1 files were modified, and no predictions were generated.

---

## 1. Inspected Artifact Locations

| Artifact | Expected / Mentioned Path | Actual Path Found | Size |
| --- | --- | --- | --- |
| Classical checkpoint | `models/saved_models/best_classical_admet.pt` | `models/saved_models/best_classical_admet.pt` | 14,654,065 bytes |
| Hybrid checkpoint | `models/saved_models/best_hybrid_admet.pt` | `models/saved_models/best_hybrid_admet.pt` | 14,868,563 bytes |
| Standard scaler | `descriptor_standard_scaler.pkl` | `scalers/descriptor_standard_scaler.pkl` | 807 bytes |
| Quantum MinMax scaler | `quantum_minmax_scaler.pkl` | `scalers/quantum_minmax_scaler.pkl` | 839 bytes |
| Training notebook | `docs/training_reference/Q-DruGenius_Development.ipynb` | `training_reference/Q-DruGenius_Development.ipynb` | 3,596,153 bytes |

> **Path Note:** The training notebook is located at `training_reference/Q-DruGenius_Development.ipynb` rather than `docs/training_reference/`. The notebook contains 232 cells; **Cells 192–230** (`STEP 14`–`STEP 20C`) represent the final unified 22-task pipeline that produced the checkpoints and scalers above.

---

## 2. Exact Classical PyTorch Model Architecture (`ClassicalADMET`)

Extracted from `Q-DruGenius_Development.ipynb` (Cell 199) and verified against `best_classical_admet.pt`:

- **Class Name:** `ClassicalADMET(nn.Module)`
- **Input Tensor:** `(batch_size, 2056)` (`torch.float32`)
- **Layers:**
  - `self.shared = nn.Sequential(`
    - `0`: `nn.Linear(2056, 512)`
    - `1`: `nn.ReLU()`
    - `2`: `nn.Dropout(0.2)`
    - `3`: `nn.Linear(512, 256)`
    - `4`: `nn.ReLU()`
    - `5`: `nn.Dropout(0.2)`
    - `6`: `nn.Linear(256, 128)`
    - `7`: `nn.ReLU()`
    `)`
  - `self.output = nn.Linear(128, 22)`
- **Forward Pass:** `self.output(self.shared(x))` -> `(batch_size, 22)`
- **Total Parameters:** `1,220,246`

---

## 3. Exact Hybrid Quantum-Classical Model Architecture (`HybridQuantumADMET`)

Extracted from `Q-DruGenius_Development.ipynb` (Cells 206, 207, 208, 218) and verified against `best_hybrid_admet.pt`:

- **Class Name:** `HybridQuantumADMET(nn.Module)`
- **Inputs:**
  - `x_classical`: `(batch_size, 2056)` (`torch.float32`)
  - `x_quantum`: `(batch_size, 8)` (`torch.float32`, scaled to `[0, pi]`)
- **Classical Branch (`self.classical_branch`):**
  - `nn.Sequential`: `Linear(2056, 512)` -> `ReLU` -> `Dropout(0.2)` -> `Linear(512, 256)` -> `ReLU` -> `Dropout(0.2)` -> `Linear(256, 128)` -> `ReLU`
- **Quantum Branch (`self.quantum_branch = QuantumFeatureLayer()`):**
  - **PennyLane Device:** `qml.device("default.qubit", wires=8)`
  - **QNode:** `@qml.qnode(q_device, interface="torch")` (`N_QUBITS = 8`, `N_LAYERS = 2`)
  - **Circuit Operations:**
    1. `qml.AngleEmbedding(inputs, wires=range(8), rotation="Y")`
    2. Repeat for `layer` in `0..1`:
       - `qml.Rot(weights[layer, wire, 0], weights[layer, wire, 1], weights[layer, wire, 2], wires=wire)` for `wire` in `0..7`
       - Ring `qml.CNOT(wires=[wire, (wire + 1) % 8])` for `wire` in `0..7`
    3. Return `tuple(qml.expval(qml.PauliZ(wires=i)) for i in range(8))`
  - **TorchLayer:** `qml.qnn.TorchLayer(quantum_circuit, {"weights": (2, 8, 3)})` (`48` trainable quantum parameters)
  - **Output Shape Adapter (`QuantumFeatureLayer.forward`):**
    - If `q_out.ndim == 3`: `q_out.squeeze(-1).transpose(0, 1)` -> `(batch_size, 8)`
    - Else if `q_out.ndim == 2` and `q_out.shape == (8, batch_size)`: `q_out.transpose(0, 1)` -> `(batch_size, 8)`
- **Fusion & Output Head:**
  - Concatenation: `torch.cat([classical_features, quantum_features], dim=1)` -> `(batch_size, 136)`
  - `self.fusion = nn.Sequential(Linear(136, 128), ReLU(), Dropout(0.2))`
  - `self.output_layer = nn.Linear(128, 22)`
- **Total Parameters:** `1,237,830`

---

## 4. Exact Feature Preprocessing & Descriptor Ordering

Extracted from Cells 193, 196, 197, 201, and 209:

1. **SMILES Canonicalization:** `Chem.MolToSmiles(mol, canonical=True)`
2. **Morgan Fingerprint (Indices `0..2047`):**
   - `AllChem.GetMorganFingerprintAsBitVect(mol, radius=2, nBits=2048)` (default `useChirality=False`, `useBondTypes=True`, `useFeatures=False`), converted via `DataStructs.ConvertToNumpyArray` into `np.float32` shape `(2048,)`.
3. **Eight RDKit Molecular Descriptors (Indices `2048..2055`, exact order):**
   1. `Descriptors.MolWt` (`MolWt`)
   2. `Descriptors.MolLogP` (`LogP`)
   3. `Descriptors.TPSA` (`TPSA`)
   4. `Descriptors.NumHDonors` (`HBD`)
   5. `Descriptors.NumHAcceptors` (`HBA`)
   6. `Descriptors.NumRotatableBonds` (`RotatableBonds`)
   7. `rdMolDescriptors.CalcNumRings` (`RingCount`)
   8. `rdMolDescriptors.CalcFractionCSP3` (`FractionCSP3`)
4. **CRITICAL VERIFIED PREPROCESSING DETAIL (Classical vs. Quantum Inputs):**
   - **`x_classical` (`2056` features, used by BOTH `ClassicalADMET` and `HybridQuantumADMET.classical_branch`):**
     `np.concatenate([fingerprints, descriptors], axis=1)` using the **raw (unscaled)** 8 RDKit descriptors appended after the 2048 Morgan fingerprint bits (`split_features_22tasks.npz` was saved in Cell 196 without applying `descriptor_standard_scaler.pkl`, and both Cell 201 and Cell 209 train on `split_features_22tasks.npz`).
   - **`x_quantum` (`8` features, used ONLY by `HybridQuantumADMET.quantum_branch`):**
     1. `desc_scaled = descriptor_standard_scaler.transform(descriptors)` (`StandardScaler`)
     2. `q_in = quantum_minmax_scaler.transform(desc_scaled)` (`MinMaxScaler(feature_range=(0, np.pi))`)
     3. `q_in = np.clip(q_in, 0, np.pi).astype(np.float32)`

---

## 5. Exact 22 ADMET Tasks, Ordering, and Output Processing

Verified identically across Cell 195 (`task_names`), Cell 205, Cell 220, and `best_classical_admet.pt["task_names"]`:

### Classification Tasks (Indices `0..12` — 13 Tasks)
- **Output Processing:** Raw logits during training (`binary_cross_entropy_with_logits`). At inference, apply `sigmoid(logit)` -> probability in `[0, 1]`; default binary threshold used in Cell 205 & Cell 220 is `probability >= 0.50`.

| Index | Task Identifier | Display Name (Notebook) |
| --- | --- | --- |
| `0` | `ames` | AMES Mutagenicity |
| `1` | `bbb_martins` | Blood-Brain Barrier Permeability |
| `2` | `bioavailability_ma` | Oral Bioavailability |
| `3` | `cyp2c9_substrate_carbonmangels` | CYP2C9 Substrate |
| `4` | `cyp2c9_veith` | CYP2C9 Inhibition |
| `5` | `cyp2d6_substrate_carbonmangels` | CYP2D6 Substrate |
| `6` | `cyp2d6_veith` | CYP2D6 Inhibition |
| `7` | `cyp3a4_substrate_carbonmangels` | CYP3A4 Substrate |
| `8` | `cyp3a4_veith` | CYP3A4 Inhibition |
| `9` | `dili` | Drug-Induced Liver Injury |
| `10` | `herg` | hERG Cardiotoxicity |
| `11` | `hia_hou` | Human Intestinal Absorption |
| `12` | `pgp_broccatelli` | P-glycoprotein Substrate |

### Regression Tasks (Indices `13..21` — 9 Tasks)
- **Output Processing:** Trained directly on raw TDC `Y` values with `mse_loss` (no target scaler was applied in the final Cells 193–220 pipeline, confirmed by Cell 205 MAE values such as `half_life_obach` MAE = `14.8604`, `ppbr_az` MAE = `12.6546`, `vdss_lombardo` MAE = `4.9432`). No inverse target scaling is required; raw outputs are already in TDC target scale.

| Index | Task Identifier | Display Name (Notebook) |
| --- | --- | --- |
| `13` | `caco2_wang` | Caco-2 Permeability |
| `14` | `clearance_hepatocyte_az` | Hepatocyte Clearance |
| `15` | `clearance_microsome_az` | Microsomal Clearance |
| `16` | `half_life_obach` | Drug Half-Life |
| `17` | `ld50_zhu` | Acute Toxicity (LD50) |
| `18` | `lipophilicity_astrazeneca` | Lipophilicity |
| `19` | `ppbr_az` | Plasma Protein Binding |
| `20` | `solubility_aqsoldb` | Aqueous Solubility |
| `21` | `vdss_lombardo` | Volume of Distribution (VDss) |

---

## 6. Checkpoint Format & Shape Verification (CPU, `weights_only=True`)

Both checkpoints are PyTorch zip archives whose pickle streams reference only `collections.OrderedDict`, `torch.FloatStorage`, and `torch._utils._rebuild_tensor_v2`. **Both loaded cleanly on CPU with `weights_only=True`** (zero unsafe pickle globals) and passed `load_state_dict(..., strict=True)` (`<All keys matched successfully>`).

### `best_classical_admet.pt`
- **Top-level keys:** `['epoch', 'model_state_dict', 'optimizer_state_dict', 'best_val_loss', 'task_names']`
- **Metadata:** `epoch = 20`, `best_val_loss = 209.51299682481744`, `len(task_names) = 22`
- **`model_state_dict` keys & shapes (8 tensors):**
  - `shared.0.weight`: `(512, 2056)` | `shared.0.bias`: `(512,)`
  - `shared.3.weight`: `(256, 512)` | `shared.3.bias`: `(256,)`
  - `shared.6.weight`: `(128, 256)` | `shared.6.bias`: `(128,)`
  - `output.weight`: `(22, 128)` | `output.bias`: `(22,)`

### `best_hybrid_admet.pt`
- **Top-level keys:** `['epoch', 'best_val_loss', 'model_state_dict', 'optimizer_state_dict', 'scheduler_state_dict']`
- **Metadata:** `epoch = 10`, `best_val_loss = 350.50821077998467`
- **`model_state_dict` keys & shapes (11 tensors):**
  - `classical_branch.0.weight`: `(512, 2056)` | `classical_branch.0.bias`: `(512,)`
  - `classical_branch.3.weight`: `(256, 512)` | `classical_branch.3.bias`: `(256,)`
  - `classical_branch.6.weight`: `(128, 256)` | `classical_branch.6.bias`: `(128,)`
  - `quantum_branch.quantum_layer.weights`: `(2, 8, 3)`
  - `fusion.0.weight`: `(128, 136)` | `fusion.0.bias`: `(128,)`
  - `output_layer.weight`: `(22, 128)` | `output_layer.bias`: `(22,)`

---

## 7. Scaler Verification

1. **`scalers/descriptor_standard_scaler.pkl`**
   - Type: `sklearn.preprocessing._data.StandardScaler`
   - `n_features_in_ = 8`, `n_samples_seen_ = 32183`
   - `mean_`: `[325.1519, 2.6315, 69.5922, 1.2790, 4.1917, 4.5377, 2.5998, 0.3778]` (matches `[MolWt, LogP, TPSA, HBD, HBA, RotatableBonds, RingCount, FractionCSP3]`)
   - `scale_`: `[145.7292, 2.3986, 49.3363, 1.5368, 2.7119, 3.9746, 2.6874, 0.2768]`
2. **`scalers/quantum_minmax_scaler.pkl`**
   - Type: `sklearn.preprocessing._data.MinMaxScaler`
   - `n_features_in_ = 8`, `n_samples_seen_ = 32183`, `feature_range = (0, 3.141592653589793)` (`[0, pi]`)

---

## 8. Missing Items, Path Differences & Compatibility Notes

1. **scikit-learn Version Skew on `.pkl` Scalers:** Both `.pkl` scalers were saved with `scikit-learn 1.6.1`, while the local environment runs `scikit-learn 1.9.0`, producing `InconsistentVersionWarning` during `joblib.load`. Extracting the verified numeric parameters (`mean_`, `scale_`, `min_`, `feature_range`) into pure NumPy/JSON or wrapping them cleanly prevents future pickle breakage while staying numerically identical.
2. **Artifact Registry Paths:** `models/artifact_registry.py` currently looks for scalers in `models/` rather than `scalers/`; this should be aligned when Phase 2 is implemented.
3. **Validation Results CSVs (For Phase 4, Not Required for Phase 2 Inference):** Standalone CSV outputs referenced in Cell 230 (`classical_vs_hybrid_metrics_22tasks.csv`, `classical_vs_hybrid_summary_22tasks.csv`, etc.) are not yet in the workspace, though macro and classical tables appear in notebook outputs.
4. **Optional Phase 4/6 Packages:** `plotly` is not yet installed in `Python312` (needed for Phase 4 charts, not Phase 2 inference).
5. **Regression Units Metadata:** The notebook notes that the 9 regression tasks have different TDC units/scales (not explicitly tabulated inside code), so Phase 3 unit labels should be carefully verified against official TDC ADMET definitions before display.

---

## 9. Final Verdict

### **READY FOR INFERENCE**

Both **`best_classical_admet.pt`** and **`best_hybrid_admet.pt`** are **READY FOR INFERENCE** for Phase 2:
- Both checkpoints load safely on CPU with `weights_only=True` and match the reconstructed `ClassicalADMET` (`1,220,246` params) and `HybridQuantumADMET` (`1,237,830` params) architectures under `strict=True` with zero missing or mismatched keys.
- All 2056 input features (2048-bit Morgan FP `radius=2` + 8 ordered RDKit descriptors), both 8-feature scalers (`StandardScaler` -> `MinMaxScaler(0, pi)` for the quantum branch, raw descriptors for the classical branch), and the exact 22 ADMET task names/ordering (`0..12` classification logits, `13..21` regression outputs) are 100% verified from the notebook and checkpoint metadata.
