"""
GenomeLens AI — Similarity Search page
"""
import streamlit as st
import plotly.graph_objects as go
from components.ui import (
    render_page_header,
    render_similarity_table,
    render_disclaimer,
)
from services.mock_service import get_similarity_results


def render() -> None:
    render_page_header(
        "Similarity Search",
        "Find known DNA sequences most similar to your uploaded sequence using FAISS.",
    )

    record = st.session_state.get("fasta_record")

    if record is None:
        st.warning("⚠️ No sequence uploaded yet. Please go to **Upload & Analyze** first.")
        return

    st.markdown(f"**Active sequence:** `{record.sequence_id}`  |  Length: `{record.length:,} bp`")
    st.markdown("---")

    result = get_similarity_results(record.sequence)
    note = result.get("note", "")
    results = result.get("results", [])

    # Results table
    with st.container(border=True):
        render_similarity_table(results, note=note)

    # Placeholder chart
    st.markdown("---")
    st.markdown("### Similarity Score Chart")
    _render_similarity_chart(results)

    st.markdown("---")
    st.info(
        "ℹ️ FAISS similarity search will be integrated in **Month 2** "
        "after DNABERT-2 embeddings are generated and the reference index is built."
    )
    st.caption(
        "⚠️ A similarity score represents numerical closeness in embedding space. "
        "It does not automatically imply biological equivalence or identical function."
    )
    render_disclaimer()


def _render_similarity_chart(results: list) -> None:
    """Bar chart of similarity scores. Shows placeholder if no data."""
    if not results:
        fig = go.Figure()
        fig.add_annotation(
            text="Similarity results will appear here after FAISS integration.",
            xref="paper", yref="paper",
            x=0.5, y=0.5,
            showarrow=False,
            font=dict(size=13, color="#888"),
        )
        fig.update_layout(
            height=250,
            plot_bgcolor="rgba(0,0,0,0)",
            paper_bgcolor="rgba(0,0,0,0)",
            xaxis=dict(showgrid=False, showticklabels=False),
            yaxis=dict(showgrid=False, showticklabels=False),
        )
        st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})
        return

    seq_ids = [r.get("sequence_id", f"SEQ{i}") for i, r in enumerate(results)]
    scores  = [r.get("score", 0) for r in results]

    fig = go.Figure(go.Bar(
        x=seq_ids,
        y=scores,
        marker_color="#1E88E5",
        text=[f"{s:.3f}" for s in scores],
        textposition="outside",
    ))
    fig.update_layout(
        xaxis_title="Sequence ID",
        yaxis_title="Similarity Score",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        height=300,
        margin=dict(t=20),
    )
    st.plotly_chart(fig, use_container_width=True)
