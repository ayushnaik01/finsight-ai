# FinSight AI — Backend (FastAPI)

The API for FinSight AI: market data (yfinance), AI thesis & comparison (Groq),
document intelligence (PyMuPDF → Sentence-Transformers → FAISS), RAG chat, and
the research diff engine.

## Requirements

- **Python 3.11 or 3.12** (recommended). The ML stack (`torch` via
  sentence-transformers, `faiss-cpu`) may not yet publish wheels for 3.13/3.14.
  Market-data and Groq features work on any Python; document RAG needs 3.11/3.12.

## Local setup

```bash
cd backend
python -m venv .venv
# Windows:  .venv\Scripts\activate
# macOS/Linux:  source .venv/bin/activate
pip install -r requirements.txt

cp .env.example .env   # then fill in your keys
uvicorn app.main:app --reload --port 8000
```

Open http://localhost:8000/docs for interactive API docs, and
http://localhost:8000/health for a readiness check.

### Run without auth (API testing only)

Set `AUTH_REQUIRED=false` in `.env` to bypass JWT verification and inject a demo
user. Never use this in production.

## Environment variables

See [`.env.example`](.env.example). Key ones:

| Variable                     | Purpose                                            |
| ---------------------------- | -------------------------------------------------- |
| `GROQ_API_KEY`               | Groq LLM access (thesis, compare, chat, diff)      |
| `SUPABASE_URL`               | Supabase project URL                               |
| `SUPABASE_SERVICE_ROLE_KEY`  | Server-side DB + storage (bypasses RLS)            |
| `SUPABASE_JWT_SECRET`        | Verifies incoming user JWTs (local HS256)          |
| `CORS_ORIGINS`               | Comma-separated allowed frontend origins           |
| `EMBEDDING_MODEL`            | Sentence-Transformers model id                     |

## Architecture

```
app/
├── main.py            # app factory: CORS, rate limiting, routers, error handling
├── config.py          # env-driven settings (pydantic-settings)
├── deps.py            # JWT auth dependency + slowapi rate limiter
├── models/schemas.py  # Pydantic request/response contract
├── routers/           # companies, research, documents, chat, compare, diff, watchlist
└── services/          # market_data, llm, prompts, pdf, embeddings, vectorstore, rag, ingest
```

Heavy ML libraries are imported lazily inside functions, so the app boots (and
the market-data/LLM endpoints work) even if `torch`/`faiss` aren't installed.

## Tests

```bash
pip install -r requirements-dev.txt
pytest -q
```

The suite covers ticker resolution, page-aware chunking, LLM-output coercion, and
the health endpoint — all pure-Python, so they run without the ML wheels.
