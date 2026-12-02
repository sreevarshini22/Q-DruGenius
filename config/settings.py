"""Application configuration, project statistics, and verified 22 ADMET task definitions."""

from pathlib import Path
from typing import Dict, List

BASE_DIR = Path(__file__).resolve().parent.parent
ASSETS_DIR = BASE_DIR / "assets"
SAVED_MODELS_DIR = BASE_DIR / "models" / "saved_models"

# Support both models/scalers/ and scalers/ without modifying user-supplied directories
SCALER_SEARCH_DIRS = [
    BASE_DIR / "models" / "scalers",
    BASE_DIR / "scalers",
]

CLASSICAL_CHECKPOINT_PATH = SAVED_MODELS_DIR / "best_classical_admet.pt"
HYBRID_CHECKPOINT_PATH = SAVED_MODELS_DIR / "best_hybrid_admet.pt"

STANDARD_SCALER_FILENAME = "descriptor_standard_scaler.pkl"
QUANTUM_SCALER_FILENAME = "quantum_minmax_scaler.pkl"

APP_TITLE = "Q-DruGenius"
APP_SUBTITLE = "Quantum-Enhanced Multi-Task ADMET Prediction"
APP_FULL_TITLE = f"{APP_TITLE} – Quantum-Enhanced ADMET Prediction"

PROJECT_STATS = {
    "admet_tasks": 22,
    "classification_tasks": 13,
    "regression_tasks": 9,
    "qubits": 8,
    "quantum_layers": 2,
    "input_features": 2056,
}

PAGES = [
    "Home Dashboard",
    "ADMET Prediction",
    "Batch ADMET Prediction",
    "Prediction History",
    "Research Dashboard",
    "Model Comparison",
    "System Status",
    "About Project",
]

# Exact preprocessing configuration verified from Q-DruGenius_Development.ipynb (Cells 196-197)
MORGAN_RADIUS = 2
MORGAN_NBITS = 2048
TRAINING_DESCRIPTOR_NAMES = [
    "MolWt",
    "LogP",
    "TPSA",
    "HBD",
    "HBA",
    "RotatableBonds",
    "RingCount",
    "FractionCSP3",
]
CLASSIFICATION_THRESHOLD = 0.50

# Exact 22 ADMET task ordering verified from best_classical_admet.pt["task_names"]
# and Q-DruGenius_Development.ipynb (Cells 195, 205, 220).
# Indices 0..12: classification logits (sigmoid + 0.50 threshold).
# Indices 13..21: regression outputs in original TDC target scale (unscaled).
ADMET_ENDPOINTS: List[Dict[str, object]] = [
    {
        "id": 1,
        "index": 0,
        "task_id": "ames",
        "name": "AMES Mutagenicity",
        "category": "Toxicity",
        "task_type": "classification",
        "unit": "Binary (Sigmoid Prob.)",
    },
    {
        "id": 2,
        "index": 1,
        "task_id": "bbb_martins",
        "name": "Blood-Brain Barrier Permeability",
        "category": "Distribution",
        "task_type": "classification",
        "unit": "Binary (Sigmoid Prob.)",
    },
    {
        "id": 3,
        "index": 2,
        "task_id": "bioavailability_ma",
        "name": "Oral Bioavailability",
        "category": "Absorption",
        "task_type": "classification",
        "unit": "Binary (Sigmoid Prob.)",
    },
    {
        "id": 4,
        "index": 3,
        "task_id": "cyp2c9_substrate_carbonmangels",
        "name": "CYP2C9 Substrate",
        "category": "Metabolism",
        "task_type": "classification",
        "unit": "Binary (Sigmoid Prob.)",
    },
    {
        "id": 5,
        "index": 4,
        "task_id": "cyp2c9_veith",
        "name": "CYP2C9 Inhibition",
        "category": "Metabolism",
        "task_type": "classification",
        "unit": "Binary (Sigmoid Prob.)",
    },
    {
        "id": 6,
        "index": 5,
        "task_id": "cyp2d6_substrate_carbonmangels",
        "name": "CYP2D6 Substrate",
        "category": "Metabolism",
        "task_type": "classification",
        "unit": "Binary (Sigmoid Prob.)",
    },
    {
        "id": 7,
        "index": 6,
        "task_id": "cyp2d6_veith",
        "name": "CYP2D6 Inhibition",
        "category": "Metabolism",
        "task_type": "classification",
        "unit": "Binary (Sigmoid Prob.)",
    },
    {
        "id": 8,
        "index": 7,
        "task_id": "cyp3a4_substrate_carbonmangels",
        "name": "CYP3A4 Substrate",
        "category": "Metabolism",
        "task_type": "classification",
        "unit": "Binary (Sigmoid Prob.)",
    },
    {
        "id": 9,
        "index": 8,
        "task_id": "cyp3a4_veith",
        "name": "CYP3A4 Inhibition",
        "category": "Metabolism",
        "task_type": "classification",
        "unit": "Binary (Sigmoid Prob.)",
    },
    {
        "id": 10,
        "index": 9,
        "task_id": "dili",
        "name": "Drug-Induced Liver Injury",
        "category": "Toxicity",
        "task_type": "classification",
        "unit": "Binary (Sigmoid Prob.)",
    },
    {
        "id": 11,
        "index": 10,
        "task_id": "herg",
        "name": "hERG Cardiotoxicity",
        "category": "Toxicity",
        "task_type": "classification",
        "unit": "Binary (Sigmoid Prob.)",
    },
    {
        "id": 12,
        "index": 11,
        "task_id": "hia_hou",
        "name": "Human Intestinal Absorption",
        "category": "Absorption",
        "task_type": "classification",
        "unit": "Binary (Sigmoid Prob.)",
    },
    {
        "id": 13,
        "index": 12,
        "task_id": "pgp_broccatelli",
        "name": "P-glycoprotein Substrate",
        "category": "Absorption",
        "task_type": "classification",
        "unit": "Binary (Sigmoid Prob.)",
    },
    {
        "id": 14,
        "index": 13,
        "task_id": "caco2_wang",
        "name": "Caco-2 Permeability",
        "category": "Absorption",
        "task_type": "regression",
        "unit": "TDC Target Scale",
    },
    {
        "id": 15,
        "index": 14,
        "task_id": "clearance_hepatocyte_az",
        "name": "Hepatocyte Clearance",
        "category": "Excretion",
        "task_type": "regression",
        "unit": "TDC Target Scale",
    },
    {
        "id": 16,
        "index": 15,
        "task_id": "clearance_microsome_az",
        "name": "Microsomal Clearance",
        "category": "Excretion",
        "task_type": "regression",
        "unit": "TDC Target Scale",
    },
    {
        "id": 17,
        "index": 16,
        "task_id": "half_life_obach",
        "name": "Drug Half-Life",
        "category": "Excretion",
        "task_type": "regression",
        "unit": "TDC Target Scale",
    },
    {
        "id": 18,
        "index": 17,
        "task_id": "ld50_zhu",
        "name": "Acute Toxicity (LD50)",
        "category": "Toxicity",
        "task_type": "regression",
        "unit": "TDC Target Scale",
    },
    {
        "id": 19,
        "index": 18,
        "task_id": "lipophilicity_astrazeneca",
        "name": "Lipophilicity",
        "category": "Distribution",
        "task_type": "regression",
        "unit": "TDC Target Scale",
    },
    {
        "id": 20,
        "index": 19,
        "task_id": "ppbr_az",
        "name": "Plasma Protein Binding",
        "category": "Distribution",
        "task_type": "regression",
        "unit": "TDC Target Scale",
    },
    {
        "id": 21,
        "index": 20,
        "task_id": "solubility_aqsoldb",
        "name": "Aqueous Solubility",
        "category": "Absorption",
        "task_type": "regression",
        "unit": "TDC Target Scale",
    },
    {
        "id": 22,
        "index": 21,
        "task_id": "vdss_lombardo",
        "name": "Volume of Distribution (VDss)",
        "category": "Distribution",
        "task_type": "regression",
        "unit": "TDC Target Scale",
    },
]

EXAMPLE_SMILES = {
    "Aspirin": "CC(=O)OC1=CC=CC=C1C(=O)O",
    "Caffeine": "CN1C=NC2=C1C(=O)N(C(=O)N2C)C",
    "Paracetamol": "CC(=O)NC1=CC=C(O)C=C1",
    "Ibuprofen": "CC(C)CC1=CC=C(C=C1)C(C)C(=O)O",
}
