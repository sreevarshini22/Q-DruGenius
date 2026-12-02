"""Single Molecule ADMET Prediction page (Phase 1 Validation + Phase 2 Real Inference)."""

import re
import pandas as pd
import streamlit as st

from config.settings import EXAMPLE_SMILES, PROJECT_STATS
from models.artifact_registry import inspect_required_artifacts
from utils.chemistry import validate_smiles
from utils.history_manager import HistoryManagerError, save_prediction_record
from utils.prediction import predict_admet
from utils.report_generator import ReportGenerationError, generate_single_molecule_pdf
from utils.ui_helpers import render_page_header


def _safe_filename_slug(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", (name or "").strip()).strip("_")
    return cleaned or "molecule"


def render() -> None:
    """Render the Single Molecule ADMET Prediction page."""
    render_page_header(
        title="Single Molecule ADMET Prediction",
        subtitle=(
            "Validate molecular SMILES with RDKit, inspect 2D geometry, and run real "
            "22-endpoint inference with trained Classical and Hybrid Quantum-Classical models."
        ),
    )

    st.subheader("1. Molecule Input")
    input_col1, input_col2 = st.columns([2, 1])

    with input_col2:
        sample_choice = st.selectbox(
            "Load Example Molecule",
            options=["-- Custom Input --"] + list(EXAMPLE_SMILES.keys()),
            index=0,
        )

    default_smiles = EXAMPLE_SMILES.get(sample_choice, "")
    default_name = "" if sample_choice == "-- Custom Input --" else sample_choice

    with input_col1:
        molecule_name = st.text_input(
            "Molecule Name or Identifier (optional)",
            value=default_name,
            placeholder="e.g., Aspirin or CHEMBL25",
            help="Optional label included in Prediction History and PDF reports.",
        )

    smiles_input = st.text_input(
        "Molecular SMILES String",
        value=default_smiles,
        placeholder="e.g., CC(=O)OC1=CC=CC=C1C(=O)O",
        help=(
            "Enter a valid SMILES notation without spaces (e.g., CCO for ethanol). "
            "RDKit validates atom valence, rings, and aromaticity before running models."
        ),
    )

    btn_col1, btn_col2 = st.columns([1, 1])
    with btn_col1:
        predict_clicked = st.button(
            "Predict ADMET",
            type="primary",
            width="stretch",
            help="Run both trained Classical and Hybrid Quantum-Classical models across all 22 ADMET endpoints.",
        )
    with btn_col2:
        validate_only_clicked = st.button(
            "Validate Structure Only",
            width="stretch",
            help="Validate SMILES and display 2D structure and RDKit descriptors without running ADMET inference.",
        )

    input_signature = f"{smiles_input.strip()}::{molecule_name.strip()}"

    if predict_clicked or validate_only_clicked:
        validation = validate_smiles(
            smiles_input, molecule_name=molecule_name, generate_image=True
        )

        if not validation.is_valid:
            st.session_state.pop("single_prediction_state", None)
            st.error(validation.error_message or "Invalid molecule input.")
            return

        pred_bundle = None
        pdf_bytes = None
        pdf_error = None
        saved_record_id = None
        history_warning = None

        if predict_clicked:
            with st.spinner("Running CPU inference for Classical and Hybrid models..."):
                pred_bundle = predict_admet(validation.canonical_smiles or smiles_input)

            if pred_bundle.success:
                try:
                    history_db = st.session_state.get("_history_db_path")
                    saved_record_id = save_prediction_record(
                        prediction=pred_bundle,
                        input_smiles=smiles_input,
                        molecule_name=molecule_name,
                        db_path=history_db,
                    )
                except HistoryManagerError as exc:
                    history_warning = str(exc)

                try:
                    pdf_bytes = generate_single_molecule_pdf(
                        validation=validation,
                        prediction=pred_bundle,
                        molecule_name=molecule_name,
                    )
                except ReportGenerationError as exc:
                    pdf_error = str(exc)

            st.session_state["single_prediction_state"] = {
                "signature": input_signature,
                "validation": validation,
                "pred_bundle": pred_bundle,
                "pdf_bytes": pdf_bytes,
                "pdf_error": pdf_error,
                "saved_record_id": saved_record_id,
                "history_warning": history_warning,
                "molecule_name": molecule_name,
            }
        else:
            st.session_state["single_prediction_state"] = {
                "signature": input_signature,
                "validation": validation,
                "pred_bundle": None,
                "pdf_bytes": None,
                "pdf_error": None,
                "saved_record_id": None,
                "history_warning": None,
                "molecule_name": molecule_name,
            }

    saved_state = st.session_state.get("single_prediction_state")
    if saved_state and saved_state.get("signature") == input_signature:
        validation = saved_state["validation"]
        pred_bundle = saved_state["pred_bundle"]
        pdf_bytes = saved_state["pdf_bytes"]
        pdf_error = saved_state["pdf_error"]
        saved_record_id = saved_state.get("saved_record_id")
        history_warning = saved_state.get("history_warning")

        st.success("Valid molecule parsed and sanitized with RDKit.")
        for warning_msg in validation.warnings:
            st.warning(warning_msg)

        st.markdown("---")
        st.subheader("2. 2D Molecular Structure & Basic Information")

        vis_col, info_col = st.columns([1, 1.35])
        with vis_col:
            caption_name = (
                validation.molecule_name
                or validation.canonical_smiles
                or "Validated Molecule"
            )
            if validation.svg:
                st.markdown(
                    f'<div class="qdg-card" style="text-align:center;">{validation.svg}</div>',
                    unsafe_allow_html=True,
                )
                st.caption(f"2D Structure (RDKit SVG): {caption_name}")
            elif validation.image is not None:
                st.image(validation.image, caption=f"2D Structure (RDKit): {caption_name}")
            else:
                st.info("2D structure rendering is unavailable in the current environment.")

        with info_col:
            identity_rows = [
                {"Property": "Identifier", "Value": str(validation.molecule_name or "Not specified")},
                {"Property": "Canonical SMILES", "Value": str(validation.canonical_smiles)},
                {"Property": "Isomeric SMILES", "Value": str(validation.isomeric_smiles)},
                {"Property": "InChIKey", "Value": str(validation.inchi_key or "Unavailable")},
                {"Property": "Molecular Formula", "Value": str(validation.formula)},
                {"Property": "Molecular Weight (g/mol)", "Value": f"{validation.molecular_weight}"},
                {"Property": "Exact Mass (Da)", "Value": f"{validation.exact_mass}"},
                {"Property": "Formal Charge", "Value": f"{validation.formal_charge}"},
            ]
            st.dataframe(pd.DataFrame(identity_rows), width="stretch", hide_index=True)

        st.subheader("3. RDKit Structural & Physicochemical Summary")
        st.caption(
            "Computed directly by RDKit from the validated structure (not ML model predictions)."
        )

        m1, m2, m3, m4 = st.columns(4)
        m1.metric("MolWt (g/mol)", validation.molecular_weight)
        m2.metric("cLogP (RDKit)", validation.logp)
        m3.metric("TPSA (A^2)", validation.tpsa)
        m4.metric("QED (RDKit)", validation.qed)

        phys_rows = [
            {"Descriptor": "Heavy Atom Count", "Value": validation.heavy_atom_count},
            {"Descriptor": "Total Atom Count (with H)", "Value": validation.total_atom_count},
            {"Descriptor": "Bond Count", "Value": validation.bond_count},
            {"Descriptor": "Ring Count", "Value": validation.ring_count},
            {"Descriptor": "Aromatic Ring Count", "Value": validation.aromatic_ring_count},
            {"Descriptor": "H-Bond Donors (HBD)", "Value": validation.hbd},
            {"Descriptor": "H-Bond Acceptors (HBA)", "Value": validation.hba},
            {"Descriptor": "Rotatable Bonds", "Value": validation.rotatable_bonds},
        ]
        st.dataframe(pd.DataFrame(phys_rows), width="stretch", hide_index=True)

        if pred_bundle is not None:
            st.markdown("---")
            st.subheader(
                f"4. ADMET Predictions — {PROJECT_STATS['admet_tasks']} Endpoints "
                "(Classical vs. Hybrid Quantum-Classical)"
            )

            if not pred_bundle.success:
                st.error(
                    pred_bundle.error_message
                    or "Unable to complete ADMET prediction for this molecule."
                )
            else:
                st.caption(
                    f"Exact training inputs prepared: Classical `{pred_bundle.x_classical_shape}` "
                    f"(2048 Morgan FP bits + 8 RDKit descriptors), Quantum `{pred_bundle.x_quantum_shape}` "
                    "(StandardScaler + MinMaxScaler [0, pi])."
                )
                if saved_record_id:
                    st.caption(
                        f"Saved once to local Prediction History (`Record ID: {saved_record_id}`)."
                    )
                elif history_warning:
                    st.warning(history_warning)

                if pred_bundle.warnings:
                    with st.expander("Model & Scaler Compatibility Notes"):
                        for note in pred_bundle.warnings:
                            st.info(note)

                st.markdown(
                    "#### Classification Endpoints (13 Tasks)",
                    help=(
                        "Raw logits from the 13 binary classification heads are passed through sigmoid(logit). "
                        "Predictions >= 0.50 are labeled Positive (1); < 0.50 are labeled Negative (0). "
                        "Probabilities are uncalibrated model scores, not clinical certainty."
                    ),
                )
                st.caption(
                    "Binary classification outputs apply sigmoid to raw model logits with default threshold 0.50. "
                    "Displayed probabilities are raw model outputs, not calibrated clinical certainty."
                )
                cls_df = pd.DataFrame(pred_bundle.classification_results)[
                    [
                        "Index",
                        "Endpoint",
                        "ADMET Pillar",
                        "Classical Prediction",
                        "Classical Probability",
                        "Hybrid Prediction",
                        "Hybrid Probability",
                    ]
                ]
                st.dataframe(cls_df, width="stretch", hide_index=True)

                st.markdown(
                    "#### Regression Endpoints (9 Tasks)",
                    help=(
                        "Continuous property estimates predicted directly in the original unscaled "
                        "Therapeutics Data Commons (TDC) benchmark target scale."
                    ),
                )
                st.caption(
                    "Regression predictions are reported directly in the original unscaled TDC benchmark target scale."
                )
                reg_df = pd.DataFrame(pred_bundle.regression_results)[
                    [
                        "Index",
                        "Endpoint",
                        "ADMET Pillar",
                        "Classical Prediction",
                        "Hybrid Prediction",
                        "Unit / Scale",
                    ]
                ]
                st.dataframe(reg_df, width="stretch", hide_index=True)

                st.subheader("5. Export Scientific PDF Report")
                if pdf_error:
                    st.error(pdf_error)
                elif pdf_bytes:
                    slug = _safe_filename_slug(saved_state.get("molecule_name") or validation.formula or "molecule")
                    st.download_button(
                        label="Download PDF Report",
                        data=pdf_bytes,
                        file_name=f"QDruGenius_{slug}_ADMET_Report.pdf",
                        mime="application/pdf",
                        type="primary",
                    )

    st.markdown("---")
    with st.expander("Model & Preprocessing Artifact Status"):
        artifact_checks = inspect_required_artifacts()
        artifact_df = pd.DataFrame(
            [
                {
                    "Required Artifact": item.name,
                    "Status": "Found" if item.is_present else "Missing",
                    "Location": ", ".join(item.detected_files) if item.detected_files else item.expected_location,
                    "Purpose": item.purpose,
                }
                for item in artifact_checks
            ]
        )
        st.dataframe(artifact_df, width="stretch", hide_index=True)

    st.markdown(
        """
        <div class="qdg-disclaimer">
            <strong>Scientific Responsibility Notice:</strong> Q-DruGenius is a computational
            research-support tool, not a medical diagnostic or clinical decision system.
            Predicted ADMET values require experimental laboratory validation and must not
            be used to claim that a molecule is safe or suitable for human use.
        </div>
        """,
        unsafe_allow_html=True,
    )
