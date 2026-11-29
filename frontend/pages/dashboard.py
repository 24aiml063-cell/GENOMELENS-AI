"""
GenomeLens AI — Dashboard page
"""
import streamlit as st
from components.ui import (
    render_page_header,
    render_metric_row,
    render_workflow_steps,
    render_disclaimer,
)
from services.mock_service import get_dashboard_stats
from config import APP_NAME, APP_SUBTITLE


def render() -> None:
    # Hero section
    st.markdown(
        f"""
        <div style='text-align:center; padding: 20px 0 10px 0;'>
            <span style='font-size:3rem;'>🧬</span>
            <h1 style='margin-bottom:4px;'>{APP_NAME}</h1>
            <p style='font-size:1.1rem; color:#888;'>{APP_SUBTITLE}</p>
            <p style='color:#aaa; max-width:600px; margin:8px auto 0 auto;'>
                Explore DNA sequences using AI-powered genomic representations,
                classification and similarity analysis.
            </p>
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Primary CTA
    col_l, col_c, col_r = st.columns([2, 1, 2])
    with col_c:
        if st.button("Upload DNA Sequence", type="primary", use_container_width=True):
            st.session_state["page"] = "Upload & Analyze"
            st.rerun()

    st.markdown("---")

    # Summary stats
    stats = get_dashboard_stats()
    st.markdown("### Overview")

    # Show demo badge only in demo mode
    if stats.get("status") == "demo":
        st.caption("⚠️ Demo mode — statistics will reflect real data once the backend is running in live mode.")

    render_metric_row([
        {"label": "DNA Sequences Analyzed", "value": stats["sequences_analyzed"], "icon": "🧬"},
        {"label": "Total Analyses Run",      "value": stats["total_analyses"],      "icon": "📊"},
        {"label": "Gene Families Found",     "value": stats["gene_families_found"], "icon": "🔬"},
        {"label": "AMR Detections",          "value": stats["amr_detections"],      "icon": "🧪"},
    ])

    st.markdown("---")

    # Workflow section
    st.markdown("### How GenomeLens AI Works")
    render_workflow_steps()

    st.markdown(
        """
        <ol style='color:#aaa; font-size:0.88rem; margin-top:16px;'>
            <li>Upload a DNA sequence in FASTA format</li>
            <li>System validates the sequence for correct nucleotide characters</li>
            <li>DNABERT-2 converts the sequence into a numerical DNA embedding</li>
            <li>Lightweight classifiers predict Gene Family and AMR category</li>
            <li>FAISS retrieves the most similar known sequences</li>
            <li>Results, confidence scores and visualizations displayed on dashboard</li>
        </ol>
        """,
        unsafe_allow_html=True,
    )

    st.markdown("---")
    render_disclaimer()
