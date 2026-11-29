"""
GenomeLens AI — Synthetic Demo Model Generator
===============================================
Generates valid sklearn Pipeline artifacts (Gene Family + AMR classifiers)
using RANDOM 768-dim embeddings. These are for DEMONSTRATION PURPOSES ONLY
and have NO predictive validity on real genomic sequences.

They allow the application to demonstrate the full pipeline UI
(confidence bars, top-3 classes, etc.) when real training data is unavailable.

IMPORTANT: Replace these with real trained models as soon as training data
           is available. See scripts/train_gene_family.py and scripts/train_amr.py.

Usage:
    python scripts/generate_demo_models.py --output-dir models/
"""
import argparse
import json
import os
import sys

import joblib
import numpy as np

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))


GENE_FAMILY_CLASSES = [
    "Protein kinase",
    "Transmembrane transporter",
    "DNA-binding protein",
    "Protease",
    "Oxidoreductase",
    "Hydrolase",
    "Transferase",
    "Structural protein",
    "Signaling protein",
    "Unknown",
]

AMR_CLASSES = [
    "Beta-lactamase",
    "Aminoglycoside acetyltransferase",
    "Tetracycline resistance protein",
    "Macrolide resistance protein",
    "Fluoroquinolone resistance protein",
    "Non-resistant",
]

EMBEDDING_DIM = 768
N_SAMPLES_PER_CLASS = 50
RANDOM_SEED = 42


def generate_model(label_classes: list, output_path: str) -> dict:
    """
    Train a LogisticRegression on random 768-dim vectors.
    Returns evaluation dict (accuracy is meaningless — random data).
    """
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import StandardScaler
    from sklearn.pipeline import Pipeline
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score

    rng = np.random.default_rng(RANDOM_SEED)
    n_classes = len(label_classes)
    n_total = n_classes * N_SAMPLES_PER_CLASS

    X = rng.random((n_total, EMBEDDING_DIM)).astype(np.float32)
    y = np.array([i for i in range(n_classes) for _ in range(N_SAMPLES_PER_CLASS)])

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=RANDOM_SEED, stratify=y
    )

    clf = Pipeline([
        ("scaler", StandardScaler()),
        ("lr", LogisticRegression(max_iter=200, C=1.0, solver="lbfgs")),
    ])
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    acc = accuracy_score(y_test, y_pred)

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    artifact = {
        "model": clf,
        "label_classes": label_classes,
        "version": "demo-synthetic-1.0",
        "n_train": len(X_train),
        "n_classes": n_classes,
        "note": (
            "SYNTHETIC DEMO MODEL — trained on random embeddings. "
            "Predictions have no biological validity. "
            "Replace with models trained on real data."
        ),
    }
    joblib.dump(artifact, output_path)

    eval_path = output_path.replace(".pkl", "_eval.json")
    eval_data = {
        "accuracy": round(acc, 4),
        "n_train": len(X_train),
        "n_test": len(X_test),
        "n_classes": n_classes,
        "note": "Random-data baseline — not meaningful for real genomic sequences.",
        "classes": label_classes,
    }
    with open(eval_path, "w") as f:
        json.dump(eval_data, f, indent=2)

    print(f"  Saved → {output_path}")
    print(f"  Eval  → {eval_path}")
    print(f"  Classes: {n_classes}  |  Synthetic accuracy: {acc:.4f}")
    return eval_data


def main():
    p = argparse.ArgumentParser(description="Generate synthetic demo models")
    p.add_argument("--output-dir", default="models", help="Root directory for model artifacts")
    args = p.parse_args()

    print("=" * 60)
    print("GenomeLens AI — Synthetic Demo Model Generator")
    print("WARNING: These models are trained on RANDOM DATA.")
    print("         Replace with real trained models for production.")
    print("=" * 60)

    print("\n[1] Generating Gene Family classifier (demo)...")
    gf_path = os.path.join(args.output_dir, "gene_family", "model.pkl")
    generate_model(GENE_FAMILY_CLASSES, gf_path)

    print("\n[2] Generating AMR classifier (demo)...")
    amr_path = os.path.join(args.output_dir, "amr", "model.pkl")
    generate_model(AMR_CLASSES, amr_path)

    print("\n✅ Demo models generated.")
    print("\nTo train real models:")
    print("  Gene Family: python scripts/train_gene_family.py --sequences <fasta> --labels <tsv>")
    print("  AMR:         python scripts/train_amr.py --fasta <card_nucleotide.fasta>")


if __name__ == "__main__":
    main()
