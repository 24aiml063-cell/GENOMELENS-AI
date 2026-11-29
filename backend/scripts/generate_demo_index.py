"""
GenomeLens AI — Synthetic Demo FAISS Index Generator
=====================================================
Generates a small FAISS index from SYNTHETIC random embeddings.
Used for DEMONSTRATION PURPOSES ONLY — no biological significance.

This allows the similarity search feature to demonstrate its UI
(table, scores, bar chart) without real NCBI RefSeq data.

IMPORTANT: Replace with a real index built from NCBI RefSeq sequences
using scripts/build_faiss_index.py once data is available.

Usage:
    python scripts/generate_demo_index.py --n-sequences 200
"""
import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

EMBEDDING_DIM = 768

# Plausible-looking synthetic metadata
ORGANISM_NAMES = [
    "Escherichia coli K-12", "Staphylococcus aureus MRSA252",
    "Mycobacterium tuberculosis H37Rv", "Klebsiella pneumoniae ATCC 13883",
    "Pseudomonas aeruginosa PAO1", "Bacillus subtilis 168",
    "Streptococcus pneumoniae R6", "Salmonella enterica Typhimurium",
    "Haemophilus influenzae Rd KW20", "Neisseria gonorrhoeae FA 1090",
    "Listeria monocytogenes EGD-e", "Vibrio cholerae O1 El Tor",
    "Campylobacter jejuni NCTC 11168", "Clostridium difficile 630",
    "Enterococcus faecalis V583", "Helicobacter pylori 26695",
    "Acinetobacter baumannii ACICU", "Burkholderia pseudomallei K96243",
    "Yersinia pestis CO92", "Legionella pneumophila Paris",
]

GENE_ANNOTATIONS = [
    "16S ribosomal RNA", "Beta-lactamase TEM-1", "RecA protein",
    "DNA gyrase subunit A", "Outer membrane protein A",
    "ATP synthase subunit beta", "Penicillin-binding protein 2a",
    "Porin OmpF", "Flagellar motor protein", "Iron-uptake receptor",
    "Efflux pump AcrA", "Transcriptional regulator MarA",
    "Cytochrome c oxidase", "Fatty acid synthase", "RNA polymerase sigma-70",
    "Topoisomerase IV subunit A", "Lipoprotein LppA", "Pilus assembly protein",
    "Capsule biosynthesis protein", "Hemolysin precursor",
]


def main():
    p = argparse.ArgumentParser(description="Generate synthetic demo FAISS index")
    p.add_argument("--n-sequences", type=int, default=200,
                   help="Number of synthetic reference sequences")
    p.add_argument("--output-index",    default="faiss/index/index.faiss")
    p.add_argument("--output-metadata", default="faiss/metadata/metadata.json")
    args = p.parse_args()

    print("=" * 60)
    print("GenomeLens AI — Synthetic Demo FAISS Index Generator")
    print("WARNING: This index contains RANDOM SYNTHETIC EMBEDDINGS.")
    print("         Replace with a real index from NCBI RefSeq data.")
    print("=" * 60)

    n = args.n_sequences
    rng = np.random.default_rng(42)

    print(f"\n[1] Generating {n} synthetic 768-dim embeddings...")
    t0 = time.time()
    vectors = rng.random((n, EMBEDDING_DIM)).astype(np.float32)
    print(f"  Done in {time.time() - t0:.2f}s")

    # Build metadata
    metadata = []
    for i in range(n):
        organism = ORGANISM_NAMES[i % len(ORGANISM_NAMES)]
        annotation = GENE_ANNOTATIONS[i % len(GENE_ANNOTATIONS)]
        accession = f"NC_{100000 + i:06d}.{(i % 3) + 1}"
        metadata.append({
            "sequence_id": accession,
            "annotation": f"{annotation} [{organism}]",
            "organism": organism,
            "source": "SYNTHETIC DEMO — not from NCBI RefSeq",
        })

    print("\n[2] Building FAISS index...")
    # Override settings paths before importing faiss_service
    import app.core.config as cfg
    cfg.settings.FAISS_INDEX_PATH    = args.output_index
    cfg.settings.FAISS_METADATA_PATH = args.output_metadata

    from app.services.faiss_service import build_index
    build_index([v.tolist() for v in vectors], metadata)

    print(f"\n  Index    → {args.output_index}")
    print(f"  Metadata → {args.output_metadata}")

    # Verify
    print("\n[3] Verifying index...")
    from app.services.faiss_service import load_index, search, is_loaded
    load_index()
    if is_loaded():
        q = rng.random(EMBEDDING_DIM).astype(np.float32).tolist()
        results = search(q, top_k=5)
        print(f"  Top-5 search returned {len(results)} results ✅")
        for r in results[:3]:
            print(f"    Rank {r['rank']}: {r['sequence_id']}  score={r['similarity_score']:.4f}")
    else:
        print("  ❌ Index failed to load after build.")

    print("\n✅ Demo FAISS index generated.")
    print("\nTo build a real index from NCBI RefSeq:")
    print("  python scripts/build_faiss_index.py --fasta data/raw/refseq_sample.fasta")


if __name__ == "__main__":
    main()
