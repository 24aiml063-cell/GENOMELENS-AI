"""
GenomeLens AI — AMR Classifier Training Pipeline
=================================================
Data source : CARD (Comprehensive Antibiotic Resistance Database)
              Download: https://card.mcmaster.ca/download
              File: nucleotide_fasta_protein_homolog_model.fasta
                    or protein_fasta_protein_homolog_model.fasta (use nucleotide)

Usage
-----
  python scripts/train_amr.py \
      --fasta   data/raw/card_nucleotide.fasta \
      --output  models/amr/model.pkl

CARD FASTA header format (pipe-separated):
  >gb|ACC|ARO:12345|Gene_Name|CARD_Short_Name|AMR_Gene_Family|Drug_Class|...
  The script extracts the AMR Gene Family field (index 5) as the label.

DISCLAIMER: This trains a preliminary research classifier for known AMR
categories from CARD. It is NOT a clinical diagnostic tool.
"""

import argparse
import json
import os
import sys
import time
import re

import joblib
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def parse_args():
    p = argparse.ArgumentParser(description="Train AMR classifier from CARD data")
    p.add_argument("--fasta",   required=True, help="CARD nucleotide FASTA file")
    p.add_argument("--output",  default="models/amr/model.pkl")
    p.add_argument("--label-field", type=int, default=5,
                   help="0-based pipe-delimited field index in CARD header for label")
    p.add_argument("--min-samples", type=int, default=5)
    p.add_argument("--test-split",  type=float, default=0.2)
    p.add_argument("--max-iter",    type=int, default=1000)
    return p.parse_args()


def parse_card_fasta(fasta_path: str, label_field: int):
    """Parse CARD nucleotide FASTA. Returns (sequences, labels) lists."""
    seqs, labs = [], []
    current_label = None
    current_seq   = []
    valid_chars   = set("ATGC")

    with open(fasta_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith(">"):
                if current_label and current_seq:
                    seq = "".join(current_seq).upper()
                    if seq and set(seq) <= valid_chars:
                        seqs.append(seq)
                        labs.append(current_label)
                # Parse header
                header = line[1:]
                parts  = header.split("|")
                if len(parts) > label_field:
                    current_label = parts[label_field].strip()
                else:
                    current_label = "Unknown"
                current_seq = []
            else:
                current_seq.append(line)

    # Last record
    if current_label and current_seq:
        seq = "".join(current_seq).upper()
        if seq and set(seq) <= valid_chars:
            seqs.append(seq)
            labs.append(current_label)

    print(f"  Parsed {len(seqs)} valid nucleotide sequences from CARD")
    return seqs, labs


def main():
    args = parse_args()

    print("=== AMR Classifier Training ===")
    print(f"  FASTA  : {args.fasta}")
    print(f"  Output : {args.output}")

    # 1. Parse CARD FASTA
    print("\n[1] Parsing CARD FASTA...")
    seqs, labs = parse_card_fasta(args.fasta, args.label_field)

    if not seqs:
        print("ERROR: No valid sequences parsed. Check file path and format.")
        sys.exit(1)

    # 2. Filter rare classes
    from collections import Counter
    counts = Counter(labs)
    keep = {lb for lb, n in counts.items() if n >= args.min_samples}
    pairs = [(s, l) for s, l in zip(seqs, labs) if l in keep]
    seqs_f, labs_f = zip(*pairs)
    print(f"  After min_samples={args.min_samples}: {len(seqs_f)} samples, {len(keep)} classes")

    # 3. Embeddings
    print("\n[2] Loading DNABERT-2...")
    from app.services.dnabert_service import load_model, generate_embedding, is_loaded
    load_model()
    if not is_loaded():
        print("ERROR: DNABERT-2 failed to load.")
        sys.exit(1)

    print(f"[3] Generating embeddings for {len(seqs_f)} sequences...")
    embeddings = []
    t0 = time.time()
    for i, seq in enumerate(seqs_f):
        emb = generate_embedding(seq)
        embeddings.append(emb)
        if (i + 1) % 100 == 0:
            print(f"  {i+1}/{len(seqs_f)} ({round(time.time()-t0,1)}s)")

    X = np.array(embeddings, dtype=np.float32)
    y = np.array(labs_f)
    print(f"  Embedding matrix: {X.shape}")

    # 4. Train
    print("\n[4] Training AMR classifier...")
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import LabelEncoder, StandardScaler
    from sklearn.pipeline import Pipeline
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score, classification_report

    le    = LabelEncoder()
    y_enc = le.fit_transform(y)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y_enc, test_size=args.test_split, random_state=42, stratify=y_enc
    )

    clf = Pipeline([
        ("scaler", StandardScaler()),
        ("lr", LogisticRegression(max_iter=args.max_iter, C=1.0, solver="lbfgs",
                                  multi_class="multinomial", n_jobs=-1)),
    ])
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    acc    = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred,
                                   target_names=le.classes_, output_dict=True)

    print(f"\n  Test accuracy : {acc:.4f}")
    print(f"  Classes       : {len(le.classes_)}")

    # 5. Save
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    artifact = {
        "model": clf,
        "label_classes": list(le.classes_),
        "version": "1.0",
        "n_train": len(X_train),
        "n_classes": len(le.classes_),
    }
    joblib.dump(artifact, args.output)
    print(f"\n[5] Model saved → {args.output}")

    eval_path = args.output.replace(".pkl", "_eval.json")
    with open(eval_path, "w") as f:
        json.dump({
            "accuracy": round(acc, 4),
            "n_train": len(X_train),
            "n_test": len(X_test),
            "n_classes": len(le.classes_),
            "classification_report": report,
        }, f, indent=2)
    print(f"   Eval report  → {eval_path}")
    print("\n=== AMR Training complete ===")


if __name__ == "__main__":
    main()
