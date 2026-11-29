"""
GenomeLens AI — About page
"""
import streamlit as st
from components.ui import render_page_header, render_disclaimer
from config import APP_NAME, APP_VERSION


def render() -> None:
    render_page_header("About", "")

    col1, col2 = st.columns([2, 1])

    with col1:
        st.markdown(f"## {APP_NAME}")
        st.markdown("**AI-Assisted Genomic Sequence Exploration Platform**")
        st.markdown(
            """
            GenomeLens AI integrates modern Artificial Intelligence and bioinformatics
            techniques into a single web platform for preliminary genomic sequence exploration.

            Instead of relying on multiple disconnected bioinformatics tools, users can upload
            a DNA sequence once and receive gene family classification, antimicrobial resistance
            detection, sequence similarity results, and basic variant comparison — all from one
            interface.
            """
        )

        st.markdown("---")
        st.markdown("### Project Details")

        col_a, col_b = st.columns(2)
        with col_a:
            st.markdown("**Project Duration:** 4 Months")
            st.markdown("**Team Size:** 2–3 Students")
            st.markdown(f"**Version:** {APP_VERSION}")
        with col_b:
            st.markdown("**Project Type:** Academic / Research Prototype")
            st.markdown("**Stage:** Complete — All Phases Implemented")

    with col2:
        st.markdown("### Technology Stack")
        tech_stack = {
            "Python": "Core language",
            "PyTorch": "Deep learning framework",
            "DNABERT-2": "DNA foundation model",
            "FastAPI": "Backend API",
            "Streamlit": "Frontend dashboard",
            "FAISS": "Vector similarity search",
            "PostgreSQL": "Database",
            "Plotly": "Visualization",
            "Hugging Face": "Model hub",
        }
        for tech, role in tech_stack.items():
            st.markdown(f"- **{tech}** — {role}")

    st.markdown("---")
    st.markdown("### Target Users")

    col1, col2 = st.columns(2)
    with col1:
        st.markdown("🎓 **Bioinformatics Students**")
        st.markdown("Learn how AI is applied in genomic sequence analysis.")

        st.markdown("🔬 **University Researchers**")
        st.markdown("Perform preliminary exploration of newly sequenced DNA.")

    with col2:
        st.markdown("🏥 **Microbiology Laboratories**")
        st.markdown("Rapidly identify potential gene families and known AMR genes.")

        st.markdown("🏛️ **Academic Institutions**")
        st.markdown("Teaching tool demonstrating modern AI applications in genomics.")

    st.markdown("---")
    st.markdown("### Datasets")
    datasets = {
        "DNABERT-2": "Pretrained genomic language model for DNA embedding generation",
        "UniProtKB / Swiss-Prot": "Gene family and biological annotations",
        "CARD": "Comprehensive Antibiotic Resistance Database — AMR gene labels",
        "NCBI RefSeq": "Reference genomic sequences for similarity search and testing",
    }
    for ds, desc in datasets.items():
        st.markdown(f"- **{ds}** — {desc}")

    st.markdown("---")
    st.markdown("### Disclaimer")
    render_disclaimer()

    st.markdown("---")
    st.markdown("### References")
    st.markdown(
        """
        1. Zhou, Z. et al. *DNABERT-2: Efficient Foundation Model and Benchmark for Multi-Species Genome.*
        2. Hugging Face Transformers Documentation — [huggingface.co](https://huggingface.co)
        3. UniProtKB / Swiss-Prot Database — [uniprot.org](https://www.uniprot.org)
        4. CARD — Comprehensive Antibiotic Resistance Database — [card.mcmaster.ca](https://card.mcmaster.ca)
        5. NCBI RefSeq — [ncbi.nlm.nih.gov/refseq](https://www.ncbi.nlm.nih.gov/refseq/)
        6. FAISS Documentation — [faiss.ai](https://faiss.ai)
        7. FastAPI Documentation — [fastapi.tiangolo.com](https://fastapi.tiangolo.com)
        """
    )
