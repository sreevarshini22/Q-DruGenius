"""About Project page for Q-DruGenius."""

import streamlit as st

from utils.ui_helpers import render_info_card, render_page_header


def render() -> None:
    """Render the About Project page."""
    render_page_header(
        title="About Q-DruGenius",
        subtitle="Project scope, methodology, technology stack, applications, and current limitations.",
    )

    render_info_card(
        "Problem Statement",
        """
        <p>
            Early drug discovery suffers from high attrition rates largely caused by unfavorable
            Absorption, Distribution, Metabolism, Excretion, and Toxicity (ADMET) properties.
            Evaluating 22 distinct ADMET endpoints experimentally for every candidate molecule is
            costly and slow, while single-task classical models can miss shared chemical-biological
            relationships across endpoints.
        </p>
        """,
    )

    render_info_card(
        "Objectives",
        """
        <ul>
            <li>Provide a clean, accessible web interface for SMILES-based molecular input and validation.</li>
            <li>Support multi-task ADMET prediction across <strong>22 endpoints</strong> from a unified interface.</li>
            <li>Compare a classical PyTorch baseline with a hybrid quantum-classical architecture using <strong>8 qubits</strong> and <strong>2 quantum layers</strong>.</li>
            <li>Maintain modular separation between the user interface and trained PyTorch model integration.</li>
        </ul>
        """,
    )

    render_info_card(
        "Methodology",
        """
        <ol>
            <li><strong>Molecular Input &amp; Validation:</strong> Parse and canonicalize SMILES strings using RDKit, computing basic physicochemical sanity checks.</li>
            <li><strong>Feature Representation:</strong> Convert validated chemical structures into numerical molecular representations suitable for PyTorch models.</li>
            <li><strong>Multi-Task Modeling:</strong> Pass molecular features through either the Classical neural pipeline or the Hybrid Quantum-Classical circuit (8 qubits, 2 quantum layers) to output 22 ADMET endpoints.</li>
            <li><strong>Model Evaluation &amp; Comparison:</strong> Compare classical and hybrid models transparently using saved checkpoints and verified evaluation metrics.</li>
        </ol>
        """,
    )

    col1, col2 = st.columns(2)
    with col1:
        render_info_card(
            "Technology Stack",
            """
            <ul>
                <li><strong>Language:</strong> Python</li>
                <li><strong>Web Framework:</strong> Streamlit</li>
                <li><strong>Styling:</strong> Custom HTML &amp; CSS (blue-and-white theme)</li>
                <li><strong>Cheminformatics:</strong> RDKit</li>
                <li><strong>Deep Learning &amp; Quantum Simulation:</strong> PyTorch, PennyLane (<code>default.qubit</code>)</li>
                <li><strong>Data, Analytics &amp; Reports:</strong> Pandas, NumPy, scikit-learn, Altair, Matplotlib, SQLite</li>
            </ul>
            """,
        )

    with col2:
        render_info_card(
            "Applications & Limitations",
            """
            <p><strong>Applications:</strong></p>
            <ul>
                <li>Early-stage virtual ADMET screening of candidate drug compounds (single molecule and CSV batch).</li>
                <li>Educational and research comparison of classical vs. simulated hybrid quantum-classical models.</li>
            </ul>
            <p><strong>Scientific &amp; Technical Limitations:</strong></p>
            <ul>
                <li>Predictions are computational estimates requiring experimental validation and are not medical advice.</li>
                <li>The hybrid model runs on PennyLane's CPU state-vector simulator rather than physical quantum hardware and does not establish quantum advantage.</li>
                <li>Classification probabilities reflect raw sigmoid(logit) outputs at threshold 0.50 without external calibration.</li>
            </ul>
            """,
        )
