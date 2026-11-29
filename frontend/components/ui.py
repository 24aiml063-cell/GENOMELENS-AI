"""
GenomeLens AI — Reusable UI components
"""
import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import pandas as pd
from config import APP_NAME, DISCLAIMER


# ---------------------------------------------------------------------------
# Sidebar
# ---------------------------------------------------------------------------

def render_sidebar() -> str:
    """Render sidebar navigation. Returns selected page name."""
    with st.sidebar:
        st.markdown(
            f"""
            <div style='text-align:center; padding: 12px 0 8px 0;'>
                <span style='font-size:2rem;'>🧬</span><br/>
                <span style='font-weight:700; font-size:1.15rem;
                             color:#E8F4FD;'>{APP_NAME}</span>
            </div>
            """,
            unsafe_allow_html=True,
        )
        st.markdown("---")

        pages = {
            "📊  Dashboard": "Dashboard",
            "🧬  Upload & Analyze": "Upload & Analyze",
            "🔬  Sequence Analysis": "Sequence Analysis",
            "🔎  Similarity Search": "Similarity Search",
            "🧪  Variant Comparison": "Variant Comparison",
            "🧠  Explainability": "Explainability",
            "📄  Reports": "Reports",
            "ℹ️  About": "About",
        }

        selected = st.radio(
            "Navigation",
            list(pages.keys()),
            label_visibility="collapsed",
        )

        st.markdown("---")
        st.markdown(
            "<div style='font-size:0.72rem; color:#888; text-align:center;'>"
            "Research &amp; Educational Prototype</div>",
            unsafe_allow_html=True,
        )

    return pages[selected]


# ---------------------------------------------------------------------------
# Page header
# ---------------------------------------------------------------------------

def render_page_header(title: str, subtitle: str = "") -> None:
    st.markdown(f"## {title}")
    if subtitle:
        st.markdown(
            f"<p style='color:#888; margin-top:-10px;'>{subtitle}</p>",
            unsafe_allow_html=True,
        )
    st.markdown("---")


# ---------------------------------------------------------------------------
# Metric cards
# ---------------------------------------------------------------------------

def render_metric_card(label: str, value: str, icon: str = "") -> None:
    """Render a single metric card using st.metric."""
    st.metric(label=f"{icon}  {label}" if icon else label, value=value)


def render_metric_row(metrics: list[dict]) -> None:
    """
    Render a row of metric cards.
    metrics = [{"label": ..., "value": ..., "icon": ...}, ...]
    """
    cols = st.columns(len(metrics))
    for col, m in zip(cols, metrics):
        with col:
            render_metric_card(m["label"], m["value"], m.get("icon", ""))


# ---------------------------------------------------------------------------
# Sequence summary card
# ---------------------------------------------------------------------------

def render_sequence_summary(record) -> None:
    """Display basic sequence statistics after FASTA parse."""
    st.markdown("#### Sequence Information")
    col1, col2 = st.columns(2)
    with col1:
        st.markdown(f"**Sequence ID:** `{record.sequence_id}`")
        st.markdown(f"**Length:** {record.length:,} bp")
        st.markdown(f"**GC Content:** {record.gc_content}%")
    with col2:
        st.markdown(f"**A:** {record.nucleotide_counts.get('A', 0):,}")
        st.markdown(f"**T:** {record.nucleotide_counts.get('T', 0):,}")
        st.markdown(f"**G:** {record.nucleotide_counts.get('G', 0):,}")
        st.markdown(f"**C:** {record.nucleotide_counts.get('C', 0):,}")

    if record.is_valid:
        st.success("✓ Valid DNA Sequence")
    else:
        st.error(f"✕ Invalid DNA Sequence — {record.error_message}")


# ---------------------------------------------------------------------------
# Prediction card
# ---------------------------------------------------------------------------

def render_prediction_card(title: str, prediction: str, confidence, note: str = "") -> None:
    """Display a gene family or AMR prediction card."""
    with st.container(border=True):
        st.markdown(f"**{title}**")
        if prediction in ("NOT CONNECTED", "Awaiting model inference"):
            st.warning(f"⚠️ {prediction}")
        else:
            st.markdown(f"### {prediction}")
            if confidence is not None:
                st.markdown(f"**Confidence:** {confidence:.1f}%")
                render_confidence_bar(confidence)
        if note:
            st.caption(note)


# ---------------------------------------------------------------------------
# Confidence bar (Plotly)
# ---------------------------------------------------------------------------

def render_confidence_bar(confidence: float) -> None:
    """Render a horizontal confidence bar chart."""
    fig = go.Figure(go.Bar(
        x=[confidence],
        y=["Confidence"],
        orientation="h",
        marker_color="#1E88E5",
        text=[f"{confidence:.1f}%"],
        textposition="inside",
    ))
    fig.update_layout(
        xaxis=dict(range=[0, 100], showgrid=False, showticklabels=False),
        yaxis=dict(showticklabels=False),
        margin=dict(l=0, r=0, t=0, b=0),
        height=50,
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
    )
    st.plotly_chart(fig, use_container_width=True, config={"displayModeBar": False})


# ---------------------------------------------------------------------------
# Nucleotide composition chart
# ---------------------------------------------------------------------------

def render_nucleotide_chart(counts: dict) -> None:
    """Render a Plotly pie/bar chart of nucleotide composition."""
    if not counts:
        st.info("No nucleotide data available.")
        return

    total = sum(counts.values()) or 1
    labels = list(counts.keys())
    values = [round(v / total * 100, 2) for v in counts.values()]
    colors = ["#1E88E5", "#43A047", "#FB8C00", "#E53935"]

    fig = go.Figure(go.Bar(
        x=labels,
        y=values,
        marker_color=colors,
        text=[f"{v}%" for v in values],
        textposition="outside",
    ))
    fig.update_layout(
        title="Nucleotide Composition (%)",
        xaxis_title="Nucleotide",
        yaxis_title="Percentage (%)",
        yaxis=dict(range=[0, 60]),
        plot_bgcolor="rgba(0,0,0,0)",
        paper_bgcolor="rgba(0,0,0,0)",
        margin=dict(l=20, r=20, t=40, b=20),
        height=280,
    )
    st.plotly_chart(fig, use_container_width=True)


# ---------------------------------------------------------------------------
# Similarity table
# ---------------------------------------------------------------------------

def render_similarity_table(results: list[dict], note: str = "") -> None:
    """Display FAISS similarity search results in a table."""
    st.markdown("#### Similar DNA Sequences")
    if note:
        st.caption(note)

    if not results:
        st.info(
            "No similarity results available. "
            "FAISS index will be integrated in Month 2."
        )
        # Show empty placeholder table
        placeholder = pd.DataFrame({
            "Rank": ["—", "—", "—", "—", "—"],
            "Sequence ID": ["—"] * 5,
            "Distance / Score": ["—"] * 5,
            "Annotation": ["—"] * 5,
        })
        st.dataframe(placeholder, use_container_width=True, hide_index=True)
        return

    df = pd.DataFrame(results)
    df.insert(0, "Rank", range(1, len(df) + 1))
    st.dataframe(df, use_container_width=True, hide_index=True)


# ---------------------------------------------------------------------------
# Variant comparison table
# ---------------------------------------------------------------------------

def render_variant_table(differences: list[dict]) -> None:
    """Display variant comparison as a table."""
    if not differences:
        st.success("✓ No differences found between the two sequences.")
        return

    df = pd.DataFrame(differences)
    df.columns = ["Position", "Reference", "Variant"]
    st.dataframe(df, use_container_width=True, hide_index=True, height=300)


# ---------------------------------------------------------------------------
# Workflow steps (dashboard)
# ---------------------------------------------------------------------------

def render_workflow_steps() -> None:
    """Visual representation of the GenomeLens AI pipeline."""
    steps = [
        ("📂", "FASTA Upload"),
        ("✓", "Validation"),
        ("🤖", "DNABERT-2"),
        ("🔢", "Embedding"),
        ("🔬", "AI Analysis"),
        ("📊", "Results"),
    ]
    cols = st.columns(len(steps))
    for i, (col, (icon, label)) in enumerate(zip(cols, steps)):
        with col:
            st.markdown(
                f"<div style='text-align:center;'>"
                f"<div style='font-size:1.6rem;'>{icon}</div>"
                f"<div style='font-size:0.78rem; font-weight:600; margin-top:4px;'>{label}</div>"
                f"</div>",
                unsafe_allow_html=True,
            )
            if i < len(steps) - 1:
                pass  # arrows between steps not needed in column layout


# ---------------------------------------------------------------------------
# Disclaimer banner
# ---------------------------------------------------------------------------

def render_disclaimer() -> None:
    st.info(f"⚠️  {DISCLAIMER}")


# ---------------------------------------------------------------------------
# Progress tracker for analysis
# ---------------------------------------------------------------------------

def render_analysis_progress(steps_done: list[str], steps_pending: list[str]) -> None:
    """Show which analysis steps are complete and which are pending."""
    for s in steps_done:
        st.markdown(f"✅ {s}")
    for s in steps_pending:
        st.markdown(f"⏳ {s}")
