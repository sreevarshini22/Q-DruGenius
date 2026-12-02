"""RDKit chemistry helper functions for Phase 1 molecule validation and visualization."""

from dataclasses import dataclass, field
from typing import Dict, List, Optional


@dataclass
class MoleculeValidationResult:
    """Structured result from SMILES validation and RDKit molecular inspection."""

    is_valid: bool
    molecule_name: str = ""
    raw_smiles: str = ""
    canonical_smiles: Optional[str] = None
    isomeric_smiles: Optional[str] = None
    inchi_key: Optional[str] = None
    formula: Optional[str] = None
    molecular_weight: Optional[float] = None
    exact_mass: Optional[float] = None
    heavy_atom_count: Optional[int] = None
    total_atom_count: Optional[int] = None
    bond_count: Optional[int] = None
    ring_count: Optional[int] = None
    aromatic_ring_count: Optional[int] = None
    formal_charge: Optional[int] = None
    logp: Optional[float] = None
    tpsa: Optional[float] = None
    hbd: Optional[int] = None
    hba: Optional[int] = None
    rotatable_bonds: Optional[int] = None
    qed: Optional[float] = None
    fragment_count: int = 1
    warnings: List[str] = field(default_factory=list)
    rdkit_available: bool = True
    error_message: Optional[str] = None
    image: object = None
    svg: Optional[str] = None


def _diagnose_invalid_smiles(smiles: str, chem_module) -> str:
    """Return a clear, user-friendly explanation when RDKit fails to parse a SMILES string."""
    try:
        unsanitized = chem_module.MolFromSmiles(smiles, sanitize=False)
        if unsanitized is not None:
            problems = chem_module.DetectChemistryProblems(unsanitized)
            if problems:
                reasons = "; ".join(p.Message() for p in problems[:3])
                return f"Invalid chemical structure in SMILES: {reasons}."
    except Exception:
        pass
    return (
        "Invalid SMILES string. Please check atom symbols, ring closure digits, "
        "bond notation, and matching parentheses."
    )


def validate_smiles(
    smiles: str,
    molecule_name: str = "",
    generate_image: bool = True,
) -> MoleculeValidationResult:
    """Validate a SMILES string using RDKit and compute basic molecular properties.

    This function performs genuine RDKit parsing, 2D structure rendering, and
    standard physicochemical descriptor calculation. It does not guess or compute
    model-specific training feature vectors without the exact training preprocessing config.
    """
    cleaned = (smiles or "").strip()
    clean_name = (molecule_name or "").strip()

    if not cleaned:
        return MoleculeValidationResult(
            is_valid=False,
            molecule_name=clean_name,
            raw_smiles="",
            error_message="Please enter a SMILES string before validating.",
        )

    if any(ch.isspace() for ch in cleaned):
        return MoleculeValidationResult(
            is_valid=False,
            molecule_name=clean_name,
            raw_smiles=cleaned,
            error_message=(
                "SMILES strings cannot contain spaces or whitespace inside the notation. "
                "Please enter only the molecular SMILES string."
            ),
        )

    try:
        from rdkit import Chem
        from rdkit.Chem import Descriptors, Draw, QED, rdMolDescriptors
    except ImportError:
        return MoleculeValidationResult(
            is_valid=False,
            molecule_name=clean_name,
            raw_smiles=cleaned,
            rdkit_available=False,
            error_message=(
                "RDKit is not installed in the active Python environment. "
                "Install dependencies from requirements.txt to enable SMILES validation and 2D visualization."
            ),
        )

    try:
        mol = Chem.MolFromSmiles(cleaned)
    except Exception as exc:
        return MoleculeValidationResult(
            is_valid=False,
            molecule_name=clean_name,
            raw_smiles=cleaned,
            error_message=f"RDKit raised an error while parsing SMILES: {exc}",
        )

    if mol is None:
        return MoleculeValidationResult(
            is_valid=False,
            molecule_name=clean_name,
            raw_smiles=cleaned,
            error_message=_diagnose_invalid_smiles(cleaned, Chem),
        )

    if mol.GetNumAtoms() == 0:
        return MoleculeValidationResult(
            is_valid=False,
            molecule_name=clean_name,
            raw_smiles=cleaned,
            error_message="Parsed molecule contains zero atoms. Please provide a valid chemical structure.",
        )

    warnings: List[str] = []
    fragments = Chem.GetMolFrags(mol)
    fragment_count = len(fragments)
    if fragment_count > 1:
        warnings.append(
            f"Input contains {fragment_count} disconnected fragments (e.g., salt or mixture). "
            "Verify whether your trained model expects salt-stripped single molecules."
        )

    canonical_smiles = Chem.MolToSmiles(mol, isomericSmiles=False)
    isomeric_smiles = Chem.MolToSmiles(mol, isomericSmiles=True)

    try:
        inchi_key = Chem.MolToInchiKey(mol)
    except Exception:
        inchi_key = None

    mol_with_h = Chem.AddHs(mol)
    formula = rdMolDescriptors.CalcMolFormula(mol)
    mol_weight = round(float(Descriptors.MolWt(mol)), 3)
    exact_mass = round(float(Descriptors.ExactMolWt(mol)), 4)
    heavy_atom_count = int(mol.GetNumHeavyAtoms())
    total_atom_count = int(mol_with_h.GetNumAtoms())
    bond_count = int(mol.GetNumBonds())
    ring_count = int(rdMolDescriptors.CalcNumRings(mol))
    aromatic_ring_count = int(rdMolDescriptors.CalcNumAromaticRings(mol))
    formal_charge = int(Chem.GetFormalCharge(mol))
    logp = round(float(Descriptors.MolLogP(mol)), 3)
    tpsa = round(float(rdMolDescriptors.CalcTPSA(mol)), 2)
    hbd = int(rdMolDescriptors.CalcNumHBD(mol))
    hba = int(rdMolDescriptors.CalcNumHBA(mol))
    rotatable_bonds = int(rdMolDescriptors.CalcNumRotatableBonds(mol))
    qed_score = round(float(QED.qed(mol)), 3)

    mol_image = None
    mol_svg = None
    if generate_image:
        try:
            mol_image = Draw.MolToImage(mol, size=(420, 300))
        except Exception:
            mol_image = None
        try:
            from rdkit.Chem.Draw import rdMolDraw2D

            drawer = rdMolDraw2D.MolDraw2DSVG(420, 300)
            drawer.DrawMolecule(mol)
            drawer.FinishDrawing()
            mol_svg = drawer.GetDrawingText()
        except Exception:
            mol_svg = None

    return MoleculeValidationResult(
        is_valid=True,
        molecule_name=clean_name,
        raw_smiles=cleaned,
        canonical_smiles=canonical_smiles,
        isomeric_smiles=isomeric_smiles,
        inchi_key=inchi_key,
        formula=formula,
        molecular_weight=mol_weight,
        exact_mass=exact_mass,
        heavy_atom_count=heavy_atom_count,
        total_atom_count=total_atom_count,
        bond_count=bond_count,
        ring_count=ring_count,
        aromatic_ring_count=aromatic_ring_count,
        formal_charge=formal_charge,
        logp=logp,
        tpsa=tpsa,
        hbd=hbd,
        hba=hba,
        rotatable_bonds=rotatable_bonds,
        qed=qed_score,
        fragment_count=fragment_count,
        warnings=warnings,
        rdkit_available=True,
        image=mol_image,
        svg=mol_svg,
    )


def compute_training_features(smiles: str) -> Dict[str, object]:
    """Placeholder hook for exact training descriptor & Morgan fingerprint extraction.

    Do NOT guess descriptor lists or Morgan fingerprint parameters (radius, nBits,
    chirality, normalization). Returns an explicit status until the exact training
    preprocessing configuration and scaler are added to the project.
    """
    _ = smiles
    return {
        "ready": False,
        "error": (
            "Exact training preprocessing configuration (RDKit descriptor list, "
            "Morgan fingerprint radius/bits, and feature scaler) is not yet present "
            "in the workspace. Add those artifacts to enable Phase 2 inference."
        ),
    }
