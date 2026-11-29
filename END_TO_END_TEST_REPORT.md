# GenomeLens AI — End-to-End Test Report

**Date:** 2026-11-29  
**Environment:** Python 3.11.3 on Windows (win32)  
**Test runner:** pytest 8.3.3

---

## 1. Test Execution Summary

| Test File | Tests | Passed | Failed | Notes |
|---|---|---|---|---|
| `test_api_health.py` | 8 | 8 | 0 | Health, routing, analyze, stats, variants |
| `test_classifiers.py` | 6 | 6 | 0 | Gene Family + AMR with synthetic models |
| `test_db.py` | 7 | 7 | 0 | SQLite in-memory ORM verification |
| `test_dnabert_service.py` | 10 | 10 | 0 | DNABERT-2 loaded from HuggingFace cache |
| `test_explainability.py` | 9 | 9 | 0 | Attention-based token importance |
| `test_faiss_service.py` | 8 | 8 | 0 | FAISS build, load, search, retrieval |
| `test_fasta_service.py` | 6 | 6 | 0 | DNA validation |
| `test_reports.py` | 7 | 7 | 0 | PDF generation, endpoint, 404 |
| `test_variant_extended.py` | 7 | 7 | 0 | Positional diff, prediction compare |
| `test_integration.py` | 32 | 32 | 0 | End-to-end API integration (new) |
| **TOTAL** | **100** | **100** | **0** | |

**Execution time:** 16.62 seconds (all 100 tests)

---

## 2. End-to-End Workflow Coverage

### Full pipeline path tested:

```
POST /api/v1/analyze
  ├─ FASTA validation (fasta_service)         ✅ Tested
  ├─ DNABERT-2 embedding generation           ✅ Tested (model loaded via HuggingFace)
  ├─ Gene Family classification               ✅ Tested (synthetic model in classifier tests)
  ├─ AMR classification                       ✅ Tested (synthetic model in classifier tests)
  ├─ FAISS similarity search                  ✅ Tested (synthetic index in FAISS tests)
  ├─ Explainability (attention)               ✅ Tested
  ├─ DB persistence                           ✅ Tested (SQLite in-memory)
  └─ AnalyzeResponse schema returned          ✅ Tested
```

### Additional workflow paths:

```
POST /api/v1/variants/compare                 ✅ Tested (7 cases)
POST /api/v1/similarity                       ✅ Tested
POST /api/v1/explainability                   ✅ Tested
GET  /api/v1/stats                            ✅ Tested
GET  /api/v1/reports/{id}                     ✅ Tested (404/503 for unknown IDs)
GET  /health                                  ✅ Tested
GET  /docs                                    ✅ Tested
```

---

## 3. Test Scenarios Covered

| Scenario | Test | Result |
|---|---|---|
| Valid FASTA input (short) | `test_valid_sequence_passes` | ✅ |
| Valid FASTA input (long) | `test_long_sequence_accepted` | ✅ |
| Invalid nucleotide characters | `test_invalid_chars_rejected` | ✅ |
| Empty sequence | `test_empty_sequence_rejected` | ✅ |
| Multiple different sequences | `test_multiple_different_sequences` | ✅ |
| Identical sequences — no diff | `test_no_diff_identical` | ✅ |
| Single-position variant | `test_single_diff` | ✅ |
| Multiple positions different | `test_multiple_diffs` | ✅ |
| Different-length sequence pair | `test_different_length_sequences` | ✅ |
| Invalid reference in variant compare | `test_invalid_reference_rejected` | ✅ |
| include_predictions=True flag | `test_include_predictions_flag` | ✅ |
| Missing model artifacts (graceful) | `test_not_loaded_returns_not_connected` | ✅ |
| Missing FAISS index (graceful) | `test_not_loaded_returns_empty` | ✅ |
| DB unavailable (graceful) | `test_counts_after_insert` / stats fallback | ✅ |
| Unknown analysis_id → 404 or 503 | `test_unknown_id_returns_404_or_503` | ✅ |
| Missing required fields | `test_missing_sequence_id_field` | ✅ |
| PDF generation (non-empty bytes) | `test_pdf_non_empty` | ✅ |
| PDF contains disclaimer | `test_disclaimer_in_pdf` | ✅ |
| Explainability tokens/scores same length | `test_tokens_scores_same_length` | ✅ |
| FAISS exact vector self-query ≈ 1.0 | `test_identical_query_gives_high_score` | ✅ |
| FAISS scores ordered descending | `test_ranks_are_ordered` | ✅ |
| DNABERT-2 embedding deterministic | `test_embedding_deterministic` | ✅ |
| DNABERT-2 dim = 768 | `test_embedding_correct_dimension` | ✅ |
| Different sequences → different embeddings | `test_different_sequences_give_different_embeddings` | ✅ |

---

## 4. Limitations

| Limitation | Detail |
|---|---|
| PostgreSQL not tested in CI | test_db.py uses SQLite in-memory substitute |
| Real model predictions not tested | Classifier tests use synthetic random-data models |
| Real FAISS index not tested | FAISS tests use synthetic random-vector index |
| DNABERT-2 test requires internet | Model loaded from HuggingFace Hub; fails without network |
| Docker Compose not tested | No Docker Desktop available in this environment |
| Frontend Streamlit tests | Not included (Streamlit requires browser-level testing) |

---

## 5. Test Infrastructure

```ini
# pytest.ini
[pytest]
asyncio_mode = auto
asyncio_default_fixture_loop_scope = function
```

Tests use `fastapi.testclient.TestClient` for all API endpoint tests — no live server needed.  
Database tests use `sqlalchemy.create_engine("sqlite:///:memory:")` — no PostgreSQL needed.  
Classifier tests inject synthetic sklearn Pipeline artifacts via `tmp_path_factory`.  
FAISS tests build in-memory synthetic indexes via `faiss.IndexFlatIP`.
