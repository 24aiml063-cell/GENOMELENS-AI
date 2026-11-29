"""
GenomeLens AI — Explainability page
Displays DNABERT-2 attention-based token importance scores.
Calls POST /api/v1/explainability (live mode) or shows unavailable stub (demo mode).
"""
import streamlit as st
import plotly.graph_objects as go
from components.ui import render_page_header, render_disclaimer
from services.mock_service import get_explainability_result


def render() -> None:
    render_page_header(
        "Model Explainability",
        "Understand which sequence regions DNABERT-2 attended to when generating the DNA embedding.",
    )

    st.info(
        "ℹ️ This module uses **attention weights** from the last encoder layer of DNABERT-2 "
        "to show which sequence tokens the model focused on most.\n\n"
        "**Important:** Attention weights indicate model focus, NOT biological causality "
        "or functional significance."
    )

    record = st.session_state.get("fasta_record")

    if record is None:
        st.warning("⚠️ No sequence uploaded yet. Please go to **Upload & Analyze** first.")
        render_disclaimer()
        return

    st.markdown(f"**Active sequence:** `{record.sequence_id}`  |  Length: `{record.length:,} bp`")
    st.markdown("---")

    # Run explainability button
    col_l, col_c, col_r = st.columns([2, 1, 2])
    with col_c:
        run_btn = st.button(
            "🔍  Compute Token Importance",
            type="primary",
            use_container_width=True,
        )

    if not run_btn:
        render_disclaimer()
        return

    with st.spinner("Computing attention-based token importance scores..."):
        result = get_explainability_result(record.sequence_id, record.sequence)

    st.markdown("---")
    status = result.get("status", "")

    if status == "model_not_loaded":
        st.warning(
            f"⚠️ DNABERT-2 is not available in the current mode.\n\n"
            f"{result.get('note', '')}"
        )
        st.info(
            "To use explainability, set `APP_MODE=live` in `frontend/.env` and "
            "ensure the FastAPI backend is running with DNABERT-2 loaded."
        )
        render_disclaimer()
        return

    if status == "error":
        st.error(f"❌ Explainability computation failed: {result.get('note', '')}")
        render_disclaimer()
        return

    if status == "success":
        _render_explainability_results(result)
    else:
        st.warning(f"Unexpected status: `{status}`. Note: {result.get('note', '')}")

    render_disclaimer()


# ─────────────────────────────────────────────────────────────
# Rendering helpers
# ─────────────────────────────────────────────────────────────

def _render_explainability_results(result: dict) -> None:
    tokens = result.get("tokens", [])
    scores = result.get("importance_scores", [])
    token_details = result.get("token_details", [])

    if not tokens:
        st.info("No token data returned. The sequence may be too short or DNABERT-2 returned no tokens.")
        return

    st.markdown("### Token Importance Summary")

    col1, col2, col3 = st.columns(3)
    with col1:
        st.metric("Total Tokens", len(tokens))
    with col2:
        if scores:
            top_score = max(scores)
            st.metric("Max Importance Score", f"{top_score:.4f}")
    with col3:
        st.metric("Method", "Attention — Mean Last Layer")

    st.markdown("---")

    # Bar chart of all token importance scores
    st.markdown("### Token Importance Chart")
    _render_token_chart(tokens, scores)

    st.markdown("---")

    # Top-20 most important tokens table
    st.markdown("### Top 20 Most Important Tokens")
    if token_details:
        sorted_details = sorted(token_details, key=lambda x: x["score"], reverse=True)[:20]
        import pandas as pd
        df = pd.DataFrame(sorted_details)
        df.columns = ["Token", "Position", "Importance Score"]
        df["Importance Score"] = df["Importance Score"].apply(lambda x: f"{x:.6f}")
        st.dataframe(df, use_container_width=True, hide_index=True)
    else:
        st.info("No token detail data available.")

    st.markdown("---")
    st.caption(
        f"**Method:** {result.get('method', '—')}  |  "
        f"**Sequence length:** {result.get('sequence_length', '—')} bp  |  "
        f"**Tokens analysed:** {len(tokens)}"
    )
    st.caption(f"⚠️ {result.get('note', '')}")


def _render_token_chart(tokens: list, scores: list) -> None:
    """Horizontal bar chart of token importance scores."""
    if not tokens or not scores:
        st.info("No token data to display.")
        return

    # Cap to 50 tokens for readability; select the most important ones
    if len(tokens) > 50:
        indexed = sorted(enumerate(scores), key=lambda x: x[1], reverse=True)[:50]
        indexed.sort(key=lambda x: x[0])  # restore position order
        indices, top_scores = zip(*indexed)
        top_tokens = [tokens[i] for i in indices]
    else:
        top_tokens = tokens
        top_scores = scores

    colors = [
        f"rgba(30, 136, 229, {min(0.2 + s * 10, 1.0)})"
        for s in top_scores
    ]

    fig = go.Figure(go.Bar(
        x=list(range(1, len(top_tokens) + 1)),
        y=list(top_scores),
        marker_color=colors,
        text=[f"{s:.3f}" for s in top_scores],
        textposition="outside",
        hovertemplate="Token: %{customdata}<br>Score: %{y:.6f}<extra></extra>",
        customdata=top_tokens,
    ))
    fig.update_layout(
        title="Token Importance Scores (attention weights — last encoder layer)",
        xaxis_title="Token Position",
        yaxis_title="Normalised Importance Score",
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        height=350,
        margin=dict(t=50, b=30),
    )
    st.plotly_chart(fig, use_container_width=True)
