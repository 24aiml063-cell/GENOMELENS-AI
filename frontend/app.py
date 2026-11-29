"""
GenomeLens AI — Main Streamlit application
Run: streamlit run frontend/app.py
"""
import sys
import os

# Make sure local packages resolve correctly regardless of working directory
sys.path.insert(0, os.path.dirname(__file__))

import streamlit as st
from config import APP_NAME, APP_SUBTITLE
from components.ui import render_sidebar

# Page imports
from pages import (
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
# Streamlit page config — must be the very first Streamlit call
# ---------------------------------------------------------------------------
st.set_page_config(
    page_title=APP_NAME,
    page_icon="🧬",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ---------------------------------------------------------------------------
# Minimal global CSS overrides
# ---------------------------------------------------------------------------
st.markdown(
    """
    <style>
        /* Reduce top padding */
        .block-container { padding-top: 1.5rem; }

        /* Card border style */
        [data-testid="stVerticalBlockBorderWrapper"] {
            border-radius: 10px;
        }

        /* Sidebar radio spacing */
        [data-testid="stSidebar"] .stRadio > div {
            gap: 4px;
        }

        /* Metric label size */
        [data-testid="stMetricLabel"] { font-size: 0.8rem; }

        /* Slightly muted captions */
        .stCaption { color: #999 !important; }
    </style>
    """,
    unsafe_allow_html=True,
)

# ---------------------------------------------------------------------------
# Session state initialisation
# ---------------------------------------------------------------------------
if "fasta_record" not in st.session_state:
    st.session_state["fasta_record"] = None

if "analysis_result" not in st.session_state:
    st.session_state["analysis_result"] = None

if "page" not in st.session_state:
    st.session_state["page"] = "Dashboard"

# ---------------------------------------------------------------------------
# Navigation
# ---------------------------------------------------------------------------
selected_page = render_sidebar()

# Allow programmatic navigation (e.g., dashboard CTA button)
if st.session_state.get("page") != "Dashboard":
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
