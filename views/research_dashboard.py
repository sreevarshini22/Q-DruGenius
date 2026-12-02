"""Research Dashboard and Prediction Analytics page for Q-DruGenius (Phase 6)."""

from datetime import date
import altair as alt
import pandas as pd
import streamlit as st

from utils.analytics import (
    build_dashboard_datasets,
    filter_history_records,
    get_verified_validation_metrics,
    load_all_valid_history_details,
)
from utils.history_manager import HistoryManagerError
from utils.ui_helpers import render_info_card, render_page_header, render_stat_card

MODEL_COLOR_SCALE = alt.Scale(
    domain=["Classical", "Hybrid"],
    range=["#1D4ED8", "#0891B2"],
)


def _render_validation_performance_section() -> None:
    """Display verified notebook validation metrics, clearly separated from predictions."""
    st.markdown("---")
    st.subheader("Verified Model Validation Performance (Benchmark Evaluation)")
    st.info(
        "Important Distinction: The metrics below are pre-computed benchmark validation results "
        "from Q-DruGenius_Development.ipynb (evaluated on 8,046 validation molecules with ground-truth "
        "TDC labels). Individual predictions for new molecules do NOT have ground-truth labels and "
        "cannot be used to calculate model accuracy."
    )

    val_data = get_verified_validation_metrics()
    cls_macro = val_data["classification_macro"]
    reg_macro = val_data["regression_macro"]
    reg_tasks = val_data["regression_taskwise"]
    win_counts = val_data["win_counts"]

    col_cls, col_reg = st.columns(2)
    with col_cls:
        st.markdown("#### Classification Macro Metrics (13 Tasks, Threshold 0.50)")
        st.dataframe(cls_macro, width="stretch", hide_index=True)

        cls_long = cls_macro.melt(
            id_vars=["Model"],
            value_vars=["Accuracy", "Precision", "Recall", "F1", "ROC_AUC"],
            var_name="Metric",
            value_name="Score",
        )
        cls_chart = (
            alt.Chart(cls_long)
            .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X("Metric:N", sort=["Accuracy", "Precision", "Recall", "F1", "ROC_AUC"]),
                y=alt.Y("Score:Q", scale=alt.Scale(domain=[0, 1.0])),
                color=alt.Color("Model:N", scale=MODEL_COLOR_SCALE),
                xOffset="Model:N",
                tooltip=["Model", "Metric", alt.Tooltip("Score:Q", format=".4f")],
            )
            .properties(height=280, title="Classification Validation Macro Comparison")
        )
        st.altair_chart(cls_chart, width="stretch")

    with col_reg:
        st.markdown("#### Regression Macro Metrics (9 Tasks, Original TDC Scale)")
        st.dataframe(reg_macro, width="stretch", hide_index=True)

        reg_long = reg_macro.melt(
            id_vars=["Model"],
            value_vars=["MAE", "RMSE", "R2"],
            var_name="Metric",
            value_name="Value",
        )
        reg_chart = (
            alt.Chart(reg_long)
            .mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
            .encode(
                x=alt.X("Metric:N", sort=["MAE", "RMSE", "R2"]),
                y=alt.Y("Value:Q"),
                color=alt.Color("Model:N", scale=MODEL_COLOR_SCALE),
                xOffset="Model:N",
                tooltip=["Model", "Metric", alt.Tooltip("Value:Q", format=".4f")],
            )
            .properties(height=280, title="Regression Validation Macro Comparison")
        )
        st.altair_chart(reg_chart, width="stretch")

    with st.expander("Task-Wise Validation Breakdown (9 Regression Tasks & Win/Loss Summary)"):
        st.markdown("**Observed Task-Wise Win/Loss Counts Across All 22 Tasks (Notebook STEP 19J/20A)**")
        st.dataframe(win_counts, width="stretch", hide_index=True)
        st.markdown("**Task-Wise Regression Validation Metrics (Original TDC Units)**")
        st.dataframe(reg_tasks, width="stretch", hide_index=True)

    render_info_card(
        "Why Classical and Hybrid Models Perform Differently Across Endpoints",
        """
        <ul>
            <li><strong>Task-Dependent Behavior:</strong> Neither architecture dominates every endpoint. On the validation split, the Hybrid model achieved higher macro Precision, Recall, F1, and ROC-AUC on classification and higher macro R<sup>2</sup> on regression, while the Classical model achieved slightly higher macro classification Accuracy and lower macro regression MAE/RMSE.</li>
            <li><strong>Dataset Sparsity &amp; Scales:</strong> The 22 TDC ADMET tasks vary widely in validation sample size (from 72 to 2,047 molecules), class balance, and numerical target scale.</li>
            <li><strong>Quantum Circuit Simulation Notice:</strong> The Hybrid model runs on PennyLane's <code>default.qubit</code> state-vector simulator (8 qubits, 2 layers), not physical quantum hardware. Observed differences do <strong>not</strong> establish or claim quantum hardware advantage.</li>
        </ul>
        """,
    )


def render() -> None:
    """Render the Research Dashboard and Prediction Analytics page."""
    render_page_header(
        title="Research Dashboard & Prediction Analytics",
        subtitle=(
            "Explore local prediction analytics, compare Classical vs. Hybrid outputs, "
            "and review verified validation performance metrics."
        ),
    )

    db_path = st.session_state.get("_history_db_path")
    try:
        all_details, corrupted_count = load_all_valid_history_details(db_path=db_path)
    except HistoryManagerError as exc:
        st.error(str(exc))
        all_details, corrupted_count = [], 0

    if corrupted_count > 0:
        st.warning(f"Skipped {corrupted_count} corrupted record(s) in local history.")

    # Filters (only meaningful if records exist, kept accessible cleanly)
    filtered_details = all_details
    if all_details:
        st.subheader("Filter Prediction Analytics")
        f_col1, f_col2, f_col3 = st.columns([2, 1, 1])

        all_dates = []
        for rec in all_details:
            d_str = (rec.created_at or "").split(" ", 1)[0]
            try:
                all_dates.append(date.fromisoformat(d_str))
            except ValueError:
                pass
        min_date = min(all_dates) if all_dates else date.today()
        max_date = max(all_dates) if all_dates else date.today()

        with f_col1:
            molecule_filter = st.text_input(
                "Filter by Molecule Name or SMILES",
                value="",
                placeholder="e.g., Aspirin or CC(=O)O",
            )
        with f_col2:
            start_date = st.date_input("From Date", value=min_date)
        with f_col3:
            end_date = st.date_input("To Date", value=max_date)

        if start_date > end_date:
            st.warning("'From Date' is after 'To Date'; adjusting filter bounds.")
            start_date, end_date = end_date, start_date

        filtered_details = filter_history_records(
            all_details,
            molecule_query=molecule_filter,
            start_date=start_date,
            end_date=end_date,
        )

    datasets = build_dashboard_datasets(filtered_details)
    summary = datasets["summary"]
    overview_df: pd.DataFrame = datasets["overview_df"]
    endpoints_df: pd.DataFrame = datasets["endpoints_df"]

    st.subheader("Dashboard Summary Statistics")
    s1, s2, s3, s4, s5 = st.columns(5)
    with s1:
        render_stat_card(
            value=str(summary["total_records"]),
            label="Prediction Records",
            subtext="Matching current filters",
        )
    with s2:
        render_stat_card(
            value=str(summary["unique_molecules"]),
            label="Unique Molecules",
            subtext="Distinct canonical SMILES",
        )
    with s3:
        render_stat_card(
            value=str(summary["successful_predictions"]),
            label="Successful Runs",
            subtext=f"{summary['successful_endpoint_outputs']} endpoint outputs",
        )
    with s4:
        render_stat_card(
            value=str(summary["classification_endpoints"]),
            label="Classification Tasks",
            subtext="Sigmoid probability (0.50)",
        )
    with s5:
        render_stat_card(
            value=str(summary["regression_endpoints"]),
            label="Regression Tasks",
            subtext="Unscaled TDC target scale",
        )

    if endpoints_df.empty:
        st.info(
            "No prediction records are currently available for the active filters. "
            "Run a successful prediction on the **ADMET Prediction** page to populate interactive "
            "molecule analytics below."
        )
    else:
        st.markdown("---")
        st.subheader("Interactive Prediction Analytics")

        cls_df = endpoints_df[endpoints_df["Task_Type"] == "Classification"].copy()
        reg_df = endpoints_df[endpoints_df["Task_Type"] == "Regression"].copy()

        # 1. Classical vs Hybrid Prediction Comparison (Classification Probabilities)
        st.markdown("#### 1. Classical vs. Hybrid Prediction Comparison (Classification Probabilities)")
        cls_mean_df = (
            cls_df.groupby("Endpoint", as_index=False)[["Classical_Value", "Hybrid_Value"]]
            .mean()
            .melt(
                id_vars=["Endpoint"],
                value_vars=["Classical_Value", "Hybrid_Value"],
                var_name="ModelKey",
                value_name="Probability",
            )
        )
        cls_mean_df["Model"] = cls_mean_df["ModelKey"].map(
            {"Classical_Value": "Classical", "Hybrid_Value": "Hybrid"}
        )
        cmp_chart = (
            alt.Chart(cls_mean_df)
            .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
            .encode(
                x=alt.X("Endpoint:N", sort=None, axis=alt.Axis(labelAngle=-35)),
                y=alt.Y("Probability:Q", scale=alt.Scale(domain=[0, 1.0]), title="Mean Predicted Probability"),
                color=alt.Color("Model:N", scale=MODEL_COLOR_SCALE),
                xOffset="Model:N",
                tooltip=["Endpoint", "Model", alt.Tooltip("Probability:Q", format=".4f")],
            )
            .properties(height=340)
        )
        st.altair_chart(cmp_chart, width="stretch")

        dist_c1, dist_c2 = st.columns(2)
        with dist_c1:
            st.markdown("#### 2. Classification Prediction Distribution")
            label_long = pd.concat(
                [
                    cls_df[["Classical_Label"]].rename(columns={"Classical_Label": "Label"}).assign(Model="Classical"),
                    cls_df[["Hybrid_Label"]].rename(columns={"Hybrid_Label": "Label"}).assign(Model="Hybrid"),
                ],
                ignore_index=True,
            )
            label_counts = (
                label_long.groupby(["Model", "Label"], as_index=False)
                .size()
                .rename(columns={"size": "Count"})
            )
            cls_dist_chart = (
                alt.Chart(label_counts)
                .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
                .encode(
                    x=alt.X("Label:N", title="Predicted Binary Class (Threshold 0.50)"),
                    y=alt.Y("Count:Q"),
                    color=alt.Color("Model:N", scale=MODEL_COLOR_SCALE),
                    xOffset="Model:N",
                    tooltip=["Model", "Label", "Count"],
                )
                .properties(height=280)
            )
            st.altair_chart(cls_dist_chart, width="stretch")

        with dist_c2:
            st.markdown("#### 3. Prediction History Over Time")
            timeline_df = (
                overview_df.groupby("Date", as_index=False)
                .size()
                .rename(columns={"size": "Predictions"})
            )
            time_chart = (
                alt.Chart(timeline_df)
                .mark_bar(color="#1D4ED8", cornerRadiusTopLeft=4, cornerRadiusTopRight=4)
                .encode(
                    x=alt.X("Date:N", sort="ascending", title="Prediction Date"),
                    y=alt.Y("Predictions:Q", title="Number of Saved Predictions"),
                    tooltip=["Date", "Predictions"],
                )
                .properties(height=280)
            )
            st.altair_chart(time_chart, width="stretch")

        st.markdown("#### 4. Regression Prediction Distribution (Original TDC Target Scale)")
        reg_long = reg_df.melt(
            id_vars=["Endpoint", "Display_Label"],
            value_vars=["Classical_Value", "Hybrid_Value"],
            var_name="ModelKey",
            value_name="Predicted_Value",
        )
        reg_long["Model"] = reg_long["ModelKey"].map(
            {"Classical_Value": "Classical", "Hybrid_Value": "Hybrid"}
        )
        reg_dist_chart = (
            alt.Chart(reg_long)
            .mark_circle(size=75, opacity=0.78)
            .encode(
                x=alt.X("Endpoint:N", axis=alt.Axis(labelAngle=-30)),
                y=alt.Y("Predicted_Value:Q", title="Predicted Value (TDC Target Scale)"),
                color=alt.Color("Model:N", scale=MODEL_COLOR_SCALE),
                tooltip=["Display_Label", "Endpoint", "Model", alt.Tooltip("Predicted_Value:Q", format=".4f")],
            )
            .properties(height=320)
        )
        st.altair_chart(reg_dist_chart, width="stretch")

        st.markdown("#### 5. Endpoint-Wise Comparison Across Saved Molecules")
        endpoint_names = endpoints_df.sort_values("Index")["Endpoint"].unique().tolist()
        selected_endpoint = st.selectbox("Select an ADMET Endpoint to Compare", options=endpoint_names)
        ep_subset = endpoints_df[endpoints_df["Endpoint"] == selected_endpoint].copy()
        ep_long = ep_subset.melt(
            id_vars=["Record_ID", "Display_Label", "Timestamp", "Task_Type", "Unit"],
            value_vars=["Classical_Value", "Hybrid_Value"],
            var_name="ModelKey",
            value_name="Value",
        )
        ep_long["Model"] = ep_long["ModelKey"].map(
            {"Classical_Value": "Classical", "Hybrid_Value": "Hybrid"}
        )
        ep_chart = (
            alt.Chart(ep_long)
            .mark_bar(cornerRadiusTopLeft=3, cornerRadiusTopRight=3)
            .encode(
                x=alt.X("Display_Label:N", title="Molecule", axis=alt.Axis(labelAngle=-25)),
                y=alt.Y("Value:Q", title=f"Predicted Value ({ep_subset['Unit'].iloc[0]})"),
                color=alt.Color("Model:N", scale=MODEL_COLOR_SCALE),
                xOffset="Model:N",
                tooltip=["Display_Label", "Record_ID", "Model", alt.Tooltip("Value:Q", format=".4f")],
            )
            .properties(height=300)
        )
        st.altair_chart(ep_chart, width="stretch")

        st.markdown("---")
        st.subheader("Inspect Saved Molecule Predictions")
        rec_labels = {
            r.record_id: f"{r.record_id} | {r.molecule_name or 'Unnamed'} | {r.canonical_smiles}"
            for r in filtered_details
        }
        chosen_rid = st.selectbox(
            "Select a Molecule Record from Filtered History",
            options=[r.record_id for r in filtered_details],
            format_func=lambda rid: rec_labels.get(rid, rid),
        )
        chosen_rec = next(r for r in filtered_details if r.record_id == chosen_rid)

        c_tab1, c_tab2 = st.columns(2)
        with c_tab1:
            st.markdown("**Classification Predictions (13 Tasks)**")
            st.dataframe(
                pd.DataFrame(chosen_rec.classification_results)[
                    ["Endpoint", "Classical Prediction", "Classical Probability", "Hybrid Prediction", "Hybrid Probability"]
                ],
                width="stretch",
                hide_index=True,
            )
        with c_tab2:
            st.markdown("**Regression Predictions (9 Tasks)**")
            st.dataframe(
                pd.DataFrame(chosen_rec.regression_results)[
                    ["Endpoint", "Classical Prediction", "Hybrid Prediction", "Unit / Scale"]
                ],
                width="stretch",
                hide_index=True,
            )

    _render_validation_performance_section()

    st.markdown("---")
    st.subheader("Download Dashboard Analytics Data (CSV)")
    dl1, dl2 = st.columns(2)
    with dl1:
        if not endpoints_df.empty:
            st.download_button(
                label="Download Filtered Prediction Analytics (CSV)",
                data=endpoints_df.to_csv(index=False).encode("utf-8"),
                file_name="qdrugenius_dashboard_predictions.csv",
                mime="text/csv",
                type="primary",
                width="stretch",
            )
        else:
            st.info("Prediction analytics CSV will be enabled once at least one prediction is saved.")
    with dl2:
        val_metrics = get_verified_validation_metrics()
        combined_val = pd.concat(
            [
                val_metrics["classification_macro"].assign(Task_Group="Classification Macro"),
                val_metrics["regression_macro"].assign(Task_Group="Regression Macro"),
            ],
            ignore_index=True,
        )
        st.download_button(
            label="Download Verified Validation Metrics (CSV)",
            data=combined_val.to_csv(index=False).encode("utf-8"),
            file_name="qdrugenius_verified_validation_metrics.csv",
            mime="text/csv",
            width="stretch",
        )

    st.markdown(
        """
        <div class="qdg-disclaimer">
            <strong>Scientific Responsibility Notice:</strong> Q-DruGenius is a computational
            research-support tool, not a medical diagnostic or clinical decision system.
            Computational predictions require experimental validation and must not be used to claim
            that any molecule is safe or suitable for human use.
        </div>
        """,
        unsafe_allow_html=True,
    )
