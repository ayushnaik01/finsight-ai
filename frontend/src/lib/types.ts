/** TypeScript mirror of the FastAPI Pydantic schemas (the API contract). */

export interface CompanyMetrics {
  market_cap: number | null;
  revenue: number | null;
  net_income: number | null;
  total_debt: number | null;
  roe: number | null;
  roce: number | null;
  pe_ratio: number | null;
  pb_ratio: number | null;
  current_price: number | null;
  previous_close: number | null;
  day_change_pct: number | null;
  week52_high: number | null;
  week52_low: number | null;
  dividend_yield: number | null;
  eps: number | null;
  profit_margin: number | null;
  operating_margin: number | null;
  revenue_growth: number | null;
  debt_to_equity: number | null;
  beta: number | null;
}

export interface CompanyResponse {
  ticker: string;
  display_ticker: string;
  name: string | null;
  exchange: string | null;
  sector: string | null;
  industry: string | null;
  currency: string | null;
  website: string | null;
  summary: string | null;
  metrics: CompanyMetrics;
}

export interface InvestmentThesis {
  business_overview: string;
  bull_case: string[];
  bear_case: string[];
  competitive_position: string;
  key_financial_trends: string;
  overall_view: string;
  stance: string;
}

export interface ResearchResponse {
  company: CompanyResponse;
  thesis: InvestmentThesis;
  model: string;
  report_id: string | null;
  generated_at: string;
}

export interface ComparisonInsight {
  summary: string;
  strengths_a: string[];
  weaknesses_a: string[];
  strengths_b: string[];
  weaknesses_b: string[];
  competitive_positioning: string;
  verdict: string;
}

export interface CompareResponse {
  company_a: CompanyResponse;
  company_b: CompanyResponse;
  insight: ComparisonInsight;
  model: string;
  report_id: string | null;
  generated_at: string;
}

export type DocStatus = "pending" | "processing" | "ready" | "failed";
export type DocType =
  | "annual_report"
  | "investor_presentation"
  | "earnings_transcript"
  | "other";

export interface DocumentResponse {
  id: string;
  ticker: string | null;
  doc_type: DocType;
  fiscal_year: string | null;
  file_name: string;
  status: DocStatus;
  num_pages: number;
  num_chunks: number;
  error: string | null;
  created_at: string | null;
}

export interface Citation {
  page_number: number | null;
  chunk_index: number;
  snippet: string;
  score: number | null;
}

export interface ChatResponse {
  answer: string;
  citations: Citation[];
  session_id: string | null;
  model: string;
}

export interface ChatSessionSummary {
  id: string;
  title: string;
  document_id: string | null;
  ticker: string | null;
  updated_at: string | null;
}

export interface ChatMessageItem {
  id: string;
  role: "user" | "assistant";
  content: string;
  citations: Citation[];
  created_at: string | null;
}

export interface ChatSessionDetail {
  session: ChatSessionSummary;
  messages: ChatMessageItem[];
}

export interface ResearchDiff {
  new_risks: string[];
  removed_risks: string[];
  tone_change: string;
  capital_allocation_changes: string;
  debt_changes: string;
  growth_strategy_changes: string;
  key_differences_summary: string;
}

export interface DiffResponse {
  label_a: string;
  label_b: string;
  diff: ResearchDiff;
  model: string;
  report_id: string | null;
  generated_at: string;
}

export interface WatchlistItem {
  id: string;
  ticker: string;
  company_name: string | null;
  created_at: string | null;
}

export interface SavedResearchItem {
  id: string;
  ticker: string;
  company_name: string | null;
  stance: string | null;
  created_at: string | null;
}

export interface SavedComparisonItem {
  id: string;
  ticker_a: string;
  ticker_b: string;
  created_at: string | null;
}

export interface SavedDiffItem {
  id: string;
  label_a: string | null;
  label_b: string | null;
  created_at: string | null;
}
