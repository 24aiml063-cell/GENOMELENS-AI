"""
GenomeLens AI — Sequence Analysis results page
"""
import streamlit as st
from components.ui import (
    render_page_header,
    render_metric_row,
    render_prediction_card,
    render_nucleotide_chart,
    render_disclaimer,
)


def render() -> None:
    render_page_header(
        "Sequence Analysis",
        "AI-assisted analysis results for the uploaded DNA sequence.",
    )

    record = st.session_state.get("fasta_record")
    result = st.session_state.get("analysis_result")

    if record is None:
        st.warning("⚠️ No sequence uploaded yet. Please go to **Upload & Analyze** first.")
        return

    # Analysis status banner
    if result is None:
        st.info("ℹ️ Sequence uploaded but analysis has not been run yet. Click **Run Analysis** on the Upload page.")
    else:
        st.success(f"✓ Analysis complete — Sequence: `{record.sequence_id}`")

    st.markdown("---")

    # Section 1 — Sequence overview
    st.markdown("### Sequence Overview")
    render_metric_row([
        {"label": "Sequence ID",    "value": record.sequence_id, "icon": "🆔"},
        {"label": "Length (bp)",    "value": f"{record.length:,}",        "icon": "📏"},
        {"label": "GC Content",     "value": f"{record.gc_content}%",     "icon": "🔬"},
        {"label": "Validation",     "value": "✓ Valid" if record.is_valid else "✕ Invalid", "icon": "✅"},
    ])

    st.markdown("---")
    st.markdown("### Nucleotide Composition")
    render_nucleotide_chart(record.nucleotide_counts)

    if result is None:
        render_disclaimer()
        return

    # Section 2 — Gene Family
    st.markdown("---")
    st.markdown("### Gene Family Classification")
    gene = result.get("gene_family", {})
    render_prediction_card(
        title="Gene Family Prediction",
        prediction=gene.get("prediction", "NOT CONNECTED"),
        confidence=gene.get("confidence"),
        note=gene.get("note", ""),
    )

    # Section 3 — AMR Detection
    st.markdown("---")
    st.markdown("### Antimicrobial Resistance (AMR) Detection")
    amr = result.get("amr", {})
    render_prediction_card(
        title="AMR Detection Result",
        prediction=amr.get("prediction", "NOT CONNECTED"),
        confidence=amr.get("confidence"),
        note=amr.get("note", ""),
    )
    st.caption(
        "⚠️ AMR results are model-based preliminary predictions. "
        "This is not a clinical or diagnostic result."
    )

    # Section 4 — Embedding status
    st.markdown("---")
    st.markdown("### DNA Embedding (DNABERT-2)")
    with st.container(border=True):
        embedding_note = result.get("embedding_status", "Not available.")
        if "Generated" in embedding_note or "loaded" in embedding_note.lower():
            st.success(f"✅ {embedding_note}")
        else:
            st.warning(f"⚠️ {embedding_note}")
        st.caption(
            "DNABERT-2 (zhihan1996/DNABERT-2-117M) generates a 768-dimensional CLS-token "
            "embedding that powers the Gene Family classifier, AMR detector, and similarity search. "
            "If the model is unavailable, predictions return 'NOT CONNECTED'."
        )

    st.markdown("---")
    render_disclaimer()
