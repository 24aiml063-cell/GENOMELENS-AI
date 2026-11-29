# GenomeLens AI — Database Verification

**Date:** 2026-11-29

---

## 1. Database Technology

| Component | Value |
|---|---|
| Database | PostgreSQL 15 (via Docker or local install) |
| ORM | SQLAlchemy 2.0.30 (declarative Mapped[] API) |
| Migrations | Alembic 1.13.1 |
| Connection | `psycopg2-binary 2.9.9` |
| Session | `SessionLocal` via `get_db()` FastAPI dependency |

**Default connection string:**
```
postgresql://genomelens:genomelens@localhost:5432/genomelens_db
```

---

## 2. ORM Models

### 2.1 `sequences` table

| Column | Type | Constraints |
|---|---|---|
| `id` | VARCHAR(36) | PK, auto UUID |
| `sequence_id` | VARCHAR(255) | UNIQUE, NOT NULL, indexed |
| `sequence` | TEXT | NOT NULL |
| `length` | INTEGER | NOT NULL |
| `gc_content` | FLOAT | NOT NULL |
| `created_at` | DATETIME | auto-UTC |

### 2.2 `analyses` table

| Column | Type | Constraints |
|---|---|---|
| `id` | VARCHAR(36) | PK, auto UUID |
| `sequence_id` | VARCHAR(255) | NOT NULL, indexed |
| `status` | VARCHAR(50) | NOT NULL |
| `processing_time` | FLOAT | nullable |
| `created_at` | DATETIME | auto-UTC |

### 2.3 `predictions` table

| Column | Type | Constraints |
|---|---|---|
| `id` | VARCHAR(36) | PK, auto UUID |
| `analysis_id` | VARCHAR(36) | NOT NULL, indexed |
| `prediction_type` | VARCHAR(50) | NOT NULL (`gene_family` / `amr`) |
| `label` | VARCHAR(255) | NOT NULL |
| `confidence` | FLOAT | nullable |
| `model_version` | VARCHAR(50) | nullable |
| `created_at` | DATETIME | auto-UTC |

### 2.4 `similarity_results` table

| Column | Type | Constraints |
|---|---|---|
| `id` | VARCHAR(36) | PK, auto UUID |
| `analysis_id` | VARCHAR(36) | NOT NULL, indexed |
| `matched_sequence_id` | VARCHAR(255) | NOT NULL |
| `similarity_score` | FLOAT | NOT NULL |
| `rank` | INTEGER | NOT NULL |
| `created_at` | DATETIME | auto-UTC |

---

## 3. Migration Status

| Step | Status |
|---|---|
| `alembic.ini` configured | ✅ Complete |
| `migrations/env.py` configured | ✅ Complete (reads DATABASE_URL from Settings) |
| `migrations/versions/` | ✅ Contains `0001_initial.py` |
| Migration applied to live PostgreSQL | ⛔ BLOCKED — no live PostgreSQL in this environment |

### Applying the Migration

```bash
cd backend/

# 1. Ensure PostgreSQL is running (Docker or local)
docker-compose up db -d

# 2. Wait for healthy status, then run migration
alembic upgrade head

# 3. Verify tables were created
psql postgresql://genomelens:genomelens@localhost:5432/genomelens_db \
     -c "\dt"
```

Expected output:
```
            List of relations
 Schema |       Name        | Type  |   Owner   
--------+-------------------+-------+-----------
 public | analyses          | table | genomelens
 public | predictions       | table | genomelens
 public | sequences         | table | genomelens
 public | similarity_results| table | genomelens
```

---

## 4. Unit Test Verification (SQLite In-Memory)

All 7 database unit tests pass using SQLite in-memory:

```
tests/test_db.py::TestSequenceModel::test_insert_and_retrieve       PASSED
tests/test_db.py::TestSequenceModel::test_unique_sequence_id        PASSED
tests/test_db.py::TestAnalysisModel::test_insert                    PASSED
tests/test_db.py::TestPredictionModel::test_insert_gene_family      PASSED
tests/test_db.py::TestPredictionModel::test_insert_amr              PASSED
tests/test_db.py::TestSimilarityResultModel::test_insert            PASSED
tests/test_db.py::TestStatsQuery::test_counts_after_insert          PASSED
```

**Note:** SQLite in-memory substitution is used in CI/tests to avoid requiring a live PostgreSQL instance. The ORM code is identical for both backends.

---

## 5. Persistence Behavior

The analysis pipeline (`analysis_service.py`) persists:

1. **Sequence record** — `db.merge(seq)` (insert or update if sequence_id already exists)
2. **Analysis record** — `db.add(Analysis(...))`
3. **Prediction records** — one per classifier (gene_family, amr) if prediction ≠ "NOT CONNECTED"
4. **Similarity result records** — one per FAISS hit

Each persistence helper wraps in `try/except` with `db.rollback()` on failure — the analysis result is returned to the user even if DB persistence fails.

---

## 6. Stats Query

The `/api/v1/stats` endpoint queries:
```python
total_sequences  = db.query(Sequence).count()
total_analyses   = db.query(Analysis).count()
gene_families    = db.query(Prediction).filter(type == "gene_family").count()
amr_detections   = db.query(Prediction).filter(type == "amr").count()
```

Returns zeros and `status: "db_unavailable"` on connection failure — never crashes the API.
