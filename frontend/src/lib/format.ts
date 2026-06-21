/** Financial formatting helpers (currency-aware, Indian crore convention). */

export function currencySymbol(code?: string | null): string {
  switch ((code || "").toUpperCase()) {
    case "INR":
      return "₹";
    case "USD":
      return "$";
    case "EUR":
      return "€";
    case "GBP":
      return "£";
    case "JPY":
      return "¥";
    default:
      return code ? `${code} ` : "";
  }
}

export function fmtNumber(v?: number | null, digits = 2): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return v.toLocaleString("en-US", {
    minimumFractionDigits: digits,
    maximumFractionDigits: digits,
  });
}

export function fmtPercent(v?: number | null, digits = 2): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return `${v.toFixed(digits)}%`;
}

export function fmtPrice(v?: number | null, currency?: string | null): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  return `${currencySymbol(currency)}${fmtNumber(v, 2)}`;
}

/** Compact money: ₹ uses crore / lakh crore; others use K/M/B/T. */
export function fmtCompact(v?: number | null, currency?: string | null): string {
  if (v === null || v === undefined || Number.isNaN(v)) return "—";
  const sym = currencySymbol(currency);
  const abs = Math.abs(v);

  if ((currency || "").toUpperCase() === "INR") {
    const cr = v / 1e7;
    if (Math.abs(cr) >= 1e5) return `${sym}${fmtNumber(cr / 1e5, 2)} L Cr`;
    if (Math.abs(cr) >= 1) return `${sym}${fmtNumber(cr, 2)} Cr`;
    return `${sym}${fmtNumber(v, 0)}`;
  }
  if (abs >= 1e12) return `${sym}${fmtNumber(v / 1e12, 2)}T`;
  if (abs >= 1e9) return `${sym}${fmtNumber(v / 1e9, 2)}B`;
  if (abs >= 1e6) return `${sym}${fmtNumber(v / 1e6, 2)}M`;
  if (abs >= 1e3) return `${sym}${fmtNumber(v / 1e3, 2)}K`;
  return `${sym}${fmtNumber(v, 2)}`;
}

export function fmtDate(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleDateString("en-US", { year: "numeric", month: "short", day: "numeric" });
}

export function fmtDateTime(iso?: string | null): string {
  if (!iso) return "—";
  const d = new Date(iso);
  if (Number.isNaN(d.getTime())) return "—";
  return d.toLocaleString("en-US", {
    year: "numeric",
    month: "short",
    day: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}
