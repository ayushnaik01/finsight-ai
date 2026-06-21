-- ════════════════════════════════════════════════════════════════════════════
--  FinSight AI — Supabase / PostgreSQL schema
--  Run this in the Supabase SQL editor (Dashboard → SQL → New query → Run).
--
--  Design notes
--  • Every user-owned table carries `user_id uuid references auth.users` and is
--    protected by Row Level Security (RLS) keyed on auth.uid().
--  • `companies` is a shared read-only cache of market data — readable by any
--    authenticated user, written only by the backend service role.
--  • Vector embeddings themselves live in FAISS index files on the backend; this
--    schema stores the *chunk metadata* (text + page) so indexes can be rebuilt
--    and so chat answers can cite exact document sections.
-- ════════════════════════════════════════════════════════════════════════════

create extension if not exists "uuid-ossp";

-- ─── helper: keep updated_at fresh ──────────────────────────────────────────
create or replace function public.set_updated_at()
returns trigger language plpgsql as $$
begin
  new.updated_at = now();
  return new;
end;
$$;

-- ════════════════════════════════════════════════════════════════════════════
--  1. PROFILES  (extends auth.users)
-- ════════════════════════════════════════════════════════════════════════════
create table if not exists public.profiles (
  id          uuid primary key references auth.users(id) on delete cascade,
  email       text,
  full_name   text,
  created_at  timestamptz not null default now(),
  updated_at  timestamptz not null default now()
);

-- Auto-create a profile row when a new auth user signs up.
create or replace function public.handle_new_user()
returns trigger language plpgsql security definer set search_path = public as $$
begin
  insert into public.profiles (id, email, full_name)
  values (new.id, new.email, new.raw_user_meta_data->>'full_name')
  on conflict (id) do nothing;
  return new;
end;
$$;

drop trigger if exists on_auth_user_created on auth.users;
create trigger on_auth_user_created
  after insert on auth.users
  for each row execute function public.handle_new_user();

drop trigger if exists profiles_updated_at on public.profiles;
create trigger profiles_updated_at before update on public.profiles
  for each row execute function public.set_updated_at();

-- ════════════════════════════════════════════════════════════════════════════
--  2. COMPANIES  (shared market-data cache)
-- ════════════════════════════════════════════════════════════════════════════
create table if not exists public.companies (
  ticker          text primary key,            -- normalized, e.g. "RELIANCE.NS"
  display_ticker  text not null,               -- user-facing, e.g. "RELIANCE"
  name            text,
  exchange        text,
  sector          text,
  industry        text,
  currency        text,
  metrics         jsonb not null default '{}', -- full snapshot of fundamentals
  updated_at      timestamptz not null default now()
);

drop trigger if exists companies_updated_at on public.companies;
create trigger companies_updated_at before update on public.companies
  for each row execute function public.set_updated_at();

-- ════════════════════════════════════════════════════════════════════════════
--  3. RESEARCH_REPORTS  (AI investment thesis)
-- ════════════════════════════════════════════════════════════════════════════
create table if not exists public.research_reports (
  id                uuid primary key default uuid_generate_v4(),
  user_id           uuid not null references auth.users(id) on delete cascade,
  ticker            text not null,
  company_name      text,
  thesis            jsonb not null default '{}',  -- {business_overview, bull_case, ...}
  metrics_snapshot  jsonb not null default '{}',
  model             text,
  created_at        timestamptz not null default now()
);
create index if not exists idx_research_user on public.research_reports(user_id, created_at desc);

-- ════════════════════════════════════════════════════════════════════════════
--  4. DOCUMENTS  (uploaded PDFs)
-- ════════════════════════════════════════════════════════════════════════════
create table if not exists public.documents (
  id            uuid primary key default uuid_generate_v4(),
  user_id       uuid not null references auth.users(id) on delete cascade,
  ticker        text,
  doc_type      text not null default 'annual_report', -- annual_report | investor_presentation | earnings_transcript | other
  fiscal_year   text,
  file_name     text not null,
  storage_path  text,                                   -- Supabase Storage object path
  status        text not null default 'pending',        -- pending | processing | ready | failed
  num_pages     integer default 0,
  num_chunks    integer default 0,
  error         text,
  created_at    timestamptz not null default now(),
  updated_at    timestamptz not null default now()
);
create index if not exists idx_documents_user on public.documents(user_id, created_at desc);

drop trigger if exists documents_updated_at on public.documents;
create trigger documents_updated_at before update on public.documents
  for each row execute function public.set_updated_at();

-- ════════════════════════════════════════════════════════════════════════════
--  5. DOCUMENT_CHUNKS  (embeddings metadata — vectors live in FAISS)
-- ════════════════════════════════════════════════════════════════════════════
create table if not exists public.document_chunks (
  id            uuid primary key default uuid_generate_v4(),
  document_id   uuid not null references public.documents(id) on delete cascade,
  user_id       uuid not null references auth.users(id) on delete cascade,
  faiss_id      integer not null,        -- position of this chunk's vector in the FAISS index
  chunk_index   integer not null,
  page_number   integer,
  section       text,
  content       text not null,
  char_count    integer,
  created_at    timestamptz not null default now(),
  unique (document_id, faiss_id)
);
create index if not exists idx_chunks_document on public.document_chunks(document_id, faiss_id);

-- ════════════════════════════════════════════════════════════════════════════
--  6. CHAT_SESSIONS + CHAT_MESSAGES
-- ════════════════════════════════════════════════════════════════════════════
create table if not exists public.chat_sessions (
  id           uuid primary key default uuid_generate_v4(),
  user_id      uuid not null references auth.users(id) on delete cascade,
  document_id  uuid references public.documents(id) on delete set null,
  ticker       text,
  title        text not null default 'New chat',
  created_at   timestamptz not null default now(),
  updated_at   timestamptz not null default now()
);
create index if not exists idx_sessions_user on public.chat_sessions(user_id, updated_at desc);

drop trigger if exists sessions_updated_at on public.chat_sessions;
create trigger sessions_updated_at before update on public.chat_sessions
  for each row execute function public.set_updated_at();

create table if not exists public.chat_messages (
  id           uuid primary key default uuid_generate_v4(),
  session_id   uuid not null references public.chat_sessions(id) on delete cascade,
  user_id      uuid not null references auth.users(id) on delete cascade,
  role         text not null,            -- user | assistant
  content      text not null,
  citations    jsonb not null default '[]',
  created_at   timestamptz not null default now()
);
create index if not exists idx_messages_session on public.chat_messages(session_id, created_at);

-- ════════════════════════════════════════════════════════════════════════════
--  7. COMPARISON_REPORTS
-- ════════════════════════════════════════════════════════════════════════════
create table if not exists public.comparison_reports (
  id          uuid primary key default uuid_generate_v4(),
  user_id     uuid not null references auth.users(id) on delete cascade,
  ticker_a    text not null,
  ticker_b    text not null,
  payload     jsonb not null default '{}',  -- {metrics_a, metrics_b, summary, ...}
  model       text,
  created_at  timestamptz not null default now()
);
create index if not exists idx_compare_user on public.comparison_reports(user_id, created_at desc);

-- ════════════════════════════════════════════════════════════════════════════
--  8. DIFF_REPORTS  (FY-over-FY document comparison)
-- ════════════════════════════════════════════════════════════════════════════
create table if not exists public.diff_reports (
  id             uuid primary key default uuid_generate_v4(),
  user_id        uuid not null references auth.users(id) on delete cascade,
  document_a_id  uuid references public.documents(id) on delete set null,
  document_b_id  uuid references public.documents(id) on delete set null,
  label_a        text,
  label_b        text,
  payload        jsonb not null default '{}', -- {new_risks, removed_risks, tone, ...}
  model          text,
  created_at     timestamptz not null default now()
);
create index if not exists idx_diff_user on public.diff_reports(user_id, created_at desc);

-- ════════════════════════════════════════════════════════════════════════════
--  BONUS. WATCHLIST
-- ════════════════════════════════════════════════════════════════════════════
create table if not exists public.watchlist (
  id            uuid primary key default uuid_generate_v4(),
  user_id       uuid not null references auth.users(id) on delete cascade,
  ticker        text not null,
  company_name  text,
  created_at    timestamptz not null default now(),
  unique (user_id, ticker)
);
create index if not exists idx_watchlist_user on public.watchlist(user_id, created_at desc);

-- ════════════════════════════════════════════════════════════════════════════
--  ROW LEVEL SECURITY
-- ════════════════════════════════════════════════════════════════════════════
alter table public.profiles           enable row level security;
alter table public.companies          enable row level security;
alter table public.research_reports   enable row level security;
alter table public.documents          enable row level security;
alter table public.document_chunks    enable row level security;
alter table public.chat_sessions      enable row level security;
alter table public.chat_messages      enable row level security;
alter table public.comparison_reports enable row level security;
alter table public.diff_reports       enable row level security;
alter table public.watchlist          enable row level security;

-- profiles: owner read/update
drop policy if exists "profiles_self" on public.profiles;
create policy "profiles_self" on public.profiles
  for all using (auth.uid() = id) with check (auth.uid() = id);

-- companies: any authenticated user may read; writes are done by the backend
-- using the service-role key, which bypasses RLS.
drop policy if exists "companies_read" on public.companies;
create policy "companies_read" on public.companies
  for select using (auth.role() = 'authenticated');

-- Generic owner-only policy applied to every user-scoped table.
do $$
declare t text;
begin
  foreach t in array array[
    'research_reports','documents','document_chunks','chat_sessions',
    'chat_messages','comparison_reports','diff_reports','watchlist'
  ] loop
    execute format('drop policy if exists "%s_owner" on public.%I;', t, t);
    execute format(
      'create policy "%s_owner" on public.%I for all
         using (auth.uid() = user_id) with check (auth.uid() = user_id);',
      t, t);
  end loop;
end $$;

-- ════════════════════════════════════════════════════════════════════════════
--  STORAGE BUCKET for uploaded PDFs (private)
-- ════════════════════════════════════════════════════════════════════════════
insert into storage.buckets (id, name, public)
values ('documents', 'documents', false)
on conflict (id) do nothing;

-- Users may manage only objects under their own user-id prefix:  {user_id}/...
drop policy if exists "documents_storage_owner" on storage.objects;
create policy "documents_storage_owner" on storage.objects
  for all to authenticated
  using (bucket_id = 'documents' and (storage.foldername(name))[1] = auth.uid()::text)
  with check (bucket_id = 'documents' and (storage.foldername(name))[1] = auth.uid()::text);
