"""Prediction History and Record Management page for Q-DruGenius (Phase 5)."""

import re
import pandas as pd
import streamlit as st

from utils.chemistry import validate_smiles
from utils.history_manager import (
    HistoryManagerError,
    delete_record,
    get_record,
    list_records,
)
from utils.report_generator import ReportGenerationError, generate_single_molecule_pdf
from utils.ui_helpers import render_info_card, render_page_header


def _safe_filename_slug(name: str) -> str:
    cleaned = re.sub(r"[^A-Za-z0-9_-]+", "_", (name or "").strip()).strip("_")
    return cleaned or "record"


def render() -> None:
    """Render the Prediction History page."""
    render_page_header(
        title="Prediction History",
        subtitle=(
            "Search, inspect, export PDF reports, and manage saved single-molecule ADMET predictions."
        ),
    )

    render_info_card(
        "Local Storage Notice",
        """
        <p>
            Saved prediction records are stored locally in a SQLite database on this machine and
            belong strictly to this local application installation. No cloud synchronization,
            personal accounts, or multi-user access control are provided.
        </p>
        """,
    )

    db_path = st.session_state.get("_history_db_path")
    search_query = st.text_input(
        "Search History by Molecule Name or SMILES",
        value="",
        placeholder="e.g., Aspirin or CC(=O)O",
    )

    try:
        records = list_records(search_query=search_query, db_path=db_path)
    except HistoryManagerError as exc:
        st.error(str(exc))
        return

    if not records:
        if search_query.strip():
            st.info(f"No saved prediction records matched '{search_query.strip()}'.")
        else:
            st.info(
                "No prediction records saved yet. Run a successful prediction on the "
                "ADMET Prediction page to automatically save a record here."
            )
        return

    table_rows = [
        {
            "Record ID": r.record_id,
            "Molecule Name": r.molecule_name or "Not provided",
            "SMILES": r.smiles,
            "Date": r.date_str,
            "Time": r.time_str,
            "Integrity": "Corrupted" if r.is_corrupted else "OK",
        }
        for r in records
    ]
    st.subheader(f"Saved Prediction Records ({len(records)})")
    st.dataframe(pd.DataFrame(table_rows), width="stretch", hide_index=True)

    st.markdown("---")
    st.subheader("Inspect, Export PDF, or Delete a Record")

    option_labels = {
        r.record_id: (
            f"{r.record_id} | {r.molecule_name or 'Unnamed'} | "
            f"{r.smiles[:32]}{'...' if len(r.smiles) > 32 else ''} | {r.created_at}"
        )
        for r in records
    }
    record_ids = [r.record_id for r in records]
    selected_id = st.selectbox(
        "Select a Saved Record",
        options=record_ids,
        format_func=lambda rid: option_labels.get(rid, rid),
    )

    action_col1, action_col2 = st.columns([1, 1])
    with action_col1:
        if st.button("Delete Selected Record", width="stretch"):
            st.session_state["confirm_delete_record_id"] = selected_id

    if st.session_state.get("confirm_delete_record_id") == selected_id:
        st.warning(
            f"Are you sure you want to permanently delete record `{selected_id}` from local SQLite history?"
        )
        confirm_c1, confirm_c2 = st.columns(2)
        with confirm_c1:
            if st.button("Confirm Delete", type="primary", width="stretch"):
                try:
                    deleted = delete_record(selected_id, db_path=db_path)
                    st.session_state.pop("confirm_delete_record_id", None)
                    if deleted:
                        st.success(f"Deleted record `{selected_id}`.")
                        st.rerun()
                    else:
                        st.warning(f"Record `{selected_id}` was already removed.")
                except HistoryManagerError as exc:
                    st.error(str(exc))
        with confirm_c2:
            if st.button("Cancel", width="stretch"):
                st.session_state.pop("confirm_delete_record_id", None)
                st.rerun()

    try:
        detail = get_record(selected_id, db_path=db_path)
    except HistoryManagerError as exc:
        st.error(str(exc))
        return

    validation = validate_smiles(
        detail.canonical_smiles or detail.input_smiles,
        molecule_name=detail.molecule_name,
        generate_image=True,
    )
    bundle = detail.to_prediction_bundle()

    meta_col, img_col = st.columns([1.4, 1])
    with meta_col:
        meta_rows = [
            {"Field": "Record ID", "Value": detail.record_id},
            {"Field": "Molecule Name", "Value": detail.molecule_name or "Not provided"},
            {"Field": "Input SMILES", "Value": detail.input_smiles},
            {"Field": "Canonical SMILES", "Value": detail.canonical_smiles},
            {"Field": "Prediction Date & Time", "Value": detail.created_at},
        ]
        st.dataframe(pd.DataFrame(meta_rows), width="stretch", hide_index=True)

    with img_col:
        if validation.is_valid and validation.svg:
            st.markdown(
                f'<div class="qdg-card" style="text-align:center;">{validation.svg}</div>',
                unsafe_allow_html=True,
            )
        elif validation.is_valid and validation.image is not None:
            st.image(validation.image, caption="RDKit 2D Structure")
        else:
            st.info("2D structure preview unavailable for this saved record.")

    st.markdown("#### Classification Endpoints (13 Tasks)")
    cls_df = pd.DataFrame(detail.classification_results)[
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

    st.markdown("#### Regression Endpoints (9 Tasks)")
    reg_df = pd.DataFrame(detail.regression_results)[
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

    st.markdown("#### Export PDF Report for Saved Record")
    if not validation.is_valid:
        st.warning(
            "Cannot generate a PDF report because the stored SMILES structure could not be validated by RDKit."
        )
    else:
        try:
            pdf_bytes = generate_single_molecule_pdf(
                validation=validation,
                prediction=bundle,
                molecule_name=detail.molecule_name,
            )
            slug = _safe_filename_slug(detail.molecule_name or detail.record_id)
            st.download_button(
                label="Download PDF Report for Saved Record",
                data=pdf_bytes,
                file_name=f"QDruGenius_{slug}_ADMET_Report.pdf",
                mime="application/pdf",
                type="primary",
            )
        except ReportGenerationError as exc:
            st.error(str(exc))

    st.markdown(
        """
        <div class="qdg-disclaimer">
            <strong>Scientific Responsibility Notice:</strong> Q-DruGenius is a computational
            research-support tool, not a medical diagnostic or clinical decision system.
            Saved predictions require experimental validation and must not be used to claim
            that a molecule is safe or suitable for human use.
        </div>
        """,
        unsafe_allow_html=True,
    )
