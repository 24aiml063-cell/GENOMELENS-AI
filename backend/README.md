# GenomeLens AI — Backend

FastAPI backend for the GenomeLens AI genomic sequence exploration platform.
Research and educational prototype — NOT a clinical diagnostic tool.

---

## Quick Start (Local)

```bash
# 1. Create and activate virtual environment
python -m venv venv
source venv/bin/activate       # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Copy and configure environment
cp .env.example .env           # edit DATABASE_URL if needed

# 4. Start the API
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

API docs:  http://localhost:8000/docs
Health:    http://localhost:8000/health

---

## Quick Start (Docker)

```bash
# 1. Copy env file
cp .env.example .env

# 2. Build and start FastAPI + PostgreSQL
docker-compose up --build

# 3. In a separate terminal — run database migrations
docker-compose exec api alembic upgrade head
```

API available at: http://localhost:8000

---

## Run Tests

```bash
python -m pytest tests/ -v
```

All 68 tests pass. Tests use SQLite in-memory for DB tests — no PostgreSQL needed.

---

## Run Alembic Migrations (PostgreSQL)

```bash
# Locally (requires PostgreSQL running)
alembic upgrade head

# Via Docker
docker-compose exec api alembic upgrade head
```

---

## Train Classifiers (requires datasets)

### Gene Family Classifier
```bash
# Download UniProtKB / Swiss-Prot FASTA + TSV annotations first
python scripts/train_gene_family.py \
    --sequences data/processed/gene_family_sequences.fasta \
    --labels    data/processed/gene_family_labels.tsv \
    --output    models/gene_family/model.pkl
```

### AMR Classifier
```bash
# Download CARD nucleotide FASTA first from https://card.mcmaster.ca/download
python scripts/train_amr.py \
    --fasta   data/raw/card_nucleotide.fasta \
    --output  models/amr/model.pkl
```

---

## Build FAISS Index (requires NCBI RefSeq data)

```bash
# Download NCBI RefSeq FASTA first from https://ftp.ncbi.nlm.nih.gov/refseq/
python scripts/build_faiss_index.py \
    --fasta             data/raw/refseq_sample.fasta \
    --output-index      faiss/index/index.faiss \
    --output-metadata   faiss/metadata/metadata.json
```

---

## Switch Frontend to Live Mode

1. Start this backend: `uvicorn app.main:app --reload`
2. Edit `frontend/.env`:
   ```
   APP_MODE=live
   BACKEND_URL=http://localhost:8000
   ```
3. Restart Streamlit: `streamlit run frontend/app.py`

---

## Project Structure

```
backend/
├── app/
│   ├── main.py                    FastAPI app + startup + CORS
│   ├── core/
│   │   ├── config.py              Settings via .env
│   │   └── logging.py             Structured logging
│   ├── api/v1/
│   │   ├── router.py              Route registration
│   │   ├── analyze.py             POST /api/v1/analyze
│   │   ├── similarity.py          POST /api/v1/similarity
│   │   ├── stats.py               GET  /api/v1/stats
│   │   ├── variants.py            POST /api/v1/variants/compare
│   │   ├── explainability.py      POST /api/v1/explainability
│   │   └── reports.py             GET  /api/v1/reports/{id}
│   ├── schemas/                   Pydantic request/response models
│   ├── models/                    SQLAlchemy ORM models
│   ├── db/                        DB engine, session, Alembic migrations
│   └── services/
│       ├── fasta_service.py       DNA validation
│       ├── dnabert_service.py     DNABERT-2 loading + embedding
│       ├── embedding_service.py   Embedding wrapper with validation
│       ├── gene_family_service.py Gene Family classifier
│       ├── amr_service.py         AMR classifier
│       ├── faiss_service.py       FAISS build/load/search
│       ├── variant_service.py     Positional diff + prediction comparison
│       ├── explainability_service.py  Attention-based token importance
│       ├── report_service.py      PDF generation (ReportLab)
│       └── analysis_service.py    Full pipeline orchestrator
├── scripts/
│   ├── train_gene_family.py       Offline Gene Family classifier training
│   ├── train_amr.py               Offline AMR classifier training
│   └── build_faiss_index.py       Offline FAISS index builder
├── tests/                         68 tests — all passing
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
├── pytest.ini
└── .env.example
```

---

## Phase Status

| Phase | Description | Status | Tests |
|---|---|---|---|
| 1 | FastAPI skeleton, config, health, routing | ✅ | 8 |
| 2 | FASTA validation, /analyze | ✅ | 6 |
| 3 | DNABERT-2 real loading + embedding | ✅ | 10 |
| 4 | Gene Family + AMR classifiers + training scripts | ✅ | 6 |
| 5 | FAISS build/load/search + index script | ✅ | 8 |
| 6 | AMR (included in Phase 4) | ✅ | — |
| 7 | Variant prediction comparison + Explainability | ✅ | 16 |
| 8 | PostgreSQL + Alembic + persistence + real stats | ✅ | 7 |
| 9 | PDF report generation + /reports endpoint | ✅ | 7 |
| 10 | Docker + frontend switchover + final test run | ✅ | 68 total |

---

## Disclaimer

GenomeLens AI is a research and educational prototype.
It is NOT a medical diagnostic or clinical decision-support system.
All model predictions are preliminary and should not be used for clinical purposes.
