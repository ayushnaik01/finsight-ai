/** Typed client for the FinSight AI FastAPI backend.
 *
 * Every request is automatically authenticated with the current Supabase access
 * token (sent as a Bearer header) so the backend can verify the user.
 */

import { createClient } from "@/lib/supabase/client";
import type {
  ChatResponse,
  ChatSessionDetail,
  ChatSessionSummary,
  CompanyResponse,
  CompareResponse,
  DiffResponse,
  DocumentResponse,
  ResearchResponse,
  SavedComparisonItem,
  SavedDiffItem,
  SavedResearchItem,
  WatchlistItem,
} from "@/lib/types";

export const API_BASE = process.env.NEXT_PUBLIC_API_BASE_URL ?? "http://localhost:8000";

export class ApiError extends Error {
  status: number;
  constructor(status: number, message: string) {
    super(message);
    this.status = status;
    this.name = "ApiError";
  }
}

async function authHeaders(): Promise<Record<string, string>> {
  try {
    const supabase = createClient();
    const { data } = await supabase.auth.getSession();
    const token = data.session?.access_token;
    return token ? { Authorization: `Bearer ${token}` } : {};
  } catch {
    return {};
  }
}

async function handle<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail: string = res.statusText;
    try {
      const body = await res.json();
      detail = typeof body.detail === "string" ? body.detail : JSON.stringify(body.detail);
    } catch {
      /* non-JSON error body */
    }
    throw new ApiError(res.status, detail);
  }
  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

async function get<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { ...(await authHeaders()) },
    cache: "no-store",
  });
  return handle<T>(res);
}

async function post<T>(path: string, body?: unknown): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json", ...(await authHeaders()) },
    body: body ? JSON.stringify(body) : undefined,
  });
  return handle<T>(res);
}

async function del<T>(path: string): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    method: "DELETE",
    headers: { ...(await authHeaders()) },
  });
  return handle<T>(res);
}

export const api = {
  // ── Companies ──
  getCompany: (ticker: string) =>
    get<CompanyResponse>(`/companies/${encodeURIComponent(ticker)}`),

  // ── Research thesis ──
  generateResearch: (ticker: string, save = true) =>
    post<ResearchResponse>("/research", { ticker, save }),
  listResearch: () => get<SavedResearchItem[]>("/research"),
  getResearch: (id: string) => get<ResearchResponse>(`/research/${id}`),
  deleteResearch: (id: string) => del<{ message: string }>(`/research/${id}`),

  // ── Comparison ──
  compare: (ticker_a: string, ticker_b: string, save = true) =>
    post<CompareResponse>("/compare", { ticker_a, ticker_b, save }),
  listComparisons: () => get<SavedComparisonItem[]>("/compare"),
  getComparison: (id: string) => get<CompareResponse>(`/compare/${id}`),
  deleteComparison: (id: string) => del<{ message: string }>(`/compare/${id}`),

  // ── Documents ──
  uploadDocument: async (
    file: File,
    meta: { doc_type: string; ticker?: string; fiscal_year?: string },
  ) => {
    const form = new FormData();
    form.append("file", file);
    form.append("doc_type", meta.doc_type);
    if (meta.ticker) form.append("ticker", meta.ticker);
    if (meta.fiscal_year) form.append("fiscal_year", meta.fiscal_year);
    const res = await fetch(`${API_BASE}/documents`, {
      method: "POST",
      headers: { ...(await authHeaders()) }, // no Content-Type: browser sets multipart boundary
      body: form,
    });
    return handle<DocumentResponse>(res);
  },
  listDocuments: () => get<{ documents: DocumentResponse[] }>("/documents"),
  getDocument: (id: string) => get<DocumentResponse>(`/documents/${id}`),
  deleteDocument: (id: string) => del<{ message: string }>(`/documents/${id}`),

  // ── Chat (RAG) ──
  chat: (payload: {
    message: string;
    document_id: string;
    session_id?: string | null;
    top_k?: number;
  }) => post<ChatResponse>("/chat", payload),
  listChatSessions: () => get<{ sessions: ChatSessionSummary[] }>("/chat/sessions"),
  getChatSession: (id: string) => get<ChatSessionDetail>(`/chat/sessions/${id}`),

  // ── Research Diff ──
  diff: (payload: {
    document_a_id: string;
    document_b_id: string;
    label_a?: string;
    label_b?: string;
    save?: boolean;
  }) => post<DiffResponse>("/diff", payload),
  listDiffs: () => get<SavedDiffItem[]>("/diff"),
  getDiff: (id: string) => get<DiffResponse>(`/diff/${id}`),
  deleteDiff: (id: string) => del<{ message: string }>(`/diff/${id}`),

  // ── Watchlist ──
  listWatchlist: () => get<WatchlistItem[]>("/watchlist"),
  addWatchlist: (ticker: string) => post<WatchlistItem>("/watchlist", { ticker }),
  removeWatchlist: (ticker: string) =>
    del<{ message: string }>(`/watchlist/${encodeURIComponent(ticker)}`),
};
