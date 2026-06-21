export const DOC_TYPES = [
  { value: "annual_report", label: "Annual Report" },
  { value: "investor_presentation", label: "Investor Presentation" },
  { value: "earnings_transcript", label: "Earnings Transcript" },
  { value: "other", label: "Other" },
] as const;

export const DOC_TYPE_LABEL: Record<string, string> = Object.fromEntries(
  DOC_TYPES.map((d) => [d.value, d.label]),
);

export const MAX_UPLOAD_MB = 25;
