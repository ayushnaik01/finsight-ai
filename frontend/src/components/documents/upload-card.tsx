"use client";

import { Upload } from "lucide-react";
import { useRef, useState } from "react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Spinner } from "@/components/ui/spinner";
import { api, ApiError } from "@/lib/api";
import type { DocumentResponse } from "@/lib/types";
import { DOC_TYPES, MAX_UPLOAD_MB } from "./doc-types";

export function UploadCard({ onUploaded }: { onUploaded: (doc: DocumentResponse) => void }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [file, setFile] = useState<File | null>(null);
  const [docType, setDocType] = useState<string>("annual_report");
  const [ticker, setTicker] = useState("");
  const [fiscalYear, setFiscalYear] = useState("");
  const [uploading, setUploading] = useState(false);

  function pick(f: File | null) {
    if (!f) return;
    if (f.type !== "application/pdf" && !f.name.toLowerCase().endsWith(".pdf")) {
      toast.error("Only PDF files are supported.");
      return;
    }
    if (f.size > MAX_UPLOAD_MB * 1024 * 1024) {
      toast.error(`File exceeds the ${MAX_UPLOAD_MB} MB limit.`);
      return;
    }
    setFile(f);
  }

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    if (!file) {
      toast.error("Choose a PDF to upload.");
      return;
    }
    setUploading(true);
    try {
      const doc = await api.uploadDocument(file, {
        doc_type: docType,
        ticker: ticker.trim().toUpperCase() || undefined,
        fiscal_year: fiscalYear.trim() || undefined,
      });
      toast.success("Uploaded — processing started.");
      onUploaded(doc);
      setFile(null);
      setTicker("");
      setFiscalYear("");
      if (inputRef.current) inputRef.current.value = "";
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Upload failed.");
    } finally {
      setUploading(false);
    }
  }

  return (
    <Card>
      <CardHeader>
        <CardTitle>Upload a document</CardTitle>
      </CardHeader>
      <CardContent>
        <form onSubmit={submit} className="space-y-4">
          <label
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              pick(e.dataTransfer.files?.[0] ?? null);
            }}
            className="flex cursor-pointer flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-border-strong bg-surface-2/50 px-4 py-8 text-center transition-colors hover:bg-surface-2"
          >
            <Upload className="size-6 text-faint" />
            <span className="text-sm">
              {file ? (
                <span className="text-foreground">{file.name}</span>
              ) : (
                "Drop a PDF here, or click to browse"
              )}
            </span>
            <span className="text-xs text-faint">Annual reports, presentations, transcripts · Max {MAX_UPLOAD_MB} MB</span>
            <input
              ref={inputRef}
              type="file"
              accept="application/pdf,.pdf"
              className="hidden"
              onChange={(e) => pick(e.target.files?.[0] ?? null)}
            />
          </label>

          <div className="grid gap-4 sm:grid-cols-3">
            <div className="space-y-1.5">
              <Label htmlFor="doc-type">Document type</Label>
              <select
                id="doc-type"
                value={docType}
                onChange={(e) => setDocType(e.target.value)}
                className="h-9 w-full rounded-md border border-border bg-surface-2 px-3 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/40"
              >
                {DOC_TYPES.map((d) => (
                  <option key={d.value} value={d.value}>
                    {d.label}
                  </option>
                ))}
              </select>
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="doc-ticker">Ticker (optional)</Label>
              <Input
                id="doc-ticker"
                value={ticker}
                onChange={(e) => setTicker(e.target.value)}
                placeholder="RELIANCE"
              />
            </div>
            <div className="space-y-1.5">
              <Label htmlFor="doc-fy">Fiscal year (optional)</Label>
              <Input
                id="doc-fy"
                value={fiscalYear}
                onChange={(e) => setFiscalYear(e.target.value)}
                placeholder="FY25"
              />
            </div>
          </div>

          <Button type="submit" disabled={uploading || !file}>
            {uploading ? <Spinner /> : <Upload className="size-4" />}
            Upload &amp; process
          </Button>
        </form>
      </CardContent>
    </Card>
  );
}
