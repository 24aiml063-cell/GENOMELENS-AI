"""
GenomeLens AI — Main Streamlit application
Run: streamlit run app.py   (from inside frontend/)
"""
import sys
import os

# Make sure local packages resolve correctly regardless of working directory
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
from config import APP_NAME, APP_SUBTITLE
from components.ui import render_sidebar

# ---------------------------------------------------------------------------
# Streamlit page config — must be the VERY FIRST Streamlit call
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title=APP_NAME,
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Import page modules from _pages/ (not pages/ — avoids Streamlit auto-routing)
# ---------------------------------------------------------------------------
from _pages import (
    dashboard,
    upload_analyze,
    sequence_analysis,
    similarity_search,
    variant_comparison,
    explainability,
    reports,
    about,
)

# ---------------------------------------------------------------------------
# Global CSS
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
        .block-container { padding-top: 1.5rem; }
        [data-testid="stVerticalBlockBorderWrapper"] { border-radius: 10px; }
        [data-testid="stSidebar"] .stRadio > div { gap: 4px; }
        [data-testid="stMetricLabel"] { font-size: 0.8rem; }
        .stCaption { color: #999 !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------
defaults = {
    "fasta_record":    None,
    "analysis_result": None,
    "analysis_id":     None,
    "page":            "Dashboard",
}
for key, val in defaults.items():
    if key not in st.session_state:
        st.session_state[key] = val

# ---------------------------------------------------------------------------
# Navigation
# ---------------------------------------------------------------------------
selected_page = render_sidebar()

# Support programmatic navigation (e.g. Dashboard CTA button)
if st.session_state["page"] != "Dashboard":
    selected_page = st.session_state["page"]
    st.session_state["page"] = "Dashboard"   # reset after redirect

# ---------------------------------------------------------------------------
# Page router
# ---------------------------------------------------------------------------
PAGE_MAP = {
    "Dashboard":          dashboard.render,
    "Upload & Analyze":   upload_analyze.render,
    "Sequence Analysis":  sequence_analysis.render,
    "Similarity Search":  similarity_search.render,
    "Variant Comparison": variant_comparison.render,
    "Explainability":     explainability.render,
    "Reports":            reports.render,
    "About":              about.render,
}

render_fn = PAGE_MAP.get(selected_page)
if render_fn:
    render_fn()
else:
    st.error(f"Page '{selected_page}' not found.")
