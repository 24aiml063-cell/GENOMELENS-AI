"""
GenomeLens AI — Complete Data Preparation + Training Pipeline
=============================================================
Handles:
  1. Gene Family: UniProtKB protein sequences → synthetic CDS → DNABERT-2 embeddings → classifier
  2. AMR: CARD nucleotide FASTA → DNABERT-2 embeddings → classifier
  3. FAISS: CARD sequences used as reference index

Run:
    cd backend/
    python scripts/prepare_and_train_all.py
"""
import os, sys, json, time, re
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))

# ─────────────────────────────────────────────────────────────
# Config
# ─────────────────────────────────────────────────────────────
RAW_DIR   = "data/raw"
MODEL_DIR = "models"
FAISS_DIR = "faiss"

UNIPROT_FASTA  = os.path.join(RAW_DIR, "swissprot_sample.fasta")
UNIPROT_TSV    = os.path.join(RAW_DIR, "uniprot_families.tsv")
CARD_FASTA     = os.path.join(RAW_DIR, "card_nucleotide.fasta")

GF_MODEL_PATH  = os.path.join(MODEL_DIR, "gene_family", "model.pkl")
AMR_MODEL_PATH = os.path.join(MODEL_DIR, "amr", "model.pkl")
FAISS_INDEX    = os.path.join(FAISS_DIR, "index", "index.faiss")
FAISS_META     = os.path.join(FAISS_DIR, "metadata", "metadata.json")

MIN_SAMPLES_GF  = 5
MIN_SAMPLES_AMR = 5
MAX_SEQ_LEN     = 2048   # chars; DNABERT-2 truncates at 512 tokens anyway
MAX_GF_SEQS     = 400    # ~10 min on CPU (1.5s/seq × 400 ÷ parallelism)
MAX_AMR_SEQS    = 400    # ~10 min on CPU

# Standard genetic code for back-translation
CODON_TABLE = {
    'A': 'GCC', 'R': 'CGC', 'N': 'AAC', 'D': 'GAC', 'C': 'TGC',
    'Q': 'CAG', 'E': 'GAG', 'G': 'GGC', 'H': 'CAC', 'I': 'ATC',
    'L': 'CTG', 'K': 'AAG', 'M': 'ATG', 'F': 'TTC', 'P': 'CCC',
    'S': 'AGC', 'T': 'ACC', 'W': 'TGG', 'Y': 'TAC', 'V': 'GTG',
    '*': 'TAA',
}
VALID_AA = set(CODON_TABLE.keys()) - {'*'}


def protein_to_dna(protein_seq: str) -> str:
    """Back-translate protein to synthetic CDS using most common E. coli codons."""
    dna = ""
    for aa in protein_seq.upper():
        if aa in CODON_TABLE:
            dna += CODON_TABLE[aa]
        # skip unknown amino acids
    return dna


# ─────────────────────────────────────────────────────────────
# Step 1: Parse UniProtKB FASTA + TSV → Gene Family dataset
# ─────────────────────────────────────────────────────────────

def load_uniprot_families(tsv_path: str) -> dict:
    """Returns {accession: family_label} from UniProtKB TSV."""
    families = {}
    with open(tsv_path, encoding="utf-8") as f:
        next(f)  # skip header
        for line in f:
            parts = line.strip().split("\t")
            if len(parts) < 2:
                continue
            acc    = parts[0].strip()
            family = parts[1].strip()
            if family:
                # Simplify family name: take first part before comma
                label = family.split(",")[0].strip()
                # Shorten very long labels
                if len(label) > 60:
                    label = label[:60]
                families[acc] = label
    print(f"  Loaded {len(families)} UniProtKB family annotations")
    return families


def parse_uniprot_fasta(fasta_path: str, families: dict):
    """Parse FASTA, back-translate protein → DNA, match to family labels."""
    sequences, labels = [], []
    current_acc = None
    current_seq = []
    skipped = 0

    with open(fasta_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith(">"):
                if current_acc and current_seq:
                    protein = "".join(current_seq)
                    if current_acc in families:
                        dna = protein_to_dna(protein)
                        if len(dna) >= 30:  # at least 10 codons
                            sequences.append(dna[:MAX_SEQ_LEN])
                            labels.append(families[current_acc])
                    else:
                        skipped += 1
                # Extract accession from header like >sp|A0A009IHW8|ABTIR...
                parts = line[1:].split("|")
                current_acc = parts[1] if len(parts) >= 2 else parts[0].split()[0]
                current_seq = []
            else:
                current_seq.append(line)

    # Last record
    if current_acc and current_seq and current_acc in families:
        protein = "".join(current_seq)
        dna = protein_to_dna(protein)
        if len(dna) >= 30:
            sequences.append(dna[:MAX_SEQ_LEN])
            labels.append(families[current_acc])

    print(f"  Parsed {len(sequences)} sequences with family labels ({skipped} skipped — no label)")
    return sequences, labels


def filter_classes(sequences, labels, min_samples):
    counts = Counter(labels)
    keep   = {lb for lb, n in counts.items() if n >= min_samples}
    pairs  = [(s, l) for s, l in zip(sequences, labels) if l in keep]
    if not pairs:
        return [], []
    seqs_f, labs_f = zip(*pairs)
    print(f"  After min_samples={min_samples}: {len(seqs_f)} sequences, {len(keep)} classes")
    return list(seqs_f), list(labs_f)


# ─────────────────────────────────────────────────────────────
# Step 2: Parse CARD FASTA → AMR dataset
# ─────────────────────────────────────────────────────────────

def parse_card_fasta(fasta_path: str, label_field: int = 5):
    """Parse CARD nucleotide FASTA. Label = pipe-delimited field at label_field index."""
    seqs, labs = [], []
    current_label = None
    current_seq   = []
    valid = set("ATGC")

    with open(fasta_path, encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if line.startswith(">"):
                if current_label and current_seq:
                    seq = "".join(current_seq).upper()
                    if seq and set(seq) <= valid and len(seq) >= 30:
                        seqs.append(seq[:MAX_SEQ_LEN])
                        labs.append(current_label)
                parts = line[1:].split("|")
                if len(parts) > label_field:
                    current_label = parts[label_field].strip() or "Unknown"
                else:
                    current_label = "Unknown"
                current_seq = []
            else:
                current_seq.append(line)

    if current_label and current_seq:
        seq = "".join(current_seq).upper()
        if seq and set(seq) <= valid and len(seq) >= 30:
            seqs.append(seq[:MAX_SEQ_LEN])
            labs.append(current_label)

    print(f"  CARD: {len(seqs)} valid nucleotide sequences")
    return seqs, labs


# ─────────────────────────────────────────────────────────────
# Step 3: Generate embeddings
# ─────────────────────────────────────────────────────────────

def embed_sequences(sequences, label=""):
    from app.services.dnabert_service import generate_embedding, is_loaded
    if not is_loaded():
        print("  ERROR: DNABERT-2 not loaded!")
        sys.exit(1)

    embeddings = []
    t0 = time.time()
    for i, seq in enumerate(sequences):
        emb = generate_embedding(seq)
        if emb is None:
            emb = [0.0] * 768  # fallback (shouldn't happen if model loaded)
        embeddings.append(emb)
        if (i + 1) % 100 == 0:
            elapsed = round(time.time() - t0, 1)
            eta = round((time.time() - t0) / (i + 1) * (len(sequences) - i - 1), 0)
            print(f"  {label} {i+1}/{len(sequences)} embedded ({elapsed}s elapsed, ~{int(eta)}s remaining)")

    print(f"  {label} embedding complete — {len(embeddings)} vectors in {round(time.time()-t0,1)}s")
    return embeddings


# ─────────────────────────────────────────────────────────────
# Step 4: Train classifier
# ─────────────────────────────────────────────────────────────

def train_classifier(embeddings, labels, output_path, name):
    import numpy as np
    import joblib
    from sklearn.linear_model import LogisticRegression
    from sklearn.preprocessing import LabelEncoder, StandardScaler
    from sklearn.pipeline import Pipeline
    from sklearn.model_selection import train_test_split
    from sklearn.metrics import accuracy_score, classification_report

    X  = np.array(embeddings, dtype=np.float32)
    le = LabelEncoder()
    y  = le.fit_transform(labels)

    X_train, X_test, y_train, y_test = train_test_split(
        X, y, test_size=0.2, random_state=42, stratify=y
    )

    clf = Pipeline([
        ("scaler", StandardScaler()),
        ("lr", LogisticRegression(max_iter=1000, C=1.0, solver="lbfgs")),
    ])
    print(f"  Training {name} classifier on {len(X_train)} samples...")
    clf.fit(X_train, y_train)

    y_pred = clf.predict(X_test)
    acc    = accuracy_score(y_test, y_pred)
    report = classification_report(y_test, y_pred,
                                   target_names=le.classes_, output_dict=True)

    print(f"  {name} test accuracy: {acc:.4f}  ({len(le.classes_)} classes)")

    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    artifact = {
        "model":         clf,
        "label_classes": list(le.classes_),
        "version":       "1.0-real",
        "n_train":       len(X_train),
        "n_classes":     len(le.classes_),
    }
    joblib.dump(artifact, output_path)

    eval_path = output_path.replace(".pkl", "_eval.json")
    with open(eval_path, "w") as f:
        json.dump({
            "accuracy":                round(acc, 4),
            "n_train":                 len(X_train),
            "n_test":                  len(X_test),
            "n_classes":               len(le.classes_),
            "classification_report":   report,
        }, f, indent=2)

    print(f"  Saved → {output_path}")
    print(f"  Eval  → {eval_path}")
    return acc, list(le.classes_)


# ─────────────────────────────────────────────────────────────
# Step 5: Build FAISS index from CARD sequences
# ─────────────────────────────────────────────────────────────

def build_faiss_from_card(card_seqs, card_labs):
    import numpy as np
    from app.services.dnabert_service import generate_embedding
    import app.core.config as cfg
    cfg.settings.FAISS_INDEX_PATH    = FAISS_INDEX
    cfg.settings.FAISS_METADATA_PATH = FAISS_META

    print(f"  Building FAISS index from {len(card_seqs)} CARD sequences...")
    embeddings = []
    metadata   = []
    t0 = time.time()
    for i, (seq, lab) in enumerate(zip(card_seqs, card_labs)):
        emb = generate_embedding(seq)
        if emb is None:
            continue
        embeddings.append(emb)
        metadata.append({
            "sequence_id": f"CARD_{i:05d}",
            "annotation":  lab,
        })
        if (i + 1) % 100 == 0:
            print(f"  FAISS embed {i+1}/{len(card_seqs)} ({round(time.time()-t0,1)}s)")

    from app.services.faiss_service import build_index
    build_index(embeddings, metadata)
    print(f"  FAISS index built — {len(embeddings)} vectors → {FAISS_INDEX}")


# ─────────────────────────────────────────────────────────────
# MAIN
# ─────────────────────────────────────────────────────────────

def main():
    print("=" * 65)
    print("GenomeLens AI — Data Preparation & Training Pipeline")
    print("=" * 65)

    # Load DNABERT-2 once
    print("\n[0] Loading DNABERT-2...")
    from app.services.dnabert_service import load_model, is_loaded
    load_model()
    if not is_loaded():
        print("ERROR: DNABERT-2 failed to load. Check internet connection.")
        sys.exit(1)
    print("  DNABERT-2 ready ✓")

    # ── Gene Family ───────────────────────────────────────────
    print("\n[1] Gene Family Classifier")
    print("  Loading UniProtKB family annotations...")
    families = load_uniprot_families(UNIPROT_TSV)
    print("  Parsing UniProtKB FASTA + back-translating protein → DNA...")
    gf_seqs, gf_labs = parse_uniprot_fasta(UNIPROT_FASTA, families)
    gf_seqs, gf_labs = filter_classes(gf_seqs, gf_labs, MIN_SAMPLES_GF)

    if not gf_seqs:
        print("  WARNING: No gene family data after filtering. Skipping.")
    else:
        # Cap sequences for reasonable CPU training time
        if len(gf_seqs) > MAX_GF_SEQS:
            # Take first MAX_GF_SEQS sequences that still have >= MIN_SAMPLES_GF per class
            from collections import defaultdict
            import random
            random.seed(42)
            # Shuffle to get variety
            combined = list(zip(gf_seqs, gf_labs))
            random.shuffle(combined)
            # Pick at most MAX_GF_SEQS total, ensuring each class has at least MIN_SAMPLES_GF
            by_class = defaultdict(list)
            for s, l in combined:
                by_class[l].append(s)
            # First pass: take MIN_SAMPLES_GF per class (up to cap)
            gf_seqs, gf_labs = [], []
            per_class_min = MIN_SAMPLES_GF
            for lab, seqs in by_class.items():
                take = seqs[:per_class_min]
                gf_seqs.extend(take)
                gf_labs.extend([lab] * len(take))
                if len(gf_seqs) >= MAX_GF_SEQS:
                    break
            print(f"  Capped to {len(gf_seqs)} sequences ({len(set(gf_labs))} classes)")

        print(f"  Embedding {len(gf_seqs)} gene family sequences...")
        gf_embs = embed_sequences(gf_seqs, "GF")
        train_classifier(gf_embs, gf_labs, GF_MODEL_PATH, "Gene Family")

    # ── AMR ───────────────────────────────────────────────────
    print("\n[2] AMR Classifier")
    card_seqs, card_labs = parse_card_fasta(CARD_FASTA, label_field=5)
    card_seqs, card_labs = filter_classes(card_seqs, card_labs, MIN_SAMPLES_AMR)

    if not card_seqs:
        print("  WARNING: No AMR data after filtering. Skipping.")
    else:
        if len(card_seqs) > MAX_AMR_SEQS:
            card_seqs = card_seqs[:MAX_AMR_SEQS]
            card_labs = card_labs[:MAX_AMR_SEQS]
            print(f"  Capped to {MAX_AMR_SEQS} AMR sequences")

        print(f"  Embedding {len(card_seqs)} AMR sequences...")
        amr_embs = embed_sequences(card_seqs, "AMR")
        train_classifier(amr_embs, card_labs, AMR_MODEL_PATH, "AMR")

        # ── FAISS index from CARD ─────────────────────────────
        print("\n[3] FAISS Similarity Index (from CARD sequences)")
        # Use already-computed AMR embeddings for FAISS (avoid re-embedding)
        import numpy as np
        from app.services.faiss_service import build_index
        import app.core.config as cfg
        cfg.settings.FAISS_INDEX_PATH    = FAISS_INDEX
        cfg.settings.FAISS_METADATA_PATH = FAISS_META
        faiss_meta = [
            {"sequence_id": f"CARD_{i:05d}", "annotation": lab}
            for i, lab in enumerate(card_labs)
        ]
        build_index(amr_embs, faiss_meta)
        print(f"  FAISS index ready — {len(amr_embs)} vectors")

    print("\n" + "=" * 65)
    print("✅ Training complete!")
    print("=" * 65)
    print("\nRestart the backend to load the new models:")
    print("  uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload")


if __name__ == "__main__":
    main()
