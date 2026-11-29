"""
GenomeLens AI — Reports page
Calls GET /api/v1/reports/{analysis_id} to download a PDF report.
"""
import streamlit as st
from components.ui import render_page_header, render_disclaimer
from config import APP_MODE, BACKEND_URL


def render() -> None:
    render_page_header(
        "Reports",
        "Download a PDF summary report of your genomic sequence analysis.",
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
    st.markdown("### Download PDF Report")

    # Retrieve analysis_id stored after analysis was run
    analysis_id = st.session_state.get("analysis_id")

    if APP_MODE != "live":
        st.info(
            "📄 Report download requires **Live Mode** (`APP_MODE=live` in `frontend/.env`). "
            "Start the FastAPI backend and set `APP_MODE=live` to enable downloads."
        )
        col_l, col_c, col_r = st.columns([2, 1, 2])
        with col_c:
            st.button(
                "📥  Download Report (Demo Mode)",
                use_container_width=True,
                disabled=True,
                help="Set APP_MODE=live and run the backend to enable report downloads.",
            )
    elif analysis_id is None:
        st.warning(
            "⚠️ No analysis ID found. Run an analysis via Upload & Analyze first to generate a report."
        )
    else:
        pdf_bytes = _fetch_report(analysis_id)
        if pdf_bytes:
            col_l, col_c, col_r = st.columns([2, 1, 2])
            with col_c:
                st.download_button(
                    label="📥  Download PDF Report",
                    data=pdf_bytes,
                    file_name=f"genomelens_report_{record.sequence_id}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            st.success("✓ Report ready for download.")
        else:
            st.error(
                "❌ Could not generate report. The backend may be unavailable "
                "or the analysis ID was not found. Please re-run the analysis."
            )

    st.markdown("---")
    st.caption(
        "⚠️ Reports contain AI-assisted preliminary research results only. "
        "They are NOT intended for clinical or diagnostic use."
    )
    render_disclaimer()


# ─────────────────────────────────────────────────────────────
# Helpers
# ─────────────────────────────────────────────────────────────

def _fetch_report(analysis_id: str):
    """Fetch PDF bytes from the backend report endpoint. Returns None on failure."""
    try:
        import requests
        resp = requests.get(
            f"{BACKEND_URL}/api/v1/reports/{analysis_id}",
            timeout=30,
        )
        if resp.status_code == 200:
            return resp.content
        elif resp.status_code == 404:
            st.error(f"Analysis ID `{analysis_id}` not found on the server.")
        else:
            st.error(f"Backend returned status {resp.status_code}.")
    except Exception as exc:
        st.error(f"Backend connection error: {exc}")
    return None


def _similarity_status(result: dict) -> str:
    sim = result.get("similarity", {})
    if sim.get("results"):
        return f"{len(sim['results'])} matches found"
    return "Not available"
