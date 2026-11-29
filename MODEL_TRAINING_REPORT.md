# GenomeLens AI — Model Training Report

**Date:** 2026-11-29  
**Status:** Synthetic demo models trained and deployed; real models blocked on external dataset acquisition.

---

## 1. Model Architecture

Both classifiers share the same design:

```
DNABERT-2 (frozen) ──► 768-dim CLS embedding ──► StandardScaler ──► LogisticRegression
```

- **Foundation model:** `zhihan1996/DNABERT-2-117M` (117M parameters, Hugging Face)
- **Embedding:** 768-dimensional CLS-token vector from last encoder layer
- **Classifier:** `sklearn.pipeline.Pipeline(StandardScaler + LogisticRegression)`
- **Solver:** `lbfgs`, `max_iter=1000`, `C=1.0`
- **Split:** 80% train / 20% test, stratified

---

## 2. Gene Family Classifier

### 2.1 Intended Dataset

| Field | Value |
|---|---|
| Source | UniProtKB / Swiss-Prot |
| URL | https://www.uniprot.org/uniprotkb?query=reviewed:true |
| Format | FASTA (DNA coding sequences) + TSV (sequence_id → gene_family_label) |
| License | CC BY 4.0 |
| Acquisition status | **BLOCKED — dataset not downloaded** |

### 2.2 Intended Labels

Gene family categories to be derived from UniProtKB `gene_ontology` or `family` fields:
- Protein kinase
- Transmembrane transporter  
- DNA-binding protein
- Protease
- Oxidoreductase
- Hydrolase
- Transferase
- Structural protein
- Signaling protein
- Other / Unknown

### 2.3 Actual Status: Synthetic Demo Model

A synthetic demo model was generated using `scripts/generate_demo_models.py`.

| Field | Value |
|---|---|
| Model file | `backend/models/gene_family/model.pkl` |
| Eval file | `backend/models/gene_family/model_eval.json` |
| Training data | RANDOM 768-dim vectors (no biological meaning) |
| Number of classes | 10 |
| Training samples | 400 (40 per class) |
| Test accuracy | 0.08 (random-data baseline — meaningless) |
| Model version | `demo-synthetic-1.0` |

**⚠️ This model's predictions have no predictive validity for real DNA sequences.**  
Replace by running `scripts/train_gene_family.py` with real UniProtKB data.

---

## 3. AMR Classifier

### 3.1 Intended Dataset

| Field | Value |
|---|---|
| Source | CARD — Comprehensive Antibiotic Resistance Database |
| URL | https://card.mcmaster.ca/download |
| File | `nucleotide_fasta_protein_homolog_model.fasta` |
| Format | FASTA with pipe-delimited header containing AMR gene family at field index 5 |
| License | CC BY 4.0 |
| Acquisition status | **BLOCKED — dataset not downloaded** |

### 3.2 Intended Labels

AMR gene families from CARD, including:
- Beta-lactamase
- Aminoglycoside acetyltransferase
- Tetracycline resistance protein
- Macrolide resistance protein  
- Fluoroquinolone resistance protein
- Efflux pump
- Non-resistant

### 3.3 Actual Status: Synthetic Demo Model

| Field | Value |
|---|---|
| Model file | `backend/models/amr/model.pkl` |
| Eval file | `backend/models/amr/model_eval.json` |
| Training data | RANDOM 768-dim vectors (no biological meaning) |
| Number of classes | 6 |
| Training samples | 240 (40 per class) |
| Test accuracy | 0.22 (random-data baseline — meaningless) |
| Model version | `demo-synthetic-1.0` |

**⚠️ This model's AMR predictions are not medically or biologically valid.**  
Replace by running `scripts/train_amr.py` with real CARD data.

---

## 4. Steps to Train Real Models

### Step 1: Download datasets

```bash
# Gene Family — UniProtKB Swiss-Prot reviewed sequences
# Download from: https://www.uniprot.org/uniprotkb?query=reviewed:true&format=fasta
# Save FASTA to: backend/data/raw/swissprot.fasta
# Export annotations TSV (sequence_id TAB gene_family_label):
# Save to: backend/data/raw/gene_family_labels.tsv

# AMR — CARD nucleotide FASTA
# Download from: https://card.mcmaster.ca/download (Protein Homolog Model)
# Save to: backend/data/raw/card_nucleotide.fasta
```

### Step 2: Train Gene Family classifier

```bash
cd backend/
python scripts/train_gene_family.py \
    --sequences data/raw/swissprot.fasta \
    --labels    data/raw/gene_family_labels.tsv \
    --output    models/gene_family/model.pkl \
    --min-samples 10
```

### Step 3: Train AMR classifier

```bash
cd backend/
python scripts/train_amr.py \
    --fasta    data/raw/card_nucleotide.fasta \
    --output   models/amr/model.pkl \
    --min-samples 5
```

Both scripts generate `model.pkl` and `*_eval.json` with accuracy, F1, and per-class metrics.

---

## 5. Expected Real-World Performance

Based on published literature for DNABERT-based classifiers:

| Metric | Expected Range |
|---|---|
| Gene Family accuracy | 70–90% (depends on number of classes and dataset balance) |
| AMR detection accuracy | 80–95% (CARD datasets tend to be relatively clean) |
| Embedding generation time | 0.1–0.5s per sequence on CPU; <0.05s on GPU |

These are estimates from similar published pipelines and have NOT been experimentally verified in this project due to dataset unavailability.

---

## 6. Disclaimer

All model predictions are **preliminary computational estimates** for research and educational purposes.  
They are **NOT** clinical diagnoses, AMR confirmations, or pathogenicity assessments.
