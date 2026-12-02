"""Model Comparison page for Q-DruGenius."""

import matplotlib.pyplot as plt
import pandas as pd
import streamlit as st

from config.settings import PROJECT_STATS
from models.model_interface import get_model_architecture_summary
from utils.analytics import get_verified_validation_metrics
from utils.ui_helpers import render_info_card, render_page_header


def _build_architecture_chart():
    """Create a clean bar chart comparing verified architectural parameters."""
    categories = ["ADMET Output Tasks", "Qubits Used", "Quantum Layers"]
    classical_vals = [PROJECT_STATS["admet_tasks"], 0, 0]
    hybrid_vals = [
        PROJECT_STATS["admet_tasks"],
        PROJECT_STATS["qubits"],
        PROJECT_STATS["quantum_layers"],
    ]

    x = range(len(categories))
    width = 0.34

    fig, ax = plt.subplots(figsize=(7.5, 3.6))
    bars1 = ax.bar(
        [i - width / 2 for i in x],
        classical_vals,
        width=width,
        label="Classical Model",
        color="#93c5fd",
        edgecolor="#1d4ed8",
    )
    bars2 = ax.bar(
        [i + width / 2 for i in x],
        hybrid_vals,
        width=width,
        label="Hybrid Quantum-Classical Model",
        color="#1d4ed8",
        edgecolor="#1e3a8a",
    )

    ax.set_xticks(list(x))
    ax.set_xticklabels(categories, fontsize=10)
    ax.set_ylabel("Count", fontsize=10)
    ax.set_title(
        "Model Architecture Configuration Comparison",
        fontsize=12,
        fontweight="bold",
        color="#1e3a8a",
    )
    ax.set_ylim(0, max(PROJECT_STATS["admet_tasks"] + 4, 10))
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    ax.legend(frameon=True)

    for bar in list(bars1) + list(bars2):
        height = bar.get_height()
        ax.annotate(
            f"{int(height)}",
            xy=(bar.get_x() + bar.get_width() / 2, height),
            xytext=(0, 3),
            textcoords="offset points",
            ha="center",
            va="bottom",
            fontsize=9,
            color="#0f172a",
        )

    fig.tight_layout()
    return fig


def render() -> None:
    """Render the Model Comparison page."""
    render_page_header(
        title="Model Comparison",
        subtitle="Verified architecture and benchmark validation comparison for Classical vs. Hybrid Quantum-Classical models.",
    )

    arch_summary = get_model_architecture_summary()
    col1, col2 = st.columns(2)

    with col1:
        classical = arch_summary["Classical Baseline Model"]
        render_info_card(
            "Classical Model Information",
            f"""
            <ul>
                <li><strong>Architecture:</strong> {classical['framework']}</li>
                <li><strong>Learning Paradigm:</strong> {classical['learning_paradigm']}</li>
                <li><strong>Quantum Circuit:</strong> {classical['quantum_circuit']}</li>
                <li><strong>Runtime Status:</strong> {classical['integration_status']}</li>
            </ul>
            """,
        )

    with col2:
        hybrid = arch_summary["Hybrid Quantum-Classical Model"]
        render_info_card(
            "Hybrid Quantum-Classical Model Information",
            f"""
            <ul>
                <li><strong>Architecture:</strong> {hybrid['framework']}</li>
                <li><strong>Learning Paradigm:</strong> {hybrid['learning_paradigm']}</li>
                <li><strong>Quantum Circuit:</strong> {hybrid['quantum_circuit']}</li>
                <li><strong>Runtime Status:</strong> {hybrid['integration_status']}</li>
            </ul>
            """,
        )

    st.subheader("Architecture Configuration Comparison")
    try:
        arch_fig = _build_architecture_chart()
        st.pyplot(arch_fig, width="stretch")
        plt.close(arch_fig)
    except Exception:
        st.error("Unable to render the architecture comparison chart.")

    st.markdown("---")
    st.subheader(
        "Verified Validation Performance Comparison",
        help=(
            "Side-by-side validation metrics comparing ClassicalADMET and simulated HybridQuantumADMET "
            "on 8,046 held-out validation molecules from Q-DruGenius_Development.ipynb."
        ),
    )
    st.caption(
        "Evaluated on 8,046 held-out validation molecules in Q-DruGenius_Development.ipynb "
        "(using PennyLane default.qubit simulation for the hybrid model; no quantum advantage claimed)."
    )

    metrics = get_verified_validation_metrics()
    m_col1, m_col2 = st.columns(2)
    with m_col1:
        st.markdown("**Classification Macro Metrics (13 Tasks, Threshold 0.50)**")
        st.dataframe(metrics["classification_macro"], width="stretch", hide_index=True)
    with m_col2:
        st.markdown("**Regression Macro Metrics (9 Tasks, Original TDC Scale)**")
        st.dataframe(metrics["regression_macro"], width="stretch", hide_index=True)

    st.markdown("**Task-Wise Win/Loss Summary Across 22 Endpoints**")
    st.dataframe(metrics["win_counts"], width="stretch", hide_index=True)
