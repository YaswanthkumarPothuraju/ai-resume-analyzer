# AI-Powered Resume Analyzer & HR Bulk Screening https://ai-resume-analyzer-delta-pink-93.vercel.app/

An evidence-grounded resume compatibility tool that compares candidate PDFs against a job description. The backend uses FastAPI and SQLAlchemy, while the React frontend provides individual and bulk-screening workflows.

> **Decision-support principle:** The system does not automatically reject or hire candidates and displays unavailable evidence or insufficient information instead of inventing a score.

## Features

- PDF text extraction with page-level text-density checks and Tesseract OCR fallback
- Tech-symbol-preserving text cleanup and section-aware resume chunking
- Job-description requirement parsing with deterministic regex fallback
- Candidate requirements assessed with Found, Needs verification, or Not evidenced status
- Deterministic compatibility breakdown:
  - Skills: 40%
  - Experience: 25%
  - Keyword and context: 15%
  - Education: 10%
  - Readability and structure: 10%
- Bulk screening of up to 20 PDF resumes
- SQLite by default, with PostgreSQL available through `DATABASE_URL`
- Optional Google Gemini BYOK analysis
- Session retrieval and cascade deletion

## Technology

- Backend: FastAPI, SQLAlchemy, Pydantic
- Frontend: React 18, Vite
- Extraction: PyMuPDF, Tesseract
- Embeddings: built-in NumPy hashing by default; optional sentence-transformers for higher-quality semantic embeddings
- Database: SQLite or PostgreSQL
- Testing: pytest and FastAPI TestClient

## Project Structure

```text
ai-resume-analyzer/
├── backend/
│   ├── requirements.txt
│   └── app/
│       ├── api/routes/
│       ├── core/
│       ├── db/
│       ├── schemas/
│       └── services/
├── frontend/
│   ├── package.json
│   ├── vite.config.js
│   └── src/
├── tests/
├── .env.example
└── README.md
```

## Windows Setup

### Prerequisites

- Python 3.11 or 3.12
- Node.js 20 LTS and npm
- Tesseract OCR for scanned PDF fallback
- PostgreSQL only if you choose the PostgreSQL database option

Run all project commands from the repository root unless stated otherwise.

### 1. Configure the backend

```powershell
cd Y:\Projects\ai-resume-analyzer
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r backend\requirements.txt
Copy-Item .env.example .env
```

The default `.env.example` uses SQLite and creates `data\resume_analyzer.db` automatically when run from the repository root.

The lightweight default embedding implementation is used when Sentence Transformers is not installed. To enable the optional Sentence Transformers model locally, install `backend\requirements-embeddings.txt` after the base requirements. Vercel deploys use the lightweight default to stay within the serverless bundle-size limit.

For PostgreSQL, replace `DATABASE_URL` in `.env` with:

```text
DATABASE_URL=postgresql+psycopg://postgres:YOUR_PASSWORD@localhost:5432/resume_analyzer_db
```

If Tesseract is not in your system `PATH`, set `TESSERACT_CMD` in `.env`.

### 2. Start the backend

```powershell
.\.venv\Scripts\Activate.ps1
python -m uvicorn app.main:app --app-dir backend --reload --host 127.0.0.1 --port 8000
```

- Health: http://127.0.0.1:8000/api/v1/health
- Swagger: http://127.0.0.1:8000/docs

### 3. Start the frontend

In a second terminal:

```powershell
cd Y:\Projects\ai-resume-analyzer\frontend
npm install
npm run dev
```

Open http://localhost:5173.

To use a backend hosted at a different URL, set `VITE_API_BASE_URL` before starting Vite:

```powershell
$env:VITE_API_BASE_URL="https://your-api.example.com/api/v1"
npm run dev
```

## API

- `GET /api/v1/health`
- `POST /api/v1/analyze`
- `POST /api/v1/bulk-screen`
- `GET /api/v1/sessions/{session_id}`
- `DELETE /api/v1/sessions/{session_id}`

`/analyze` and `/bulk-screen` accept a Gemini API key through the `X-LLM-API-Key` header. The key is used for the request and is not persisted.

## Tests

```powershell
.\.venv\Scripts\python.exe -m pytest tests/test_api.py -v
```

The test suite forces `DATABASE_URL=sqlite:///./test_app.db` and should not require a running PostgreSQL server.

## Build the frontend

```powershell
cd Y:\Projects\ai-resume-analyzer\frontend
npm run build
```

Generated output is written to `frontend/dist` and ignored by Git.

## Deploy to Vercel

The root `vercel.json` configures the frontend and FastAPI backend as Vercel Services, routing `/api/*` to the backend and other paths to the frontend. Vercel Services may need to be enabled for your account.

1. Push this repository to GitHub and import it as a project in Vercel with the **repository root** as the project root.
2. Set `VITE_API_BASE_URL` to `/api/v1` for the frontend service so browser requests use the same deployment's `/api/*` routes.
3. Configure `APP_ENV=production` and set `DATABASE_URL` to a managed PostgreSQL database for persistent production data. The local SQLite database is not durable across serverless instances.
4. Deploy. The health endpoint should be available at `/api/v1/health`.

The Gemini API key is supplied by each user through the UI and is sent only in the `X-LLM-API-Key` request header. Do not put personal API keys in Git or frontend build variables. OCR for scanned PDFs also requires a Tesseract executable in the runtime; Vercel does not provide the Windows executable configured for local development.
