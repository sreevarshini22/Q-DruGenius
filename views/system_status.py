"""System Status and Deployment Readiness page for Q-DruGenius."""

import pandas as pd
import streamlit as st

from config.settings import PROJECT_STATS
from utils.health import get_system_health_status
from utils.ui_helpers import render_info_card, render_page_header, render_stat_card


def render() -> None:
    """Render the dedicated System Status page without exposing sensitive local info."""
    render_page_header(
        title="System Status",
        subtitle="Live non-sensitive readiness checks for checkpoints, scalers, SQLite storage, and CPU inference.",
    )

    db_path = st.session_state.get("_history_db_path")
    with st.spinner("Checking system components and prediction engine..."):
        status_rows = get_system_health_status(db_path=db_path, verify_engine_load=True)

    ready_count = sum(1 for r in status_rows if r["Status"] == "Ready")
    total_checks = len(status_rows)
    overall_state = "All Systems Ready" if ready_count == total_checks else "Attention Required"

    c1, c2, c3 = st.columns(3)
    with c1:
        render_stat_card(
            value=f"{ready_count}/{total_checks}",
            label="Checks Ready",
            subtext="Models, scalers, DB, engine, runtimes",
        )
    with c2:
        render_stat_card(
            value=overall_state,
            label="Overall Status",
            subtext="CPU inference readiness",
        )
    with c3:
        render_stat_card(
            value=f"{PROJECT_STATS['admet_tasks']} Tasks",
            label="Configured Endpoints",
            subtext="13 classification + 9 regression",
        )

    st.subheader("Component Health Checks")
    st.dataframe(pd.DataFrame(status_rows), width="stretch", hide_index=True)

    render_info_card(
        "Execution & Security Notes",
        """
        <ul>
            <li><strong>CPU Inference &amp; Quantum Simulation:</strong> Both ClassicalADMET and HybridQuantumADMET run on CPU; the hybrid 8-qubit, 2-layer circuit executes on PennyLane's <code>default.qubit</code> state-vector simulator, not physical quantum hardware.</li>
            <li><strong>Local SQLite Storage:</strong> Prediction history is stored locally on the running host instance without cloud sync or user credentials.</li>
            <li><strong>Privacy &amp; Safety:</strong> Absolute filesystem paths, usernames, and internal exception tracebacks are intentionally omitted from user-facing views.</li>
        </ul>
        """,
    )
