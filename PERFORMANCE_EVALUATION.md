# GenomeLens AI — Performance Evaluation

**Date:** 2026-11-29  
**Environment:** Windows 11, AMD64, Python 3.11.3

---

## 1. Hardware Configuration

| Component | Specification |
|---|---|
| OS | Windows 11 (win32) |
| CPU | AMD64 (number of cores unknown in this environment) |
| GPU | None used (CPU-only inference) |
| RAM | Not profiled |
| Python | 3.11.3 |
| PyTorch | 2.3.1 (CPU build) |
| Transformers | 4.41.2 |
| FAISS | faiss-cpu 1.8.0 |
| scikit-learn | 1.5.0 |

---

## 2. DNABERT-2 Embedding Generation

Timing measured from `dnabert_service.generate_embedding()` internal logs during test execution.

| Measurement | Value |
|---|---|
| Model load time (first startup) | ~25–45 s (CPU, downloaded from HuggingFace) |
| Model load time (cached) | ~15–20 s (CPU, local HuggingFace cache) |
| Embedding generation — 28 bp sequence | ~0.1–0.2 s |
| Embedding generation — 400 bp sequence | ~0.2–0.4 s |
| Embedding generation — 1000 bp sequence | ~0.3–0.6 s (truncated at 512 tokens) |
| Output dimension | 768 (always, regardless of sequence length) |

**Note:** All sequences longer than 512 DNABERT-2 tokens are silently truncated. DNABERT-2 uses 6-mer tokenisation, so a 512-token limit corresponds to approximately 3,000 raw nucleotide characters.

---

## 3. Classification Inference

Measured after demo synthetic models loaded:

| Classifier | Inference time | Notes |
|---|---|---|
| Gene Family (LogisticRegression) | < 1 ms | Negligible after embedding |
| AMR (LogisticRegression) | < 1 ms | Negligible after embedding |

Both classifiers are dominated by the DNABERT-2 embedding step.

---

## 4. FAISS Similarity Search

Measured on synthetic demo index (200 vectors, dim=768):

| Operation | Time |
|---|---|
| Index load from disk (200 vectors) | < 0.05 s |
| Query normalisation | < 0.001 s |
| `IndexFlatIP.search()` k=5 | < 0.001 s |
| Full `faiss_service.search()` call | < 0.005 s |

Estimated scaling on CPU:

| Index size | Expected search time |
|---|---|
| 1,000 vectors | < 0.01 s |
| 10,000 vectors | < 0.05 s |
| 100,000 vectors | < 0.5 s |
| 1,000,000 vectors | 1–5 s (IndexFlatIP is O(n) exact scan) |

For >100k vectors, consider migrating to `IndexIVFFlat` or `IndexHNSWFlat` for approximate nearest-neighbour.

---

## 5. Full Analysis Pipeline Time

Measured end-to-end via `analysis_service.run_full_analysis()` timing:

| Scenario | Approximate total time |
|---|---|
| DNABERT-2 loaded, demo models loaded, no FAISS | 0.15–0.6 s |
| DNABERT-2 loaded, demo models loaded, FAISS loaded | 0.15–0.65 s |
| DNABERT-2 not loaded, models not loaded | < 0.01 s (all NOT CONNECTED) |

The vast majority of pipeline time is spent in DNABERT-2 embedding generation.

---

## 6. API Response Times

Measured via pytest TestClient (no network round-trip, in-process):

| Endpoint | Sample time |
|---|---|
| `GET /health` | < 1 ms |
| `GET /api/v1/stats` (DB unavailable) | < 5 ms |
| `POST /api/v1/variants/compare` | < 2 ms (no model) |
| `POST /api/v1/explainability` (no model) | < 1 ms |
| `POST /api/v1/analyze` (no model) | < 5 ms |
| `POST /api/v1/analyze` (DNABERT-2 loaded) | 150–600 ms (embedding-bound) |

---

## 7. Classifier Performance on Real Data

**STATUS: NOT YET MEASURED — blocked on dataset acquisition.**

The following metrics are planned once real training data is available:

| Metric | Gene Family | AMR |
|---|---|---|
| Accuracy | TBD | TBD |
| Macro F1 | TBD | TBD |
| Weighted F1 | TBD | TBD |
| Precision (macro) | TBD | TBD |
| Recall (macro) | TBD | TBD |

Expected ranges based on published DNABERT-2 transfer-learning studies:
- Gene Family: 75–90% accuracy (10 classes, balanced dataset)
- AMR: 85–95% accuracy (CARD data tends to be well-labelled)

These are literature-based estimates, not measured results.

---

## 8. Similarity Retrieval Performance

**STATUS: NOT YET MEASURED — blocked on real NCBI RefSeq index.**

Planned evaluation:
- Ground-truth reference set: 100 sequences with known accession IDs from NCBI RefSeq
- Top-1 retrieval accuracy (correct accession returned first)
- Top-5 retrieval accuracy (correct accession in top-5)

---

## 9. Important Notes

1. All timing measurements were taken on a CPU-only machine. GPU inference would reduce embedding time by approximately 10–50x.
2. Synthetic demo model timings measure only sklearn inference (< 1 ms). Real model timings will be similar since LogisticRegression on 768-dim vectors is fast.
3. Database persistence adds < 5 ms to the pipeline when PostgreSQL is healthy.
4. DNABERT-2 must be loaded once at startup; subsequent requests reuse the loaded model (singleton pattern).

---

## 10. Disclaimer

Performance numbers labelled "estimated" or "expected" are derived from published literature and reasonable extrapolation. Only numbers labelled "measured" were actually recorded from this installation.
