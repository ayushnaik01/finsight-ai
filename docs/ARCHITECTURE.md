# Architecture

FinSight AI is a monorepo with a **Next.js** frontend and a **FastAPI** backend,
backed by **Supabase** (Postgres + Auth + Storage) and powered by **Groq** for
LLM inference and a local **Sentence-Transformers + FAISS** stack for RAG.

## High-level diagram

```
Browser ──HTTPS──► Next.js 16 (Vercel) ──REST + JWT──► FastAPI (Render)
                        │                                   │
                        │ Auth/DB/Storage                   ├─ yfinance (market data)
                        ▼                                   ├─ Groq (LLM)
                   Supabase  ◄───── service role ───────────┤
              (Postgres+RLS, Auth, Storage)                 └─ PyMuPDF → ST embeddings → FAISS
```

## Request & auth flow

1. The user signs in through **Supabase Auth** in the browser; Supabase returns a JWT.
2. The Next.js **proxy** (`src/proxy.ts`) refreshes the session cookie on every
   request and redirects unauthenticated users to `/login`.
3. The typed API client (`src/lib/api.ts`) attaches the JWT as
   `Authorization: Bearer <token>` to every backend call.
4. FastAPI's `get_current_user` dependency verifies the token:
   - **Local HS256** using `SUPABASE_JWT_SECRET` (fast, no network), then
   - **API fallback** to Supabase `/auth/v1/user` (works for any signing algorithm), cached briefly.
5. The backend uses the **service-role** key for DB/storage and **scopes every
   query by `user_id`**; Postgres **RLS** is the second line of defense.

## Backend modules

| Module | Responsibility |
| ------ | -------------- |
| `services/market_data.py` | Resolve tickers (NSE `.NS` → BSE `.BO` → bare), fetch & normalize fundamentals, compute ROCE, in-memory TTL cache. |
| `services/llm.py` | Groq client; JSON-mode completions with retry/backoff and robust JSON extraction. |
| `services/prompts.py` | Institutional equity-research prompt library (thesis, compare, chat, diff). |
| `services/pdf.py` | PyMuPDF text extraction + page-aware overlapping chunking. |
| `services/embeddings.py` | Local Sentence-Transformers embeddings (L2-normalized). |
| `services/vectorstore.py` | Per-document FAISS `IndexFlatIP`, persisted to disk, cached. |
| `services/ingest.py` | Background pipeline: extract → chunk → embed → index → persist → status. |
| `services/rag.py` | Retrieve relevant chunks → grounded LLM answer with citations; rebuilds a missing index from DB. |

Heavy ML libraries (`torch`, `faiss`, `fitz`) are **lazy-imported inside
functions**, so the app boots and the market-data/LLM endpoints work even when
those wheels aren't installed (e.g. on newer Python versions).

## RAG pipeline

```
PDF ─► PyMuPDF extract (per page)
    ─► chunk (≈1000 chars, 150 overlap, never spanning a page → precise citations)
    ─► Sentence-Transformers embed (normalized)
    ─► FAISS IndexFlatIP (cosine via inner product), saved as {doc_id}.faiss
    ─► chunk text + page stored in Postgres (document_chunks)

Query ─► embed ─► FAISS top-k ─► fetch chunk text/pages ─► Groq answer + [p.X] citations
```

Because free-tier disk is ephemeral, `rag.ensure_index` transparently **rebuilds
the FAISS index from the chunk text stored in Postgres** if the file is missing.

### Research Diff

For each document, the diff engine runs several **diff-focused retrieval queries**
(risks, leverage, capital allocation, strategy, tone), collects the most relevant
chunks (budget-capped, in document order), and asks the LLM to produce a
structured comparison — far better than naively feeding the first few pages.

## Data model (`supabase/schema.sql`)

`profiles`, `companies` (shared cache), `research_reports`, `documents`,
`document_chunks` (embedding metadata), `chat_sessions`, `chat_messages`,
`comparison_reports`, `diff_reports`, and `watchlist`. Every user table has
`user_id` + an owner-only RLS policy; `companies` is read-only to authenticated
users and written by the backend service role.

## Frontend structure

- **App Router** with a `(dashboard)` route group sharing a sidebar/topbar shell.
- **Client pages** call the typed API client; server components only read the user.
- **Design system**: dark-only terminal theme (Tailwind v4 tokens), tabular-mono
  numerics, shadcn-style primitives. Export-to-PDF uses print styles (`.no-print`,
  `.print-surface`).

## Key design decisions

- **Lazy ML imports** for boot resilience and graceful degradation.
- **Local embeddings (free)** instead of a paid embedding API.
- **Per-document FAISS index** keeps retrieval scoped and citations exact.
- **Service-role + explicit `user_id` scoping + RLS** for defense in depth.
- **JSON-mode LLM calls + defensive coercion** so malformed model output never breaks the API.
