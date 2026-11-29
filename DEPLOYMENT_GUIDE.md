# GenomeLens AI — Deployment Guide

**Last Updated:** 2026-11-29

---

## Overview

GenomeLens AI has two independently runnable components:

| Component | Technology | Default Port |
|---|---|---|
| Backend API | FastAPI + Uvicorn | 8000 |
| Frontend | Streamlit | 8501 |
| Database | PostgreSQL 15 | 5432 |

---

## Prerequisites

| Requirement | Minimum version |
|---|---|
| Python | 3.11+ |
| Docker Desktop | Any recent version (for Docker deployment) |
| PostgreSQL | 15 (or use Docker) |
| Internet access | Required for DNABERT-2 download from HuggingFace |

---

## Option A — Docker Compose (Recommended)

This starts PostgreSQL + FastAPI backend together.

### 1. Clone the repository

```bash
git clone https://github.com/24aiml063-cell/GENOMELENS-AI.git
cd "GENOMELENS AI"
```

### 2. Configure environment

```bash
# Copy the template
cp backend/.env.example backend/.env

# Edit as needed (default values work for local Docker):
# DATABASE_URL=postgresql://genomelens:genomelens@db:5432/genomelens_db
# DNABERT_MODEL_NAME=zhihan1996/DNABERT-2-117M
# DEVICE=auto
# FAISS_INDEX_PATH=./faiss/index/index.faiss
# FAISS_METADATA_PATH=./faiss/metadata/metadata.json
# TOP_K=5
```

### 3. Set up model artifacts

**Option A — Use synthetic demo models (immediate, no training data needed):**
```bash
cd backend/
python scripts/generate_demo_models.py --output-dir models/
python scripts/generate_demo_index.py --n-sequences 200
```

**Option B — Train real models (requires external datasets):**
```bash
# See MODEL_TRAINING_REPORT.md for dataset download instructions
python scripts/train_gene_family.py --sequences data/raw/swissprot.fasta --labels data/raw/gene_family_labels.tsv
python scripts/train_amr.py --fasta data/raw/card_nucleotide.fasta
python scripts/build_faiss_index.py --fasta data/raw/refseq_sample.fasta
```

### 4. Apply database migrations

The Docker Compose stack will start PostgreSQL automatically.  
After the `db` service is healthy, apply migrations:

```bash
cd backend/
# Wait for PostgreSQL to start, then:
docker-compose exec api alembic upgrade head
# OR run locally if psycopg2 is installed:
alembic upgrade head
```

### 5. Start the full stack

```bash
cd backend/
docker-compose up --build
```

The API will be available at: `http://localhost:8000`  
API documentation: `http://localhost:8000/docs`  
Health check: `http://localhost:8000/health`

### 6. Start the Streamlit frontend

In a separate terminal:
```bash
cd "GENOMELENS AI/frontend"

# Copy and configure frontend environment
cp .env.example .env
# Set APP_MODE=live and BACKEND_URL=http://localhost:8000

pip install -r requirements.txt
streamlit run app.py
```

Frontend available at: `http://localhost:8501`

---

## Option B — Local Development (Without Docker)

### 1. Backend setup

```bash
cd backend/

# Create virtual environment
python -m venv venv
venv\Scripts\activate   # Windows
source venv/bin/activate  # Linux/macOS

# Install dependencies
pip install -r requirements.txt

# Configure
cp .env.example .env
# Update DATABASE_URL to point to your local PostgreSQL

# Apply migrations
alembic upgrade head

# Generate demo models if real models not available
python scripts/generate_demo_models.py
python scripts/generate_demo_index.py

# Start the API
uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

### 2. Frontend setup

```bash
cd frontend/

pip install -r requirements.txt

cp .env.example .env
# Set:
# APP_MODE=live
# BACKEND_URL=http://localhost:8000

streamlit run app.py
```

---

## Environment Variables Reference

### Backend (`backend/.env`)

| Variable | Default | Description |
|---|---|---|
| `APP_ENV` | `development` | Environment name |
| `APP_HOST` | `0.0.0.0` | Uvicorn bind host |
| `APP_PORT` | `8000` | Uvicorn port |
| `DATABASE_URL` | `postgresql://genomelens:genomelens@localhost:5432/genomelens_db` | PostgreSQL connection string |
| `DNABERT_MODEL_NAME` | `zhihan1996/DNABERT-2-117M` | HuggingFace model identifier |
| `MODEL_DIR` | `./models` | Root dir for classifier artifacts |
| `DEVICE` | `auto` | `auto` / `cpu` / `cuda` |
| `FAISS_INDEX_PATH` | `./faiss/index/index.faiss` | FAISS binary index |
| `FAISS_METADATA_PATH` | `./faiss/metadata/metadata.json` | FAISS metadata JSON |
| `TOP_K` | `5` | Number of similarity results to return |
| `MAX_SEQUENCE_LENGTH` | `10000` | Maximum accepted nucleotide length |
| `CORS_ORIGINS` | `http://localhost:8501` | Comma-separated allowed origins |

### Frontend (`frontend/.env`)

| Variable | Default | Description |
|---|---|---|
| `APP_MODE` | `demo` | `demo` (mock data) or `live` (real backend) |
| `BACKEND_URL` | `http://localhost:8000` | FastAPI backend URL |

---

## Running Tests

```bash
cd backend/
pytest tests/ -v
```

Expected: **100 tests, all passing**.

Tests use SQLite in-memory and synthetic model artifacts — no live PostgreSQL or internet required (except `test_dnabert_service.py` which loads the model from HuggingFace cache).

---

## Troubleshooting

| Problem | Solution |
|---|---|
| `DNABERT-2 load failed` | Internet required for first download; verify HuggingFace Hub is accessible |
| `Gene Family model not found` | Run `python scripts/generate_demo_models.py` to create demo models |
| `FAISS index not found` | Run `python scripts/generate_demo_index.py` |
| `DB unavailable` in stats | PostgreSQL not running; start with `docker-compose up db` |
| `psycopg2.OperationalError` | Check `DATABASE_URL` in `.env`; verify PostgreSQL credentials |
| `422 Unprocessable Entity` | Sequence contains characters other than A, T, G, C |
| `connection refused on :8000` | Backend not running; start with `uvicorn app.main:app --reload` |
| Streamlit shows mock data | `APP_MODE` is `demo`; set to `live` in `frontend/.env` |
| PDF download fails | Ensure `APP_MODE=live` and backend is running; re-run analysis to get a valid `analysis_id` |

---

## Security Notes

- Never commit `.env` files to version control (they are in `.gitignore`)
- The default PostgreSQL password `genomelens` is for development only — change for any internet-facing deployment
- The API serves as a research tool only; do not expose publicly without authentication
- All predictions are labelled as research estimates; the disclaimer is printed in every PDF report
