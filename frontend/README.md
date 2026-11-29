# GenomeLens AI — Frontend

AI-Assisted Genomic Sequence Exploration Platform  
**Version:** 0.1.0 — Foundation Stage  
**Stack:** Python · Streamlit · Plotly

---

## Quick Start

```bash
# 1. Create and activate a virtual environment
python -m venv venv
source venv/bin/activate        # Windows: venv\Scripts\activate

# 2. Install dependencies
pip install -r frontend/requirements.txt

# 3. Copy environment file
cp frontend/.env.example frontend/.env

# 4. Run the app
streamlit run frontend/app.py
```

Open your browser at: **http://localhost:8501**

---

## Folder Structure

```
frontend/
├── app.py                     # Main entry point
├── config.py                  # App-wide configuration
├── requirements.txt
├── .env.example
├── .streamlit/
│   └── config.toml            # Streamlit theme
├── components/
│   └── ui.py                  # Reusable UI components
├── pages/
│   ├── dashboard.py
│   ├── upload_analyze.py
│   ├── sequence_analysis.py
│   ├── similarity_search.py
│   ├── variant_comparison.py
│   ├── reports.py
│   └── about.py
├── services/
│   └── mock_service.py        # Mock data layer (replace with FastAPI calls)
└── utils/
    └── fasta_utils.py         # FASTA parsing and validation
```

---

## Current Status (Month 1 — Foundation)

| Feature | Status |
|---|---|
| Streamlit navigation | ✅ Complete |
| Dashboard with metrics | ✅ Complete |
| FASTA upload | ✅ Complete |
| FASTA parsing & validation | ✅ Complete |
| Sequence statistics | ✅ Complete |
| Nucleotide composition chart | ✅ Complete |
| Analysis progress UI | ✅ Complete |
| Gene Family result card | ✅ UI ready — model not connected |
| AMR result card | ✅ UI ready — model not connected |
| Similarity search table | ✅ UI ready — FAISS not connected |
| Variant comparison | ✅ Local diff working — prediction comparison needs model |
| Reports page | ✅ UI ready — download coming after backend |
| About page | ✅ Complete |

---

## Connecting the Real Backend (Month 2 onwards)

Each function in `services/mock_service.py` maps to a FastAPI endpoint.

| Mock function | FastAPI endpoint |
|---|---|
| `run_analysis()` | `POST /api/v1/analyze` |
| `get_similarity_results()` | `POST /api/v1/similarity` |
| `compare_variants()` | Already local — no backend needed |
| `get_dashboard_stats()` | `GET /api/v1/stats` |

Replace each function body with a `requests.post(BACKEND_URL + "/api/v1/...")` call.

---

## Environment Variables

| Variable | Default | Description |
|---|---|---|
| `BACKEND_URL` | `http://localhost:8000` | FastAPI backend URL |
| `APP_MODE` | `demo` | `demo` = mock data, `live` = real backend |

---

## Disclaimer

GenomeLens AI is intended for **research and educational purposes** and is
**not** a clinical diagnostic or medical decision-support system.
