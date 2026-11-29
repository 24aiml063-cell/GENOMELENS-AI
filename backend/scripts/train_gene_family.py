"""
GenomeLens AI — Gene Family Classifier Training Pipeline
=========================================================
Data source : UniProtKB / Swiss-Prot
              Download: https://www.uniprot.org/uniprotkb?query=reviewed:true
              Format: FASTA (DNA sequences) + TSV annotations

Usage
-----
  python scripts/train_gene_family.py \
      --sequences data/processed/gene_family_sequences.fasta \
      --labels    data/processed/gene_family_labels.tsv \
      --output    models/gene_family/model.pkl \
      --min-samples 10

Input format
------------
  sequences FASTA  : standard FASTA, one record per protein/gene
  labels TSV       : sequence_id <TAB> gene_family_label
                     (no header row)

Output
------
  models/gene_family/model.pkl  — joblib artifact containing:
    {
      "model": sklearn Pipeline (StandardScaler + LogisticRegression),
      "label_classes": list[str],
      "version": "1.0",
      "n_train": int,
      "n_classes": int,
    }
  models/gene_family/eval.json  — accuracy / F1 / classification report
"""

import argparse
import json
import os
import sys
import time

import joblib
import numpy as np

# Add backend root to path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


def parse_args():
    p = argparse.ArgumentParser(description="Train Gene Family classifier")
    p.add_argument("--sequences", required=True, help="FASTA file of DNA sequences")
    p.add_argument("--labels",    required=True, help="TSV: sequence_id <TAB> label")
    p.add_argument("--output",    default="models/gene_family/model.pkl")
    p.add_argument("--min-samples", type=int, default=10,
                   help="Minimum samples per class (smaller classes dropped)")
    p.add_argument("--test-split", type=float, default=0.2)
    p.add_argument("--max-iter",   type=int, default=1000)
    return p.parse_args()


def load_labels(tsv_path: str) -> dict:
    labels = {}
    with open(tsv_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line:
                continue
            parts = line.split("\t")
            if len(parts) < 2:
                continue
            labels[parts[0]] = parts[1]
    print(f"  Labels loaded: {len(labels)}")
    return labels


def load_fasta_sequences(fasta_path: str) -> dict:
    seqs = {}
    current_id = None
    current_seq = []
    with open(fasta_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith(">"):
                if current_id:
                    seqs[current_id] = "".join(current_seq).upper()
                current_id = line[1:].split()[0]
                current_seq = []
            else:
                current_seq.append(line)
    if current_id:
        seqs[current_id] = "".join(current_seq).upper()
    print(f"  Sequences loaded: {len(seqs)}")
    return seqs


def validate_sequence(seq: str) -> bool:
    return bool(seq) and set(seq) <= set("ATGC")


def main():
    args = parse_args()

    print("=== Gene Family Classifier Training ===")
    print(f"  Sequences : {args.sequences}")
    print(f"  Labels    : {args.labels}")
    print(f"  Output    : {args.output}")

    # 1. Load data
    print("\n[1] Loading data...")
    label_map = load_labels(args.labels)
    seq_map   = load_fasta_sequences(args.sequences)

    # 2. Match and filter
    print("\n[2] Matching sequences to labels...")
    ids, seqs, labs = [], [], []
    skipped_invalid, skipped_no_label = 0, 0

    for sid, seq in seq_map.items():
        if sid not in label_map:
            skipped_no_label += 1
            continue
        if not validate_sequence(seq):
            skipped_invalid += 1
            continue
        ids.append(sid)
        seqs.append(seq)
        labs.append(label_map[sid])

    print(f"  Matched: {len(ids)}  |  no label: {skipped_no_label}  |  invalid DNA: {skipped_invalid}")

    # 3. Filter rare classes
    from collections import Counter
    counts = Counter(labs)
    keep_labels = {lb for lb, n in counts.items() if n >= args.min_samples}
    filtered = [(s, l) for s, l in zip(seqs, labs) if l in keep_labels]
    seqs_f, labs_f = zip(*filtered)
    print(f"  After min_samples={args.min_samples} filter: {len(seqs_f)} samples, {len(keep_labels)} classes")

    # 4. Generate DNABERT-2 embeddings
    print("\n[3] Loading DNABERT-2...")
    from app.services.dnabert_service import load_model, generate_embedding, is_loaded
    load_model()
    if not is_loaded():
        print("ERROR: DNABERT-2 failed to load. Cannot generate embeddings.")
        sys.exit(1)

    print(f"[4] Generating embeddings for {len(seqs_f)} sequences...")
    embeddings = []
    t0 = time.time()
    for i, seq in enumerate(seqs_f):
        emb = generate_embedding(seq)
        embeddings.append(emb)
        if (i + 1) % 100 == 0:
            print(f"  {i+1}/{len(seqs_f)} done ({round(time.time()-t0, 1)}s)")

    X = np.array(embeddings, dtype=np.float32)
    y = np.array(labs_f)
    print(f"  Embedding matrix: {X.shape}")

    # 5. Train / evaluate
    print("\n[5] Training classifier...")
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import LabelEncoder, StandardScaler
    from sklearn.pipeline import Pipeline
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score, classification_report

    le = LabelEncoder()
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
    acc = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred,
                                   target_names=le.classes_, output_dict=True)

    print(f"\n  Test accuracy : {acc:.4f}")
    print(f"  Classes       : {len(le.classes_)}")

    # 6. Save artifact
    os.makedirs(os.path.dirname(args.output), exist_ok=True)
    artifact = {
        "model": clf,
        "label_classes": list(le.classes_),
        "version": "1.0",
        "n_train": len(X_train),
        "n_classes": len(le.classes_),
    }
    joblib.dump(artifact, args.output)
    print(f"\n[6] Model saved → {args.output}")

    # Save eval report
    eval_path = args.output.replace(".pkl", "_eval.json")
    eval_data = {
        "accuracy": round(acc, 4),
        "n_train": len(X_train),
        "n_test": len(X_test),
        "n_classes": len(le.classes_),
        "classification_report": report,
    }
    with open(eval_path, "w") as f:
        json.dump(eval_data, f, indent=2)
    print(f"   Eval report  → {eval_path}")
    print("\n=== Training complete ===")


if __name__ == "__main__":
    main()
