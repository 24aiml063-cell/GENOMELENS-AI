"""
GenomeLens AI — FAISS index builder
====================================
Data source : NCBI RefSeq nucleotide sequences
              Download via Entrez or bulk FTP:
              https://ftp.ncbi.nlm.nih.gov/refseq/

Usage
-----
  python scripts/build_faiss_index.py \
      --fasta  data/raw/refseq_sample.fasta \
      --output-index    faiss/index/index.faiss \
      --output-metadata faiss/metadata/metadata.json

The script generates DNABERT-2 embeddings for each sequence,
normalises them, and stores a FAISS IndexFlatIP (cosine similarity).
"""

import argparse
import json
import os
import sys
import time

import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def parse_args():
    p = argparse.ArgumentParser(description="Build FAISS similarity index")
    p.add_argument("--fasta", required=True, help="Input FASTA file (NCBI RefSeq)")
    p.add_argument("--output-index",    default="faiss/index/index.faiss")
    p.add_argument("--output-metadata", default="faiss/metadata/metadata.json")
    p.add_argument("--max-sequences",   type=int, default=0,
                   help="Limit number of sequences (0 = no limit)")
    return p.parse_args()


def parse_fasta(path, max_seq=0):
    records = []
    current_id = None
    current_desc = ""
    current_seq = []
    valid = set("ATGC")

    with open(path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith(">"):
                if current_id and current_seq:
                    seq = "".join(current_seq).upper()
                    if seq and set(seq) <= valid:
                        records.append({
                            "sequence_id": current_id,
                            "annotation": current_desc,
                            "sequence": seq,
                        })
                        if max_seq and len(records) >= max_seq:
                            break
                parts = line[1:].split(None, 1)
                current_id   = parts[0]
                current_desc = parts[1] if len(parts) > 1 else ""
                current_seq  = []
            else:
                current_seq.append(line)

    if current_id and current_seq and (not max_seq or len(records) < max_seq):
        seq = "".join(current_seq).upper()
        if seq and set(seq) <= valid:
            records.append({
                "sequence_id": current_id,
                "annotation": current_desc,
                "sequence": seq,
            })

    return records


def main():
    args = parse_args()
    print("=== FAISS Index Builder ===")

    print("\n[1] Parsing FASTA...")
    records = parse_fasta(args.fasta, args.max_sequences)
    print(f"  Loaded {len(records)} valid sequences")

    print("\n[2] Loading DNABERT-2...")
    from app.services.dnabert_service import load_model, generate_embedding, is_loaded
    load_model()
    if not is_loaded():
        print("ERROR: DNABERT-2 failed to load.")
        sys.exit(1)

    print(f"[3] Generating embeddings for {len(records)} sequences...")
    embeddings = []
    metadata   = []
    t0 = time.time()

    for i, rec in enumerate(records):
        emb = generate_embedding(rec["sequence"])
        if emb is None:
            continue
        embeddings.append(emb)
        metadata.append({
            "sequence_id": rec["sequence_id"],
            "annotation":  rec["annotation"],
        })
        if (i + 1) % 100 == 0:
            print(f"  {i+1}/{len(records)} ({round(time.time()-t0,1)}s)")

    print(f"  Done — {len(embeddings)} embeddings in {round(time.time()-t0,1)}s")

    print("\n[4] Building FAISS index...")
    # Temporarily override settings paths for output
    import app.core.config as cfg
    cfg.settings.FAISS_INDEX_PATH    = args.output_index
    cfg.settings.FAISS_METADATA_PATH = args.output_metadata

    from app.services.faiss_service import build_index
    build_index(embeddings, metadata)

    print(f"\n  Index   → {args.output_index}")
    print(f"  Metadata→ {args.output_metadata}")
    print("\n=== FAISS index build complete ===")


if __name__ == "__main__":
    main()
