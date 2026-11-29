"""
GenomeLens AI — Reports page
"""
import streamlit as st
from components.ui import render_page_header, render_disclaimer


def render() -> None:
    render_page_header(
        "Reports",
        "Download a summary report of your genomic sequence analysis.",
    )

    record = st.session_state.get("fasta_record")
    result = st.session_state.get("analysis_result")

    if record is None:
        st.warning("⚠️ No analysis available. Please complete an analysis first.")
        render_disclaimer()
        return

    # Report summary card
    with st.container(border=True):
        st.markdown("### Analysis Report Summary")

        col1, col2 = st.columns(2)
        with col1:
            st.markdown(f"**Sequence ID:** `{record.sequence_id}`")
            st.markdown(f"**Sequence Length:** {record.length:,} bp")
            st.markdown(f"**GC Content:** {record.gc_content}%")
            st.markdown(f"**Validation:** {'✓ Valid' if record.is_valid else '✕ Invalid'}")

        with col2:
            if result:
                gene = result.get("gene_family", {})
                amr  = result.get("amr", {})
                st.markdown(f"**Gene Family:** {gene.get('prediction', '—')}")
                st.markdown(f"**AMR Result:** {amr.get('prediction', '—')}")
                st.markdown(f"**Similarity Search:** {_similarity_status(result)}")
                st.markdown(f"**Variant Analysis:** See Variant Comparison page")
            else:
                st.markdown("**Gene Family:** —")
                st.markdown("**AMR Result:** —")
                st.markdown("**Similarity Search:** —")
                st.markdown("**Variant Analysis:** —")

    st.markdown("---")

    # Download button — disabled until backend report generation is ready
    st.markdown("### Download Report")
    st.info(
        "📄 Report download will be available after the backend report generation "
        "service is integrated in Month 3."
    )

    col_l, col_c, col_r = st.columns([2, 1, 2])
    with col_c:
        st.button(
            "📥  Download Report",
            use_container_width=True,
            disabled=True,
            help="Coming soon — report generation will be available after model integration.",
        )
    st.caption("Report generation: **Coming Soon**")

    st.markdown("---")
    render_disclaimer()


def _similarity_status(result: dict) -> str:
    sim = result.get("similarity", {})
    if sim.get("results"):
        return f"{len(sim['results'])} matches found"
    return "Not available"
