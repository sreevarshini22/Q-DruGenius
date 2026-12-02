"""Batch ADMET Prediction page for Q-DruGenius (Phase 3)."""

import pandas as pd
import streamlit as st

from config.settings import PROJECT_STATS
from utils.batch_prediction import (
    BatchPredictionResult,
    build_sample_batch_csv_bytes,
    parse_and_validate_batch_csv,
    run_batch_admet_prediction,
)
from utils.report_generator import ReportGenerationError, generate_batch_summary_pdf
from utils.ui_helpers import render_info_card, render_page_header, render_stat_card


def _render_summary(result: BatchPredictionResult) -> None:
    """Render the four batch summary cards."""
    st.subheader("Batch Processing Summary")
    c1, c2, c3, c4 = st.columns(4)
    with c1:
        render_stat_card(
            value=str(result.total_molecules),
            label="Total Molecules",
            subtext="Rows read from uploaded CSV",
        )
    with c2:
        render_stat_card(
            value=str(result.valid_molecules),
            label="Successfully Processed",
            subtext="Predicted across 22 endpoints",
        )
    with c3:
        render_stat_card(
            value=str(result.invalid_molecules),
            label="Invalid Molecules",
            subtext="Skipped individually without stopping batch",
        )
    with c4:
        render_stat_card(
            value=result.processing_status,
            label="Processing Status",
            subtext="CPU inference status",
        )


def render() -> None:
    """Render the Batch ADMET Prediction page."""
    render_page_header(
        title="Batch ADMET Prediction",
        subtitle=(
            "Upload a CSV file with a SMILES column to run 22-endpoint ADMET screening "
            "using both trained Classical and Hybrid Quantum-Classical models."
        ),
    )

    render_info_card(
        "CSV Upload Guidelines",
        """
        <ul>
            <li>The uploaded CSV file must contain a column named <code>SMILES</code> (case-sensitive).</li>
            <li>Optional identifier columns such as <code>Name</code> or <code>ID</code> are preserved automatically.</li>
            <li>Invalid SMILES rows are isolated and reported separately without halting valid molecules.</li>
            <li>Outputs cover all <strong>22 ADMET endpoints</strong> (13 classification + 9 regression) for both models.</li>
        </ul>
        """,
    )

    sample_col1, sample_col2 = st.columns([2, 1])
    with sample_col1:
        uploaded_file = st.file_uploader(
            "Upload CSV File (must include a `SMILES` column)",
            type=["csv"],
            help="Select a UTF-8 CSV file containing a `SMILES` column.",
        )
    with sample_col2:
        st.markdown("<div style='height: 1.75rem;'></div>", unsafe_allow_html=True)
        st.download_button(
            label="Download Sample Input CSV",
            data=build_sample_batch_csv_bytes(),
            file_name="qdrugenius_sample_batch.csv",
            mime="text/csv",
            width="stretch",
        )

    if uploaded_file is None:
        st.info("Upload a CSV file above to validate the `SMILES` column and start batch prediction.")
        return

    df, csv_error = parse_and_validate_batch_csv(uploaded_file)
    if csv_error is not None or df is None:
        st.error(csv_error or "Invalid CSV file.")
        return

    st.success(f"CSV validated: detected {len(df)} row(s) and required `SMILES` column.")

    with st.expander("Preview Uploaded CSV (First 10 Rows)"):
        st.dataframe(df.head(10).astype(str), width="stretch", hide_index=True)

    run_clicked = st.button("Run Batch ADMET Prediction", type="primary")

    file_signature = f"{uploaded_file.name}:{uploaded_file.size}:{len(df)}"
    if run_clicked:
        progress_bar = st.progress(0.0, text="Loading models and preparing batch...")
        status_placeholder = st.empty()

        def _update_progress(current: int, total: int, _smiles: str) -> None:
            fraction = min(max(current / max(total, 1), 0.0), 1.0)
            progress_bar.progress(
                fraction,
                text=f"Processing molecule {current} of {total}...",
            )
            status_placeholder.caption(f"Completed {current}/{total} molecule(s).")

        batch_result = run_batch_admet_prediction(df, progress_callback=_update_progress)
        progress_bar.empty()
        status_placeholder.empty()

        if not batch_result.success:
            st.error(batch_result.error_message or "Batch prediction could not be completed.")
            return

        st.session_state["batch_result_signature"] = file_signature
        st.session_state["batch_result_obj"] = batch_result

    cached_sig = st.session_state.get("batch_result_signature")
    cached_result = st.session_state.get("batch_result_obj")

    if cached_sig != file_signature or cached_result is None:
        return

    result: BatchPredictionResult = cached_result
    st.markdown("---")
    _render_summary(result)

    if result.warnings:
        with st.expander("Model & Scaler Compatibility Notes"):
            for note in result.warnings:
                st.info(note)

    if result.invalid_molecules > 0 and not result.invalid_df.empty:
        st.subheader("Invalid Molecules Report")
        st.warning(
            f"{result.invalid_molecules} row(s) could not be processed and contain empty prediction fields."
        )
        st.dataframe(result.invalid_df, width="stretch", hide_index=True)

    st.subheader(
        f"Batch Prediction Results — {PROJECT_STATS['admet_tasks']} ADMET Endpoints"
    )
    st.caption(
        "Classification endpoints report sigmoid probability (threshold 0.50, uncalibrated) and predicted class; "
        "regression endpoints are in the original unscaled TDC target scale."
    )

    tab_combined, tab_classical, tab_hybrid = st.tabs(
        [
            "Combined (Classical vs. Hybrid)",
            "Classical Model Predictions",
            "Hybrid Quantum-Classical Predictions",
        ]
    )

    with tab_combined:
        st.dataframe(result.combined_df, width="stretch", hide_index=True)
    with tab_classical:
        st.dataframe(result.classical_df, width="stretch", hide_index=True)
    with tab_hybrid:
        st.dataframe(result.hybrid_df, width="stretch", hide_index=True)

    st.subheader("Download Batch Prediction Results")
    dl_col1, dl_col2, dl_col3 = st.columns(3)
    with dl_col1:
        st.download_button(
            label="Download Classical Predictions (CSV)",
            data=result.classical_df.to_csv(index=False).encode("utf-8"),
            file_name="qdrugenius_classical_batch_predictions.csv",
            mime="text/csv",
            width="stretch",
        )
    with dl_col2:
        st.download_button(
            label="Download Hybrid Predictions (CSV)",
            data=result.hybrid_df.to_csv(index=False).encode("utf-8"),
            file_name="qdrugenius_hybrid_batch_predictions.csv",
            mime="text/csv",
            width="stretch",
        )
    with dl_col3:
        st.download_button(
            label="Download Combined Results (CSV)",
            data=result.combined_df.to_csv(index=False).encode("utf-8"),
            file_name="qdrugenius_combined_batch_predictions.csv",
            mime="text/csv",
            width="stretch",
        )

    st.markdown("#### Export Batch Summary PDF Report")
    try:
        batch_pdf_bytes = generate_batch_summary_pdf(
            batch_result=result,
            source_filename=uploaded_file.name,
        )
        st.download_button(
            label="Download Batch Summary PDF",
            data=batch_pdf_bytes,
            file_name="QDruGenius_Batch_Summary_Report.pdf",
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
            Batch ADMET predictions require experimental validation and must not be used
            to claim that any compound is safe or suitable for human use.
        </div>
        """,
        unsafe_allow_html=True,
    )
