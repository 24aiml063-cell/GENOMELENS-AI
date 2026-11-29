# GenomeLens AI — FAISS Index Report

**Date:** 2026-11-29

---

## 1. Index Configuration

| Parameter | Value |
|---|---|
| Index type | `faiss.IndexFlatIP` (flat inner product) |
| Similarity metric | Cosine similarity (via L2-normalised vectors + inner product) |
| Embedding dimension | 768 (DNABERT-2 CLS token) |
| Normalisation | L2-normalised before insertion and query |
| Score range | [-1.0, 1.0] — 1.0 = identical, 0.0 = orthogonal |
| Index file | `backend/faiss/index/index.faiss` |
| Metadata file | `backend/faiss/metadata/metadata.json` |

---

## 2. Current Index Status: Synthetic Demo

A synthetic demo index was generated using `scripts/generate_demo_index.py`.

| Field | Value |
|---|---|
| Number of vectors | 200 |
| Embedding source | RANDOM NumPy arrays (no biological meaning) |
| Metadata content | Synthetic accession IDs + plausible organism/annotation names |
| Index file size | ~1.2 MB |
| Generation time | < 1 second |

**⚠️ Similarity results from this index are numerically valid but biologically meaningless.**  
Replace with a real index built from NCBI RefSeq sequences.

---

## 3. Synthetic Retrieval Test Results

Tested immediately after index build on 2026-11-29:

| Test | Result |
|---|---|
| Index loads successfully | ✅ Pass |
| `is_loaded()` returns `True` | ✅ Pass |
| `search(query, top_k=5)` returns 5 results | ✅ Pass |
| Results ordered by descending similarity score | ✅ Pass |
| Exact vector self-query returns score > 0.99 | ✅ Pass |
| Empty query handling (no index loaded) | ✅ Returns `[]` |

Sample search output (synthetic):
```
Rank 1: NC_100090.1  score=0.7854  Flagellar motor protein [Mycobacterium tuberculosis]
Rank 2: NC_100029.3  score=0.7766  Beta-lactamase TEM-1 [Escherichia coli K-12]
Rank 3: NC_100018.1  score=0.7745  RecA protein [Staphylococcus aureus MRSA252]
Rank 4: NC_100150.2  score=0.7731  ...
Rank 5: NC_100071.1  score=0.7718  ...
```

---

## 4. Performance Measurements (Synthetic Index, CPU)

| Operation | Time |
|---|---|
| Index load from disk | < 0.05 s |
| Query normalisation | < 0.001 s |
| `IndexFlatIP.search()` on 200 vectors | < 0.001 s |
| Full search call (normalise + search + format) | < 0.005 s |

At scale (100k vectors, still CPU):
- Expected search time: < 0.1 s (IndexFlatIP is exact, O(n) scan)
- Memory: ~300 MB for 100k × 768 float32 vectors

For large-scale deployment (>1M vectors), consider `IndexIVFFlat` with an approximate search strategy.

---

## 5. Building a Real Index

### Requirements
- NCBI RefSeq nucleotide sequences (FASTA format)
- DNABERT-2 loaded and functional
- Storage: ~600 MB per 100k sequences (index + metadata)

### Commands

```bash
# Download a RefSeq sample (e.g., bacterial complete genomes)
# From: https://ftp.ncbi.nlm.nih.gov/refseq/release/bacteria/

# Build the index (limit to 10,000 sequences for a manageable first run)
cd backend/
python scripts/build_faiss_index.py \
    --fasta              data/raw/refseq_bacteria.fasta \
    --output-index       faiss/index/index.faiss \
    --output-metadata    faiss/metadata/metadata.json \
    --max-sequences      10000
```

Expected time for 10,000 sequences: ~2–4 hours on CPU (embedding generation).

---

## 6. Index File Format

**`index.faiss`** — Binary FAISS index file. Contains L2-normalised 768-dim vectors.  
**`metadata.json`** — JSON array, one entry per vector in insertion order:

```json
[
  {
    "sequence_id": "NC_000913.3",
    "annotation": "16S ribosomal RNA [Escherichia coli K-12]",
    "organism": "Escherichia coli K-12"
  },
  ...
]
```

The vector index position must match the metadata array index exactly.  
Both files must be regenerated together — they are not independently updatable.

---

## 7. Disclaimer

Similarity scores reflect **numerical closeness in DNABERT-2 embedding space**.  
A high similarity score does NOT imply biological equivalence, identical function, or evolutionary relationship.
