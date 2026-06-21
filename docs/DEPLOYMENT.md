# Deployment Guide

Deploy FinSight AI entirely on **free tiers**: Supabase (data/auth), Render
(backend), and Vercel (frontend). Total time ≈ 20 minutes.

> Order matters slightly: set up **Supabase first**, then the **backend**, then
> the **frontend**, then wire the two URLs together.

---

## 1. Supabase (data, auth, storage)

1. Create a project at [supabase.com](https://supabase.com) (free tier).
2. **SQL Editor → New query** → paste the contents of
   [`supabase/schema.sql`](../supabase/schema.sql) → **Run**.
   This creates all tables, RLS policies, and the private `documents` bucket.
3. **Project Settings → API** — copy these (you'll need them below):
   - Project URL
   - `anon` public key
   - `service_role` secret key
   - **JWT Secret** (Project Settings → API → JWT Settings)
4. **Authentication → Providers → Email**: ensure Email is enabled. For the
   smoothest demo, you may disable "Confirm email" (Authentication → Sign In /
   Providers) so new sign-ups can log in immediately.

---

## 2. Backend → Render

### Option A — Blueprint (recommended)

1. Push this repo to GitHub.
2. [Render Dashboard](https://dashboard.render.com) → **New → Blueprint** →
   connect the repo. Render reads [`backend/render.yaml`](../backend/render.yaml).
3. When prompted, fill the secret env vars:
   - `GROQ_API_KEY`, `SUPABASE_URL`, `SUPABASE_ANON_KEY`,
     `SUPABASE_SERVICE_ROLE_KEY`, `SUPABASE_JWT_SECRET`
   - `CORS_ORIGINS` → for now `http://localhost:3000` (update after Vercel deploy)
4. Deploy. The service builds on **Python 3.12** and serves at
   `https://<name>.onrender.com`. Verify `/(health)` returns `{"status":"ok"}`.

### Option B — Manual Web Service

- **Root Directory:** `backend`
- **Build:** `pip install -r requirements.txt`
- **Start:** `gunicorn app.main:app -k uvicorn.workers.UvicornWorker -b 0.0.0.0:$PORT --workers 1 --timeout 120`
- Add `PYTHON_VERSION=3.12.7` and all env vars from `backend/.env.example`.

### Option C — Docker (Railway / Fly / others)

A [`backend/Dockerfile`](../backend/Dockerfile) is provided. On Railway: New
Project → Deploy from repo → set root to `backend` → add env vars.

---

## 3. Frontend → Vercel

1. [Vercel](https://vercel.com) → **Add New → Project** → import this repo.
2. **Root Directory:** `frontend` (important — it's a monorepo).
3. Framework preset: **Next.js** (auto-detected). Build/output defaults are fine.
4. **Environment Variables:**
   | Key | Value |
   | --- | ----- |
   | `NEXT_PUBLIC_SUPABASE_URL` | your Supabase URL |
   | `NEXT_PUBLIC_SUPABASE_ANON_KEY` | your Supabase anon key |
   | `NEXT_PUBLIC_API_BASE_URL` | your Render backend URL (no trailing slash) |
5. Deploy → you get `https://<app>.vercel.app`.

---

## 4. Wire them together

1. **Render → Environment:** set `CORS_ORIGINS` to your Vercel URL
   (e.g. `https://finsight-ai.vercel.app`). Save → it redeploys.
2. **Supabase → Authentication → URL Configuration:** add your Vercel URL to
   **Site URL** and **Redirect URLs**.
3. Reload the Vercel app, sign up, and confirm:
   - Overview loads fundamentals (e.g. `RELIANCE`)
   - Research generates a thesis
   - Documents upload + process to **Ready**
   - Chat answers with page citations

---

## Free-tier notes & troubleshooting

- **Cold starts:** Render's free instance sleeps after inactivity; the first
  request can take ~30–60s. The frontend shows loading states.
- **Memory (document RAG):** `torch` + the embedding model use ~0.5 GB RAM, which
  is tight on Render's 512 MB free plan. Market-data and Groq features run fine;
  if document processing OOMs, upgrade the instance or use a lighter
  `EMBEDDING_MODEL`.
- **Ephemeral disk:** FAISS index files don't persist across restarts on free
  tier — the backend automatically rebuilds them from chunk text in Postgres.
- **CORS errors:** ensure `CORS_ORIGINS` exactly matches the Vercel origin
  (scheme + host, no trailing slash).
- **401 errors:** confirm `SUPABASE_JWT_SECRET` (backend) matches the project,
  and that the frontend `NEXT_PUBLIC_SUPABASE_*` values are correct.
- **Groq 503 ("not configured"):** `GROQ_API_KEY` isn't set on the backend.
