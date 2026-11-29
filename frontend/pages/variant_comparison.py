"""
GenomeLens AI — Variant Comparison page
"""
import streamlit as st
import plotly.graph_objects as go
from components.ui import (
    render_page_header,
    render_variant_table,
    render_disclaimer,
)
from utils.fasta_utils import parse_fasta
from services.mock_service import compare_variants


def render() -> None:
    render_page_header(
        "Variant Comparison",
        "Compare a reference DNA sequence with an alternative sequence.",
    )

    st.info(
        "ℹ️ This module performs **basic computational sequence comparison**. "
        "It identifies positional differences between two sequences. "
        "It does **not** determine whether a difference is disease-causing, "
        "pathogenic, or clinically significant."
    )

    st.markdown("---")

    col1, col2 = st.columns(2)

    with col1:
        st.markdown("#### Reference Sequence")
        ref_file = st.file_uploader(
            "Upload Reference FASTA",
            type=["fasta", "fa", "txt"],
            key="ref_upload",
            label_visibility="visible",
        )

    with col2:
        st.markdown("#### Variant Sequence")
        var_file = st.file_uploader(
            "Upload Variant FASTA",
            type=["fasta", "fa", "txt"],
            key="var_upload",
            label_visibility="visible",
        )

    # Parse uploaded files
    ref_record = var_record = None

    if ref_file:
        ref_content = ref_file.read().decode("utf-8", errors="replace")
        ref_record = parse_fasta(ref_content)
        if ref_record.is_valid:
            st.success(f"✓ Reference: `{ref_record.sequence_id}` ({ref_record.length:,} bp)")
        else:
            st.error(f"✕ Reference error: {ref_record.error_message}")

    if var_file:
        var_content = var_file.read().decode("utf-8", errors="replace")
        var_record = parse_fasta(var_content)
        if var_record.is_valid:
            st.success(f"✓ Variant: `{var_record.sequence_id}` ({var_record.length:,} bp)")
        else:
            st.error(f"✕ Variant error: {var_record.error_message}")

    st.markdown("---")

    # Compare button
    col_l, col_c, col_r = st.columns([2, 1, 2])
    with col_c:
        compare_btn = st.button(
            "⚖️  Compare Variants",
            type="primary",
            use_container_width=True,
            disabled=(ref_record is None or var_record is None
                      or not ref_record.is_valid or not var_record.is_valid),
        )

    if not compare_btn:
        render_disclaimer()
        return

    from config import APP_MODE
    include_preds = APP_MODE == "live"
    result = compare_variants(ref_record.sequence, var_record.sequence,
                              include_predictions=include_preds)

    st.markdown("---")
    st.markdown("### Comparison Results")

    # Summary metrics
    col_a, col_b, col_c2 = st.columns(3)
    with col_a:
        st.metric("Reference Length", f"{result['length_ref']:,} bp")
    with col_b:
        st.metric("Variant Length", f"{result['length_var']:,} bp")
    with col_c2:
        st.metric("Positions Different", result["total_differences"])

    st.markdown("---")

    # Difference table
    st.markdown("### Positional Differences")
    render_variant_table(result["differences"])

    if result["differences"]:
        st.caption(
            f"Showing up to 200 differences. "
            f"Total differences found: {result['total_differences']}"
        )

    # Render difference position chart
    if result["differences"]:
        _render_diff_chart(result["differences"])

    # Prediction comparison (mock)
    st.markdown("---")
    st.markdown("### Prediction Comparison")
    with st.container(border=True):
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Reference Prediction**")
            st.warning(f"⚠️ {result['prediction_ref']}")
        with c2:
            st.markdown("**Variant Prediction**")
            st.warning(f"⚠️ {result['prediction_var']}")

        st.markdown("**Prediction Changed:**")
        if result["prediction_changed"] is None:
            st.info("Cannot determine — model not yet integrated.")
        elif result["prediction_changed"]:
            st.error("YES — Prediction changed between reference and variant.")
        else:
            st.success("NO — Prediction remained the same.")

        if result.get("note"):
            st.caption(result["note"])

    st.markdown("---")
    st.caption(
        "⚠️ This comparison identifies nucleotide-level differences only. "
        "Biological significance, pathogenicity, and clinical interpretation "
        "are outside the scope of this platform."
    )
    render_disclaimer()


def _render_diff_chart(differences: list) -> None:
    """Bar chart showing where differences occur along the sequence."""
    positions = [d["position"] for d in differences[:100]]  # cap to 100 for readability

    fig = go.Figure(go.Bar(
        x=positions,
        y=[1] * len(positions),
        marker_color="#E53935",
        name="Variant position",
    ))
    fig.update_layout(
        title="Variant Positions Along Sequence (first 100 shown)",
        xaxis_title="Sequence Position",
        yaxis=dict(showticklabels=False, showgrid=False),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        height=220,
        margin=dict(t=40, b=20),
        showlegend=False,
    )
    st.plotly_chart(fig, use_container_width=True)
