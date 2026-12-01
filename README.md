# AI-Powered Resume Analyzer & HR Bulk Screening System

An evidence-grounded, explainable compatibility analyzer comparing candidate resumes against job descriptions using **FastAPI**, **SQLAlchemy (SQLite / PostgreSQL)**, a **pure-Python NumPy vector store**, **PyMuPDF + Tesseract OCR**, **Sentence Transformers (`all-MiniLM-L6-v2` with pure-Python hashing fallback)**, **RAG**, **Google Gemini (BYOK)**, and a **React (Vite)** frontend ready for **Vercel**.

> **Important Principle:** This system is strictly a **decision-support tool**. It never automatically rejects or hires candidates, and it never fabricates skills or compatibility scores when evidence is missing or insufficient.

---

## Implemented Features
- **PDF & OCR Extraction:** `PyMuPDF` text extraction with per-page `Tesseract OCR` fallback and extraction quality scoring.
- **NLP Preprocessing & Section Chunking:** Tech-symbol-preserving text cleaner (`C++`, `C#`, `.NET`) and section-aware overlapping chunker.
- **Pure-Python Vector Retrieval:** Session- and candidate-isolated cosine-similarity vector store (`numpy`) — zero C++ build tools required.
- **Evidence-Grounded RAG + BYOK Gemini:** Bring-Your-Own-Key Gemini adapter (`X-LLM-API-Key` header, never persisted to DB/logs) with deterministic keyword/alias fallback.
- **Deterministic Python ATS Scoring:** Weighted compatibility breakdown (`Skills 40%`, `Experience 25%`, `Keywords 15%`, `Education 10%`, `Readability 10%`) with explicit unavailable-score safeguards.
- **HR Bulk Screening:** Batch screening up to 20 PDFs against one JD with per-resume error isolation.
- **React 18 (Vite) UI:** Individual Analyzer, HR Bulk Dashboard, sample preview mode, and session cleanup.

---

## Folder Structure

```text
ai-resume-analyzer/
├── README.md
├── .gitignore
├── .env.example
├── AI_Resume_Analyzer_Complete_Guide.pdf
├── frontend/                  # React (Vite) Web UI (Vercel-ready)
│   ├── vercel.json
│   ├── package.json
│   ├── vite.config.js
│   ├── index.html
│   └── src/
│       ├── main.jsx
│       ├── App.jsx            # Navigation & backend health check
│       ├── styles/app.css
│       ├── api/client.js      # Fetch helpers for FastAPI REST endpoints
│       └── pages/
│           ├── IndividualPage.jsx
│           └── BulkPage.jsx
├── backend/
│   ├── requirements.txt
│   └── app/
│       ├── main.py            # FastAPI application + CORS + routers
│       ├── core/              # Configuration & security utilities
│       ├── db/                # PostgreSQL engine, ORM models, CRUD
│       ├── schemas/           # Pydantic request, response & LLM output schemas
│       ├── api/routes/        # REST API endpoints
│       └── services/          # PDF, OCR, NLP, JD, Matching, Embeddings, RAG, LLM, Scoring
└── tests/                     # Automated unit & integration tests
```

---

## Quick Start (Current Skeleton)

### 1. Prerequisites (Windows 11)
- **Python 3.11 or 3.12** (from [python.org](https://www.python.org/downloads/) with *Add python.exe to PATH* enabled)
- **Node.js 20 LTS & npm** (from [nodejs.org](https://nodejs.org/)) for the React frontend
- **Git**, **PostgreSQL 16+**, and **Tesseract OCR** (needed for upcoming phases)

### 2. Backend Setup
```powershell
cd C:\Users\yaswa\.gemini\antigravity\scratch\ai-resume-analyzer
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r backend\requirements.txt
copy .env.example .env
```

### 3. Run the FastAPI Server
```powershell
cd C:\Users\yaswa\.gemini\antigravity\scratch\ai-resume-analyzer\backend
..\.venv\Scripts\Activate.ps1
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
- Health endpoint: `http://127.0.0.1:8000/api/v1/health`
- Interactive Swagger UI: `http://127.0.0.1:8000/docs`

### 4. Setup & Run the React Frontend Locally
In a second terminal:
```powershell
cd C:\Users\yaswa\.gemini\antigravity\scratch\ai-resume-analyzer\frontend
npm install
npm run dev
```
Open `http://localhost:5173` in your browser and click **Check Backend Health** to verify React-to-FastAPI communication.

### 5. Run Automated Tests
```powershell
cd C:\Users\yaswa\.gemini\antigravity\scratch\ai-resume-analyzer
.\.venv\Scripts\python.exe -m pytest tests\test_api.py -v
```
