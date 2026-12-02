"""Home Dashboard page for Q-DruGenius."""

import pandas as pd
import streamlit as st

from config.settings import APP_SUBTITLE, APP_TITLE, PROJECT_STATS
from utils.health import get_system_health_status
from utils.ui_helpers import render_info_card, render_page_header, render_stat_card


def render() -> None:
    """Render the Home Dashboard page."""
    render_page_header(
        title=APP_TITLE,
        subtitle=APP_SUBTITLE,
    )

    st.subheader("Project Statistics")
    col1, col2, col3 = st.columns(3)
    with col1:
        render_stat_card(
            value=str(PROJECT_STATS["admet_tasks"]),
            label="ADMET Tasks",
            subtext="13 classification + 9 regression endpoints",
        )
    with col2:
        render_stat_card(
            value=str(PROJECT_STATS["qubits"]),
            label="Qubits",
            subtext="Simulated variational quantum circuit width",
        )
    with col3:
        render_stat_card(
            value=str(PROJECT_STATS["quantum_layers"]),
            label="Quantum Layers",
            subtext="Parameterized Rot + ring CNOT layers",
        )

    st.markdown("---")

    render_info_card(
        "Getting Started — Quick User Guide",
        """
        <ol>
            <li><strong>ADMET Prediction:</strong> Enter a molecular SMILES string (or select an example molecule) to validate chemical structure, inspect 2D geometry, compute all 22 Classical and Hybrid ADMET predictions, and download a PDF report.</li>
            <li><strong>Batch ADMET Prediction:</strong> Upload a UTF-8 CSV file containing a <code>SMILES</code> column to screen multiple compounds at once and export Classical, Hybrid, Combined CSVs or a batch PDF summary.</li>
            <li><strong>Prediction History:</strong> Search, reopen, export PDFs, or delete saved single-molecule predictions stored locally in SQLite.</li>
            <li><strong>Research Dashboard &amp; Model Comparison:</strong> Explore interactive prediction analytics alongside verified held-out validation metrics.</li>
        </ol>
        """,
    )

    col_intro, col_admet = st.columns(2)
    with col_intro:
        render_info_card(
            "Project Introduction",
            """
            <p>
                <strong>Q-DruGenius</strong> is a quantum-enhanced drug discovery research-support
                platform for multi-task molecular property prediction. It combines cheminformatics
                features from <strong>RDKit</strong> with <strong>PyTorch</strong> deep learning
                and a simulated <strong>PennyLane</strong> variational quantum circuit.
            </p>
            <p>
                From a single molecular SMILES string, the system evaluates <strong>22 ADMET endpoints</strong>
                side by side using both trained Classical and Hybrid Quantum-Classical models.
            </p>
            """,
        )

    with col_admet:
        render_info_card(
            "What is ADMET Prediction?",
            """
            <p>
                <strong>ADMET</strong> stands for <strong>Absorption, Distribution, Metabolism,
                Excretion, and Toxicity</strong>. These five pharmacokinetic and safety pillars
                help researchers evaluate whether a candidate molecule can reach its target effectively.
            </p>
            <ul>
                <li><strong>Absorption &amp; Distribution:</strong> Bioavailability, permeability, solubility, and tissue distribution.</li>
                <li><strong>Metabolism &amp; Excretion:</strong> CYP450 interactions, clearance, and half-life.</li>
                <li><strong>Toxicity:</strong> Mutagenicity (AMES), hepatotoxicity (DILI), hERG cardiotoxicity, and acute toxicity (LD50).</li>
            </ul>
            """,
        )

    st.subheader("Classical vs. Hybrid Quantum-Classical Approach")
    col_classical, col_hybrid = st.columns(2)
    with col_classical:
        render_info_card(
            "Classical Deep Learning Approach",
            """
            <p><span class="qdg-badge">ClassicalADMET &bull; 2056 &rarr; 22</span></p>
            <p>
                Processes a 2056-element vector (2048-bit Morgan fingerprint + 8 RDKit descriptors)
                through shared dense layers (<code>512 &rarr; 256 &rarr; 128</code>) to predict all
                22 ADMET endpoints simultaneously.
            </p>
            """,
        )

    with col_hybrid:
        render_info_card(
            "Hybrid Quantum-Classical Approach",
            """
            <p><span class="qdg-badge">HybridQuantumADMET &bull; 8 Qubits &bull; 2 Layers</span></p>
            <p>
                Pairs the 2056-feature classical branch with a simulated 8-qubit, 2-layer PennyLane
                quantum circuit (<code>RY</code> angle embedding, trainable <code>Rot</code> gates,
                ring <code>CNOT</code> entanglement, and <code>Pauli-Z</code> measurements) over
                scaled descriptors before feature fusion.
            </p>
            """,
        )

    st.markdown("---")
    st.subheader("System Health & Readiness")
    st.caption(
        "Verifies availability of trained checkpoints, preprocessing scalers, core libraries, "
        "and local SQLite history storage without exposing system paths."
    )
    db_path = st.session_state.get("_history_db_path")
    health_rows = get_system_health_status(db_path=db_path)
    st.dataframe(pd.DataFrame(health_rows), width="stretch", hide_index=True)

    st.markdown(
        """
        <div class="qdg-disclaimer">
            <strong>Scientific Responsibility Notice:</strong> Q-DruGenius is a computational
            research-support tool, not a medical diagnostic or clinical system. All model outputs
            require experimental validation and do not establish safety or suitability for human use.
        </div>
        """,
        unsafe_allow_html=True,
    )
