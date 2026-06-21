<div align="center">

# 📈 FinSight AI

### AI-Powered Investment Research Terminal

**Understand any company in minutes, not hours.**
Live fundamentals · AI investment theses · Document intelligence (RAG) · Peer comparison · Year-over-year research diff.

_Bloomberg Terminal × Perplexity × Equity Research Analyst._

![Next.js](https://img.shields.io/badge/Next.js-16-black?logo=next.js)
![FastAPI](https://img.shields.io/badge/FastAPI-009688?logo=fastapi&logoColor=white)
![TypeScript](https://img.shields.io/badge/TypeScript-3178C6?logo=typescript&logoColor=white)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![Groq](https://img.shields.io/badge/Groq-LLM-F55036)
![Supabase](https://img.shields.io/badge/Supabase-3ECF8E?logo=supabase&logoColor=white)
![License: MIT](https://img.shields.io/badge/License-MIT-emerald)

</div>

---

## Overview

**FinSight AI** is a portfolio-grade, full-stack research terminal for investors and
analysts. Instead of spending hours reading annual reports, transcripts, and
financial statements, you get institutional-style research outputs in minutes:

- Pull **live fundamentals** for any NSE / BSE / global ticker.
- Generate a **balanced AI investment thesis** (bull case, bear case, moat, trends, view).
- **Chat with filings** — upload PDFs and ask questions, answered with **page citations** via RAG.
- Run the signature **Research Diff** — compare FY24 vs FY25 to see exactly what changed.
- **Compare two companies** head-to-head with an AI verdict.

> ⚠️ **Disclaimer:** FinSight AI is an educational research tool. Its outputs are
> AI-generated and **not investment advice**. Always do your own due diligence.

### 🔗 Live demo

| Surface  | URL |
| -------- | --- |
| Frontend (Vercel)  | `https://<your-app>.vercel.app` _(add after deploy)_ |
| Backend (Render)   | `https://<your-backend>.onrender.com` _(add after deploy)_ |
| API docs (Swagger) | `https://<your-backend>.onrender.com/docs` |

---

## 📸 Screenshots

> Add screenshots to [`docs/screenshots/`](docs/screenshots/) and they'll render here.

| Overview | AI Thesis |
| --- | --- |
| ![Overview](docs/screenshots/overview.png) | ![Research](docs/screenshots/research.png) |

| Research Chat (RAG) | Research Diff |
| --- | --- |
| ![Chat](docs/screenshots/chat.png) | ![Diff](docs/screenshots/diff.png) |

---

## ✨ Features

| # | Feature | What it does |
| - | ------- | ------------ |
| 1 | **Company Overview** | Enter a ticker → live Market Cap, Revenue, Profit, Debt, ROE, ROCE, P/E, P/B, price, 52-week range, and more, in elegant metric cards. |
| 2 | **AI Investment Thesis** | Groq-generated equity-research note: business overview, bull case, bear case, competitive position, financial trends, overall view, and an analyst stance. |
| 3 | **Document Intelligence** | Upload annual reports / presentations / transcripts (PDF). Text is extracted (PyMuPDF), chunked, embedded (Sentence-Transformers), and indexed in FAISS. |
| 4 | **AI Research Chat** | Ask questions about a document; answers use **RAG** and **cite the exact pages** they came from. |
| 5 | **Research Diff Engine** ⭐ | Upload FY24 + FY25 reports → new/removed risks, tone shift, capital-allocation changes, debt changes, growth-strategy changes, and a key-differences summary. |
| 6 | **Company Comparison** | Side-by-side metrics with winner highlighting + AI strengths/weaknesses, positioning, and a verdict. |
| ➕ | **Bonus** | Watchlist · saved research history · re-open past reports · **export research to PDF**. |

---

## 🏗️ Architecture

```
                          ┌──────────────────────────────┐
                          │        Browser (Client)        │
                          └───────────────┬────────────────┘
                                          │ HTTPS
                    ┌─────────────────────▼──────────────────────┐
                    │   Next.js 16 App Router  →  Vercel          │
                    │   TS · Tailwind v4 · dark terminal UI       │
                    │   Supabase Auth (JWT) · route proxy guard   │
                    └───────┬───────────────────────────┬────────┘
                 REST + JWT │                            │ Auth / DB / Storage
                            ▼                            ▼
            ┌───────────────────────────────┐   ┌────────────────────────┐
            │   FastAPI  →  Render (3.12)    │   │   Supabase (free tier) │
            │   JWT verify · rate limit      │   │   Postgres + RLS       │
            │   /companies /research /chat   │   │   Auth · Storage (PDF) │
            │   /documents /compare /diff    │   └────────────────────────┘
            └───┬─────────┬─────────┬────────┘
                ▼         ▼         ▼
         ┌──────────┐ ┌──────┐ ┌──────────────────────────────┐
         │ yfinance │ │ Groq │ │ RAG: PyMuPDF → chunk →        │
         │ (market) │ │ LLM  │ │ Sentence-Transformers → FAISS │
         └──────────┘ └──────┘ └──────────────────────────────┘
```

**Auth flow:** Supabase issues a JWT on login → the frontend sends it as a Bearer
token → FastAPI verifies it (local HS256 with the Supabase JWT secret, with an
API fallback) → Postgres rows are protected by Row Level Security on `auth.uid()`.

See **[docs/ARCHITECTURE.md](docs/ARCHITECTURE.md)** for the full deep-dive.

---

## 🧰 Tech stack

| Layer | Technology |
| ----- | ---------- |
| Frontend | Next.js 16 (App Router), React 19, TypeScript, Tailwind CSS v4, shadcn-style UI, lucide-react, sonner |
| Backend | FastAPI, Pydantic v2, Uvicorn/Gunicorn, slowapi (rate limiting), PyJWT |
| AI / LLM | **Groq** (`llama-3.3-70b-versatile`) |
| Financial data | **Yahoo Finance** via `yfinance` |
| Document AI | **PyMuPDF** (extraction) · **Sentence-Transformers** (free local embeddings) · **FAISS** (vector search) |
| Data & Auth | **Supabase** — Postgres + Row Level Security, Auth, Storage |
| Deploy | **Vercel** (frontend) · **Render** / Railway (backend) — all free tier |

---

## 📁 Project structure

```
finsight-ai/
├── backend/                 # FastAPI service
│   ├── app/
│   │   ├── main.py          # app factory: CORS, rate limiting, routers
│   │   ├── config.py        # env-driven settings
│   │   ├── deps.py          # JWT auth + rate limiter
│   │   ├── models/schemas.py
│   │   ├── routers/         # companies, research, documents, chat, compare, diff, watchlist
│   │   └── services/        # market_data, llm, prompts, pdf, embeddings, vectorstore, rag, ingest
│   ├── requirements.txt · runtime.txt · render.yaml · Dockerfile · .env.example
│
├── frontend/                # Next.js app
│   └── src/
│       ├── app/             # login + (dashboard)/{overview,research,documents,chat,compare,diff,watchlist,history}
│       ├── components/      # ui/* · layout/* · company/* · research · chat · compare · diff
│       ├── lib/             # api.ts · types.ts · format.ts · supabase/*
│       └── proxy.ts         # auth route guard
│
├── supabase/schema.sql      # 8 tables + RLS + storage bucket
└── docs/                    # ARCHITECTURE.md · DEPLOYMENT.md · screenshots/
```

---

## 🚀 Getting started (local)

### Prerequisites
- **Node.js 18+** and **Python 3.11 / 3.12**
- A free **[Supabase](https://supabase.com)** project
- A free **[Groq API key](https://console.groq.com/keys)**

### 1. Clone

```bash
git clone https://github.com/ayushnaik01/finsight-ai.git
cd finsight-ai
```

### 2. Supabase

1. Create a project at [supabase.com](https://supabase.com).
2. Open **SQL Editor → New query**, paste [`supabase/schema.sql`](supabase/schema.sql), and **Run**. This creates all tables, RLS policies, and the private `documents` storage bucket.
3. From **Project Settings → API**, copy: Project URL, `anon` key, `service_role` key, and the **JWT Secret** (under JWT Settings).

### 3. Backend

```bash
cd backend
python -m venv .venv && source .venv/bin/activate   # Windows: .venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env        # fill in Groq + Supabase values
uvicorn app.main:app --reload --port 8000
```

Check http://localhost:8000/health and http://localhost:8000/docs.

### 4. Frontend

```bash
cd frontend
npm install
cp .env.local.example .env.local   # fill in Supabase URL + anon key + API base URL
npm run dev
```

Open http://localhost:3000, create an account, and start researching.

---

## 🔐 Environment variables

### Backend (`backend/.env`)

| Variable | Required | Description |
| -------- | :------: | ----------- |
| `GROQ_API_KEY` | ✅ | Groq LLM key (thesis, compare, chat, diff) |
| `GROQ_MODEL` | | Default `llama-3.3-70b-versatile` |
| `SUPABASE_URL` | ✅ | Project URL |
| `SUPABASE_ANON_KEY` | ✅ | Public anon key |
| `SUPABASE_SERVICE_ROLE_KEY` | ✅ | Server-side DB + storage |
| `SUPABASE_JWT_SECRET` | ✅ | Verifies user JWTs |
| `CORS_ORIGINS` | ✅ | Allowed origins, e.g. `http://localhost:3000` |
| `EMBEDDING_MODEL` | | Default `sentence-transformers/all-MiniLM-L6-v2` |
| `AUTH_REQUIRED` | | `true` (set `false` for local API-only testing) |

### Frontend (`frontend/.env.local`)

| Variable | Required | Description |
| -------- | :------: | ----------- |
| `NEXT_PUBLIC_SUPABASE_URL` | ✅ | Supabase project URL |
| `NEXT_PUBLIC_SUPABASE_ANON_KEY` | ✅ | Supabase anon key |
| `NEXT_PUBLIC_API_BASE_URL` | ✅ | FastAPI URL, e.g. `http://localhost:8000` |

---

## ☁️ Deployment

Full step-by-step guide: **[docs/DEPLOYMENT.md](docs/DEPLOYMENT.md)**. In short:

1. **Backend → Render** — New → Blueprint → select this repo (reads `backend/render.yaml`); add secrets; deploy. Runs on Python 3.12.
2. **Frontend → Vercel** — Import the repo, set **Root Directory = `frontend`**, add the three `NEXT_PUBLIC_*` env vars, deploy.
3. Set the backend's `CORS_ORIGINS` to your Vercel URL, and the frontend's `NEXT_PUBLIC_API_BASE_URL` to your Render URL.

> 💡 **Free-tier note:** Document RAG loads `torch` + a sentence-transformer model
> (~0.5 GB RAM). Render's 512 MB free instance can be tight; the market-data and
> Groq features run comfortably, while heavy document processing may need a larger
> instance or a lighter embedding model.

---

## 🛡️ Security

- Secrets are **environment variables only** — never committed (`.env*` is gitignored).
- **Row Level Security** on every user table; backend scopes every query by `user_id`.
- JWT verification on all protected endpoints; **rate limiting** (slowapi) with stricter limits on AI routes.
- Uploads are validated by **MIME type, size, and PDF magic bytes**; stored in a **private** per-user bucket.

---

## 🗺️ Roadmap

- [ ] Streaming chat responses (token-by-token)
- [ ] Historical price & ratio charts
- [ ] Multi-document RAG (chat across a whole library)
- [ ] Sector / peer screeners
- [ ] Scheduled watchlist digests
- [ ] Server-rendered PDF export with cover page

---

## 📄 License

[MIT](LICENSE) © 2026 Ayush Naik

<div align="center"><sub>Built as a portfolio project. Educational research only — not investment advice.</sub></div>
