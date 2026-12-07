from html import escape
from pathlib import Path

import streamlit as st


def inject_theme():
    """Load the shared CloudSense AI design system."""

    css_path = (
        Path(__file__).resolve().parents[1]
        / "assets"
        / "theme.css"
    )

    if not css_path.exists():
        st.warning("The CloudSense AI theme stylesheet was not found.")
        return

    css = css_path.read_text(encoding="utf-8")

    st.markdown(
        f"<style>{css}</style>",
        unsafe_allow_html=True
    )


def render_sidebar_brand():
    """Render the branded sidebar header."""

    st.markdown(
        """
        <div class="cs-brand">
            <div class="cs-brand-mark">☁</div>
            <div class="cs-brand-name">CloudSense <span>AI</span></div>
        </div>
        <p class="cs-brand-caption">Cloud Cost Intelligence</p>
        <div style="height:1px;background:rgba(148,163,184,.18);margin:1.15rem 0 1rem;"></div>
        """,
        unsafe_allow_html=True
    )


def render_page_header(title, description, icon):
    """Render the consistent workspace header used by every page."""

    safe_title = escape(str(title))
    safe_description = escape(str(description))
    safe_icon = escape(str(icon))

    st.markdown(
        f"""
        <section class="cs-page-header">
            <div class="cs-page-header-main">
                <div class="cs-page-icon">{safe_icon}</div>
                <div>
                    <div class="cs-page-eyebrow">CLOUDSENSE AI &nbsp; / &nbsp; WORKSPACE</div>
                    <div class="cs-page-title">{safe_title}</div>
                    <div class="cs-page-description">{safe_description}</div>
                </div>
            </div>
            <div class="cs-page-meta">
                <div class="cs-meta-pill">
                    <span class="cs-meta-dot"></span>
                    CLOUD COST INTELLIGENCE
                </div>
            </div>
        </section>
        """,
        unsafe_allow_html=True
    )
