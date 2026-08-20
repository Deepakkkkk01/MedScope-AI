# MedScope 2.0: Biomedical GenAI Research Assistant

MedScope 2.0 is an evidence-grounded biomedical research assistant that transforms natural-language clinical/biomedical queries into citation-backed syntheses using live PubMed data, MedCPT semantic retrieval, neural cross-encoder reranking, local SLM inference, and an interactive React dashboard.

---

## 🌟 Key Capabilities

1. **Biomedical Concept & MeSH Expansion**: Automatically maps clinical inquiries to standard MeSH terms, disease conditions, interventions, and synonyms to generate precision PubMed boolean queries.
2. **NCBI PubMed E-Utilities Retrieval**: Live async fetching of candidate PMIDs (`esearch`) and XML parsing (`efetch`) with structured sections (Background, Methods, Results, Conclusions), authors, publication dates, and DOI resolution.
3. **Structured Evidence Extraction**: Automatically parses study designs (Meta-Analyses, RCTs, Cohorts), sample sizes ($n$), primary outcomes, endpoints, and evidence strength grades.
4. **Dual-Stage MedCPT Neural Ranking**:
   - **Stage 1 (Bi-Encoder)**: Dense 768-dim vector cosine similarity using `ncbi/MedCPT-Query-Encoder` and `ncbi/MedCPT-Article-Encoder`.
   - **Stage 2 (Cross-Encoder)**: Neural pair reranking using `ncbi/MedCPT-Cross-Encoder` to produce calibrated relevance probabilities.
5. **Citation-Grounded SLM/LLM Synthesis**: Strict RAG prompting with verified `[PMID:XXXXXX]` citations embedded after every clinical claim.
6. **Interactive Glassmorphic Dashboard**:
   - **Interactive Citation Pills**: Clicking any `[PMID:XXXXXX]` pill highlights the study and opens the Citation Inspector.
   - **Comparative Evidence Matrix**: Side-by-side tabular synthesis of study designs, sample sizes, endpoints, and findings.
   - **Live Pipeline Tracker**: Step-by-step latency and candidate metrics.

---

## 🏗️ Architecture

```
User Biomedical Question
       │
       ▼
[1. Query & MeSH Expansion] ──────────► (PICO Concepts + MeSH Terms)
       │
       ▼
[2. NCBI PubMed Live API] ────────────► (30-40 Candidate Articles XML)
       │
       ▼
[3. Evidence Extraction] ─────────────► (Study Design, Sample Size n, Endpoints)
       │
       ▼
[4. MedCPT Bi-Encoder Search] ────────► (768-d Dense Semantic Filtering -> Top 15)
       │
       ▼
[5. MedCPT Neural Reranking] ─────────► (Cross-Encoder Relevance Scoring -> Top 6-8)
       │
       ▼
[6. Local SLM RAG Synthesis] ─────────► (Strict Prompt Grounding with [PMID:XXXXXX])
       │
       ▼
[7. React Interactive Dashboard] ─────► (Grounded Brief + Evidence Matrix + Citation Drawer)
```

---

## 🚀 Quick Start Guide

### 1. Backend Setup

```bash
# In the repository root
# Activate virtual environment
.\.venv\Scripts\activate

# Install backend dependencies
pip install -r backend/requirements.txt

# Launch FastAPI backend server
uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

The backend API will be available at `http://127.0.0.1:8000` with interactive Swagger docs at `http://127.0.0.1:8000/docs`.

### 2. Frontend Setup

```bash
# In another terminal window
cd frontend

# Install dependencies (if not already installed)
npm install

# Start Vite React development server
npm run dev
```

Open your browser at `http://localhost:5173`.

---

## ⚙️ Configuration (`backend/.env`)

| Variable | Description | Default |
| :--- | :--- | :--- |
| `NCBI_API_KEY` | Optional NCBI API key for higher rate limits (10 req/s) | `""` |
| `NCBI_EMAIL` | Contact email for NCBI E-Utilities compliance | `medscope.ai.research@gmail.com` |
| `MEDCPT_DEVICE` | Compute device (`cuda` or `cpu`) | `cuda` |
| `LLM_PROVIDER` | SLM Provider (`ollama`, `openai`, or deterministic fallback) | `ollama` |
| `OLLAMA_BASE_URL`| Ollama endpoint | `http://localhost:11434` |
| `OLLAMA_MODEL` | Local SLM model | `qwen2.5:7b-instruct` |

---

## 🧪 Testing

```bash
# Test backend query parsing and PubMed retrieval
.\.venv\Scripts\python.exe -c "from backend.app.services.query_parser import QueryParser; print(QueryParser.parse_query('efficacy of semaglutide in NASH'))"

# Verify full build
cd frontend && npm run build
```
