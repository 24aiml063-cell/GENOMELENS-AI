"""
GenomeLens AI — Improved Gene Family Training
==============================================
Strategy: Group detailed family names into ~15 broad biological categories.
More samples per class → significantly better accuracy.

Run from backend/:
    python train_gene_family_improved.py
"""
import sys, os, json, time, re
sys.path.insert(0, '.')

UNIPROT_FASTA = 'data/raw/swissprot_sample.fasta'
UNIPROT_TSV   = 'data/raw/uniprot_families.tsv'
GF_MODEL_PATH = 'models/gene_family/model.pkl'
MAX_SEQS      = 1500   # Total sequences — increase for better accuracy if time allows
MAX_SEQ_LEN   = 2048
CACHE_EMB     = 'data/raw/gf_embeddings_cache.npy'
CACHE_LABS    = 'data/raw/gf_labels_cache.json'

# ── Broad category mapping ────────────────────────────────────
# Maps keywords in family names → 15 broad biological categories
BROAD_CATEGORIES = [
    ("Kinase",          ["kinase", "phosphotransferase"]),
    ("Protease",        ["protease", "peptidase", "proteinase", "subtilase"]),
    ("Transporter",     ["transporter", "permease", "carrier", "channel", "pump", "ABC"]),
    ("Oxidoreductase",  ["oxidoreductase", "dehydrogenase", "reductase", "oxidase", "peroxidase"]),
    ("Hydrolase",       ["hydrolase", "esterase", "lipase", "phosphatase", "amidase"]),
    ("Transferase",     ["transferase", "acetyltransferase", "methyltransferase", "glycosyltransferase"]),
    ("DNA binding",     ["DNA-binding", "helicase", "topoisomerase", "gyrase", "recombinase"]),
    ("RNA binding",     ["RNA-binding", "ribonuclease", "RNase", "ribosomal"]),
    ("Receptor",        ["receptor", "sensor", "G-protein"]),
    ("Structural",      ["structural", "collagen", "keratin", "actin", "tubulin", "fibronectin"]),
    ("Immune",          ["immunoglobulin", "antibody", "lectin", "defensin", "interleukin"]),
    ("Chaperone",       ["chaperone", "heat shock", "HSP", "DnaK", "GroEL"]),
    ("Ligase",          ["ligase", "synthetase", "ubiquitin"]),
    ("Lyase",           ["lyase", "decarboxylase", "synthase", "isomerase"]),
    ("Other",           []),   # catch-all
]


def map_to_broad(family_name: str) -> str:
    """Map a detailed family name to one of 15 broad categories."""
    name_lower = family_name.lower()
    for category, keywords in BROAD_CATEGORIES[:-1]:  # exclude Other
        for kw in keywords:
            if kw.lower() in name_lower:
                return category
    return "Other"


# ── Codon table for back-translation ─────────────────────────
CODON_TABLE = {
    'A': 'GCC', 'R': 'CGC', 'N': 'AAC', 'D': 'GAC', 'C': 'TGC',
    'Q': 'CAG', 'E': 'GAG', 'G': 'GGC', 'H': 'CAC', 'I': 'ATC',
    'L': 'CTG', 'K': 'AAG', 'M': 'ATG', 'F': 'TTC', 'P': 'CCC',
    'S': 'AGC', 'T': 'ACC', 'W': 'TGG', 'Y': 'TAC', 'V': 'GTG',
}


def protein_to_dna(protein_seq: str) -> str:
    return "".join(CODON_TABLE.get(aa.upper(), "") for aa in protein_seq)


# ── Load UniProtKB data ───────────────────────────────────────
print("=" * 60)
print("Gene Family Training — Broad Category Strategy")
print("=" * 60)

print("\n[1] Loading UniProtKB family annotations...")
raw_families = {}
with open(UNIPROT_TSV, encoding='utf-8') as f:
    next(f)
    for line in f:
        parts = line.strip().split('\t')
        if len(parts) >= 2 and parts[1].strip():
            raw_families[parts[0].strip()] = parts[1].strip().split(',')[0].strip()
print(f"  Loaded {len(raw_families)} annotations")

# Map to broad categories
broad_families = {acc: map_to_broad(fam) for acc, fam in raw_families.items()}

from collections import Counter
cat_counts = Counter(broad_families.values())
print("\n  Broad category distribution:")
for cat, n in sorted(cat_counts.items(), key=lambda x: -x[1]):
    print(f"    {cat:20s} {n:5d}")

print("\n[2] Parsing UniProtKB FASTA + back-translating...")
seqs, labs = [], []
cur_acc, cur_seq = None, []

with open(UNIPROT_FASTA, encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line.startswith('>'):
            if cur_acc and cur_seq and cur_acc in broad_families:
                dna = protein_to_dna("".join(cur_seq))
                if len(dna) >= 30:
                    seqs.append(dna[:MAX_SEQ_LEN])
                    labs.append(broad_families[cur_acc])
            parts   = line[1:].split('|')
            cur_acc = parts[1] if len(parts) >= 2 else parts[0].split()[0]
            cur_seq = []
        else:
            cur_seq.append(line)
    if cur_acc and cur_seq and cur_acc in broad_families:
        dna = protein_to_dna("".join(cur_seq))
        if len(dna) >= 30:
            seqs.append(dna[:MAX_SEQ_LEN])
            labs.append(broad_families[cur_acc])

print(f"  Parsed {len(seqs)} sequences across {len(set(labs))} categories")

# ── Stratified cap: up to MAX_SEQS total, balanced across categories ──
from collections import defaultdict
import random
random.seed(42)

by_cat = defaultdict(list)
for s, l in zip(seqs, labs):
    by_cat[l].append(s)

# Determine per-class limit
n_classes    = len(by_cat)
per_class    = MAX_SEQS // n_classes
per_class    = max(per_class, 10)   # at least 10 per class

print(f"\n  Sampling up to {per_class} per class ({n_classes} classes)...")
seqs_f, labs_f = [], []
for cat, cat_seqs in by_cat.items():
    random.shuffle(cat_seqs)
    take = cat_seqs[:per_class]
    seqs_f.extend(take)
    labs_f.extend([cat] * len(take))

# Shuffle combined
combined = list(zip(seqs_f, labs_f))
random.shuffle(combined)
seqs_f, labs_f = zip(*combined)
seqs_f, labs_f = list(seqs_f), list(labs_f)

print(f"  Final dataset: {len(seqs_f)} sequences, {len(set(labs_f))} classes")
cat_dist = Counter(labs_f)
for cat, n in sorted(cat_dist.items(), key=lambda x: -x[1]):
    print(f"    {cat:20s} {n:4d}")

# ── DNABERT-2 embeddings ──────────────────────────────────────
print(f"\n[3] Generating embeddings...")

if os.path.exists(CACHE_EMB) and os.path.exists(CACHE_LABS):
    import numpy as np
    cached_embs  = np.load(CACHE_EMB).tolist()
    with open(CACHE_LABS) as f:
        cached_labs = json.load(f)
    # Check if cache matches current dataset
    if len(cached_embs) == len(seqs_f) and cached_labs == labs_f:
        embeddings = cached_embs
        print(f"  Using cached embeddings: {len(embeddings)} vectors")
    else:
        print("  Cache mismatch — re-embedding...")
        os.remove(CACHE_EMB)
        os.remove(CACHE_LABS)
        embeddings = None
else:
    embeddings = None

if embeddings is None:
    from app.services.dnabert_service import load_model, generate_embedding, is_loaded
    print("  Loading DNABERT-2...")
    load_model()
    assert is_loaded(), "DNABERT-2 failed to load"

    embeddings = []
    t0 = time.time()
    for i, seq in enumerate(seqs_f):
        embeddings.append(generate_embedding(seq))
        if (i+1) % 100 == 0:
            elapsed = round(time.time()-t0, 1)
            remaining = round((time.time()-t0)/(i+1) * (len(seqs_f)-i-1), 0)
            print(f"  {i+1}/{len(seqs_f)} ({elapsed}s elapsed, ~{int(remaining)}s left)")

    print(f"  Done in {round(time.time()-t0,1)}s")
    import numpy as np
    np.save(CACHE_EMB, np.array(embeddings, dtype=np.float32))
    with open(CACHE_LABS, 'w') as f:
        json.dump(labs_f, f)
    print("  Embeddings cached for future runs")

# ── Train classifier ──────────────────────────────────────────
print("\n[4] Training classifier...")
import numpy as np, joblib
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score, classification_report

X  = np.array(embeddings, dtype=np.float32)
le = LabelEncoder()
y  = le.fit_transform(labs_f)

X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42, stratify=y)

clf = Pipeline([
    ('scaler', StandardScaler()),
    ('lr', LogisticRegression(max_iter=2000, C=1.0, solver='lbfgs')),
])
print(f"  Training on {len(X_tr)} samples, {len(le.classes_)} classes...")
clf.fit(X_tr, y_tr)

y_pred = clf.predict(X_te)
acc    = accuracy_score(y_te, y_pred)
report = classification_report(y_te, y_pred, target_names=le.classes_, output_dict=True)

print(f"\n  ✅ Gene Family accuracy: {acc:.4f} ({len(le.classes_)} classes)")
print(f"\n  Per-class results:")
for cls in le.classes_:
    r = report.get(cls, {})
    print(f"    {cls:20s}  P={r.get('precision',0):.2f}  R={r.get('recall',0):.2f}  F1={r.get('f1-score',0):.2f}")

# ── Save ─────────────────────────────────────────────────────
os.makedirs('models/gene_family', exist_ok=True)
joblib.dump({
    'model':         clf,
    'label_classes': list(le.classes_),
    'version':       '2.0-real-broad',
    'n_train':       len(X_tr),
    'n_classes':     len(le.classes_),
}, GF_MODEL_PATH)

with open(GF_MODEL_PATH.replace('.pkl', '_eval.json'), 'w') as f:
    json.dump({
        'accuracy':              round(acc, 4),
        'n_train':               len(X_tr),
        'n_test':                len(X_te),
        'n_classes':             len(le.classes_),
        'strategy':              'broad_categories',
        'classification_report': report,
    }, f, indent=2)

print(f"\n  Saved → {GF_MODEL_PATH}")
print("\n=== DONE — restart backend to load new model ===")
