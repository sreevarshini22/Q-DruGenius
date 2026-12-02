"""Main Streamlit entry point for Q-DruGenius – Quantum-Enhanced ADMET Prediction."""

import streamlit as st

from config.settings import (
    APP_FULL_TITLE,
    APP_SUBTITLE,
    APP_TITLE,
    CLASSICAL_CHECKPOINT_PATH,
    HYBRID_CHECKPOINT_PATH,
    PAGES,
    PROJECT_STATS,
)
from utils.ui_helpers import load_css
from views import (
    about,
    batch_prediction,
    comparison,
    history,
    home,
    prediction,
    research_dashboard,
    system_status,
)


def configure_page() -> None:
    """Set Streamlit page metadata and responsive wide layout."""
    st.set_page_config(
        page_title=APP_FULL_TITLE,
        page_icon="🧬",
        layout="wide",
        initial_sidebar_state="expanded",
    )


def render_sidebar() -> str:
    """Render clean sidebar navigation and project summary."""
    with st.sidebar:
        st.markdown(f"## {APP_TITLE}")
        st.caption(APP_SUBTITLE)
        st.markdown("---")

        selected_page = st.radio(
            "Navigation",
            options=PAGES,
            index=0,
        )

        st.markdown("---")
        st.markdown("**Architecture Summary**")
        st.write(f"- ADMET Tasks: `{PROJECT_STATS['admet_tasks']}`")
        st.write(f"- Qubits: `{PROJECT_STATS['qubits']}`")
        st.write(f"- Quantum Layers: `{PROJECT_STATS['quantum_layers']}`")
        st.markdown("---")
        models_ready = CLASSICAL_CHECKPOINT_PATH.is_file() and HYBRID_CHECKPOINT_PATH.is_file()
        status_text = (
            "Trained Checkpoints Ready (CPU)"
            if models_ready
            else "Checkpoints Not Detected"
        )
        st.caption(f"Model Status: {status_text}")

    return selected_page


def main() -> None:
    """Initialize layout, load custom CSS, and route to the selected page."""
    configure_page()
    load_css("styles.css")
    selected_page = render_sidebar()

    page_routes = {
        "Home Dashboard": home.render,
        "ADMET Prediction": prediction.render,
        "Batch ADMET Prediction": batch_prediction.render,
        "Prediction History": history.render,
        "Research Dashboard": research_dashboard.render,
        "Model Comparison": comparison.render,
        "System Status": system_status.render,
        "About Project": about.render,
    }

    render_fn = page_routes.get(selected_page)
    if render_fn is None:
        st.error(f"Unknown page selected: {selected_page}")
        return

    try:
        render_fn()
    except Exception:
        st.error(
            f"An unexpected issue occurred while rendering '{selected_page}'. "
            "Please check the System Health status on the Home Dashboard."
        )


if __name__ == "__main__":
    main()
