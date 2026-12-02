"""Reusable UI helper functions for the Q-DruGenius Streamlit app."""

import html
from pathlib import Path
import streamlit as st

from config.settings import ASSETS_DIR


def load_css(css_filename: str = "styles.css") -> None:
    """Load custom CSS from the assets directory safely."""
    css_path = Path(ASSETS_DIR) / css_filename
    try:
        css_content = css_path.read_text(encoding="utf-8")
        st.markdown(f"<style>{css_content}</style>", unsafe_allow_html=True)
    except FileNotFoundError:
        st.warning(f"Stylesheet not found at {css_path}. Using default styling.")
    except OSError as exc:
        st.warning(f"Could not load stylesheet: {exc}")


def render_page_header(title: str, subtitle: str) -> None:
    """Render a clean blue-and-white hero header for a page."""
    safe_title = html.escape(title)
    safe_subtitle = html.escape(subtitle)
    st.markdown(
        f"""
        <div class="qdg-hero">
            <h1>{safe_title}</h1>
            <p>{safe_subtitle}</p>
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_stat_card(value: str, label: str, subtext: str = "") -> None:
    """Render a responsive statistic card."""
    safe_value = html.escape(str(value))
    safe_label = html.escape(label)
    safe_sub = html.escape(subtext)
    sub_html = f'<div class="qdg-stat-sub">{safe_sub}</div>' if safe_sub else ""
    st.markdown(
        f"""
        <div class="qdg-stat-card">
            <div class="qdg-stat-value">{safe_value}</div>
            <div class="qdg-stat-label">{safe_label}</div>
            {sub_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_info_card(title: str, body_html: str) -> None:
    """Render a clean white content card with a blue accent border."""
    safe_title = html.escape(title)
    st.markdown(
        f"""
        <div class="qdg-card">
            <h4>{safe_title}</h4>
            {body_html}
        </div>
        """,
        unsafe_allow_html=True,
    )


def render_placeholder_notice(message: str) -> None:
    """Render a clear amber warning banner indicating placeholder state."""
    safe_message = html.escape(message)
    st.markdown(
        f"""
        <div class="qdg-placeholder-banner">
            <strong>Placeholder Mode:</strong> {safe_message}
        </div>
        """,
        unsafe_allow_html=True,
    )
