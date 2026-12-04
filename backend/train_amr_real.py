"""Run from backend/: python train_amr_real.py"""
import sys, os, json, time
sys.path.insert(0, '.')

# ── Build ARO -> AMR Gene Family lookup ──────────────────────
aro_map = {}
with open('data/raw/card_extracted/aro_index.tsv', encoding='utf-8') as f:
    next(f)
    for line in f:
        parts = line.strip().split('\t')
        if len(parts) >= 9:
            aro    = parts[0].strip()
            family = parts[8].strip()
            if family:
                aro_map[aro] = family.split(';')[0].strip()
print(f'ARO map: {len(aro_map)} entries')

# ── Parse CARD nucleotide FASTA ───────────────────────────────
seqs, labs = [], []
valid = set('ATGC')
cur_label, cur_seq = None, []

with open('data/raw/card_nucleotide.fasta', encoding='utf-8') as f:
    for line in f:
        line = line.strip()
        if line.startswith('>'):
            if cur_label and cur_seq:
                seq = ''.join(cur_seq).upper()
                if seq and set(seq) <= valid and len(seq) >= 30:
                    seqs.append(seq[:2048])
                    labs.append(cur_label)
            parts    = line[1:].split('|')
            aro      = next((p for p in parts if p.startswith('ARO:')), None)
            cur_label = aro_map.get(aro) if aro else None
            cur_seq  = []
        else:
            cur_seq.append(line)
    if cur_label and cur_seq:
        seq = ''.join(cur_seq).upper()
        if seq and set(seq) <= valid and len(seq) >= 30:
            seqs.append(seq[:2048])
            labs.append(cur_label)

from collections import Counter
c    = Counter(labs)
keep = {l for l, n in c.items() if n >= 10}  # raised from 5 to avoid 1-member classes
pairs = [(s, l) for s, l in zip(seqs, labs) if l in keep]
seqs_f, labs_f = zip(*pairs)
seqs_f = list(seqs_f)[:400]
labs_f = list(labs_f)[:400]
print(f'Dataset: {len(seqs_f)} seqs, {len(set(labs_f))} classes')

# ── DNABERT-2 ─────────────────────────────────────────────────
print('Loading DNABERT-2...')
from app.services.dnabert_service import load_model, generate_embedding, is_loaded
load_model()
assert is_loaded(), 'DNABERT-2 failed to load'
print('DNABERT-2 ready')

embeddings = []
t0 = time.time()

# Try loading cached embeddings to avoid re-running DNABERT-2
cache_path = 'data/raw/amr_embeddings_cache.npy'
labs_cache = 'data/raw/amr_labels_cache.json'
if os.path.exists(cache_path) and os.path.exists(labs_cache):
    import numpy as np
    embeddings = np.load(cache_path).tolist()
    with open(labs_cache) as f:
        labs_f = json.load(f)
    print(f'Loaded cached embeddings: {len(embeddings)} vectors')
else:
    for i, seq in enumerate(seqs_f):
        embeddings.append(generate_embedding(seq))
        if (i+1) % 100 == 0:
            print(f'  {i+1}/{len(seqs_f)} ({round(time.time()-t0,1)}s)')
    print(f'Embedding done in {round(time.time()-t0,1)}s')
    # Save cache
    import numpy as np
    np.save(cache_path, np.array(embeddings, dtype=np.float32))
    with open(labs_cache, 'w') as f:
        json.dump(list(labs_f), f)
    print('Embeddings cached.')

# ── Train classifier ─────────────────────────────────────────
import numpy as np, joblib
from sklearn.linear_model import LogisticRegression
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
from sklearn.metrics import accuracy_score

X  = np.array(embeddings, dtype=np.float32)
le = LabelEncoder()
y  = le.fit_transform(labs_f)

X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=0.2, random_state=42)  # no stratify — small dataset
clf = Pipeline([('sc', StandardScaler()), ('lr', LogisticRegression(max_iter=1000, C=1.0))])
print(f'Training on {len(X_tr)} samples...')
clf.fit(X_tr, y_tr)
acc = accuracy_score(y_te, clf.predict(X_te))
print(f'AMR accuracy: {acc:.4f} ({len(le.classes_)} classes)')

os.makedirs('models/amr', exist_ok=True)
joblib.dump({'model': clf, 'label_classes': list(le.classes_),
             'version': '1.0-real', 'n_train': len(X_tr), 'n_classes': len(le.classes_)},
            'models/amr/model.pkl')
with open('models/amr/model_eval.json', 'w') as f:
    json.dump({'accuracy': round(acc,4), 'n_train': len(X_tr),
               'n_test': len(X_te), 'n_classes': len(le.classes_)}, f, indent=2)
print('Saved -> models/amr/model.pkl')

# ── Build FAISS index ─────────────────────────────────────────
import app.core.config as cfg
cfg.settings.FAISS_INDEX_PATH    = 'faiss/index/index.faiss'
cfg.settings.FAISS_METADATA_PATH = 'faiss/metadata/metadata.json'
from app.services.faiss_service import build_index
meta = [{'sequence_id': f'CARD_{i:05d}', 'annotation': lab}
        for i, lab in enumerate(labs_f)]
build_index(embeddings, meta)
print(f'FAISS index built: {len(embeddings)} real CARD vectors')
print('\n=== ALL DONE ===')
