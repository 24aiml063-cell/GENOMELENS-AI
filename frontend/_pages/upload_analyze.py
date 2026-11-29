"""
GenomeLens AI — Upload & Analyze page
"""
import streamlit as st
from components.ui import (
    render_page_header,
    render_sequence_summary,
    render_disclaimer,
    render_analysis_progress,
)
from utils.fasta_utils import parse_fasta
from services.mock_service import run_analysis
from config import ALLOWED_EXTENSIONS


def render() -> None:
    render_page_header(
        "Upload & Analyze",
        "Upload a DNA sequence in FASTA format to begin analysis.",
    )

    # Upload card
    with st.container(border=True):
        st.markdown("#### Upload DNA Sequence")
        st.caption(
            "Supported formats: `.fasta`, `.fa`, `.txt`  |  "
            "Only FASTA-formatted files are accepted."
        )

        uploaded_file = st.file_uploader(
            "Choose a FASTA file",
            type=["fasta", "fa", "txt"],
            label_visibility="collapsed",
        )

    if uploaded_file is None:
        st.info("👆 Upload a FASTA file above to begin.")
        render_disclaimer()
        return

    # Parse and validate
    content = uploaded_file.read().decode("utf-8", errors="replace")

    if not content.strip():
        st.error("❌ The uploaded file is empty. Please upload a valid FASTA file.")
        return

    record = parse_fasta(content)

    st.markdown("---")
    st.markdown("### Sequence Information")

    with st.container(border=True):
        render_sequence_summary(record)

    if not record.is_valid:
        st.error(
            "❌ Sequence validation failed. "
            "Please correct the sequence and re-upload before continuing."
        )
        render_disclaimer()
        return

    # Store in session so other pages can access it
    st.session_state["fasta_record"] = record
    st.session_state["analysis_result"] = None

    st.markdown("---")

    # Run analysis button
    col_l, col_c, col_r = st.columns([2, 1, 2])
    with col_c:
        run_btn = st.button("▶  Run Analysis", type="primary", use_container_width=True)

    if run_btn:
        _run_analysis_with_progress(record)


# ---------------------------------------------------------------------------

def _run_analysis_with_progress(record) -> None:
    """Display step-by-step progress and call the analysis service."""
    steps = [
        "FASTA validation",
        "Sequence preprocessing",
        "Generating DNA embedding (DNABERT-2)",
        "Gene Family Classification",
        "AMR Detection",
        "Similarity Search",
        "Preparing results",
    ]

    progress_bar = st.progress(0)
    status_box = st.empty()

    results_placeholder = st.empty()

    with st.spinner("Analyzing sequence..."):
        for i, step in enumerate(steps):
            status_box.markdown(f"⟳ **{step}...**")
            progress_bar.progress(int((i + 1) / len(steps) * 100))

            # Step 1-2 are local; steps 3-7 will be backend calls in the future
            import time
            time.sleep(0.4)

    progress_bar.progress(100)
    status_box.markdown("✅ **Analysis pipeline complete.**")

    result = run_analysis(record)
    st.session_state["analysis_result"] = result
    # Store analysis_id if backend returned one (for Reports page)
    if result.get("analysis_id"):
        st.session_state["analysis_id"] = result["analysis_id"]

    st.success(
        "✓ Analysis complete. Navigate to **Sequence Analysis** to view results."
    )
    render_disclaimer()
