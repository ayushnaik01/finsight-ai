"use client";

import { Download, GitCompareArrows } from "lucide-react";
import Link from "next/link";
import { useEffect, useState } from "react";
import { toast } from "sonner";
import { DiffView } from "@/components/diff/diff-view";
import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Label } from "@/components/ui/label";
import { Skeleton } from "@/components/ui/skeleton";
import { Spinner } from "@/components/ui/spinner";
import { api, ApiError } from "@/lib/api";
import type { DiffResponse, DocumentResponse } from "@/lib/types";

function DocSelect({
  label,
  value,
  onChange,
  docs,
}: {
  label: string;
  value: string;
  onChange: (v: string) => void;
  docs: DocumentResponse[];
}) {
  return (
    <div className="space-y-1.5">
      <Label>{label}</Label>
      <select
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="h-9 w-full rounded-md border border-border bg-surface-2 px-3 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/40"
      >
        {docs.map((d) => (
          <option key={d.id} value={d.id}>
            {d.file_name}
            {d.fiscal_year ? ` · ${d.fiscal_year}` : ""}
          </option>
        ))}
      </select>
    </div>
  );
}

export default function DiffClient() {
  const [docs, setDocs] = useState<DocumentResponse[] | null>(null);
  const [aId, setAId] = useState("");
  const [bId, setBId] = useState("");
  const [result, setResult] = useState<DiffResponse | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    api
      .listDocuments()
      .then((r) => {
        const ready = r.documents.filter((d) => d.status === "ready");
        setDocs(ready);
        if (ready.length >= 2) {
          setBId(ready[0].id); // most recent = newer
          setAId(ready[1].id);
        }
      })
      .catch((err) => {
        toast.error(err instanceof Error ? err.message : "Failed to load documents.");
        setDocs([]);
      });
  }, []);

  async function run() {
    if (!aId || !bId) {
      toast.error("Select two documents.");
      return;
    }
    if (aId === bId) {
      toast.error("Choose two different documents.");
      return;
    }
    setLoading(true);
    try {
      setResult(await api.diff({ document_a_id: aId, document_b_id: bId }));
    } catch (err) {
      toast.error(err instanceof ApiError ? err.message : "Diff generation failed.");
    } finally {
      setLoading(false);
    }
  }

  if (docs && docs.length < 2) {
    return (
      <div>
        <PageHeader
          title="Research Diff"
          description="Compare two reports for what changed year over year."
        />
        <EmptyState
          icon={GitCompareArrows}
          title="Need at least two processed documents"
          description="Upload and process two reports (for example FY24 and FY25) to run a diff."
        >
          <Link href="/documents">
            <Button size="sm">Go to Documents</Button>
          </Link>
        </EmptyState>
      </div>
    );
  }

  return (
    <div>
      <PageHeader
        title="Research Diff"
        description="Compare two documents (e.g. FY24 vs FY25): new/removed risks, tone, capital allocation, debt, and strategy."
      >
        {result && (
          <Button variant="secondary" size="sm" onClick={() => window.print()}>
            <Download className="size-4" /> Export PDF
          </Button>
        )}
      </PageHeader>

      <div className="no-print mb-4 grid gap-3 sm:grid-cols-2">
        {docs && (
          <>
            <DocSelect label="Document A — older" value={aId} onChange={setAId} docs={docs} />
            <DocSelect label="Document B — newer" value={bId} onChange={setBId} docs={docs} />
          </>
        )}
      </div>
      <div className="no-print mb-6">
        <Button onClick={run} disabled={loading || !docs}>
          {loading ? <Spinner /> : <GitCompareArrows className="size-4" />} Run Diff
        </Button>
      </div>

      {loading && (
        <div className="space-y-5">
          <div className="flex items-center gap-2 text-sm text-muted">
            <Spinner /> Comparing documents — analyzing risks, tone, capital, and strategy…
          </div>
          <div className="grid gap-5 lg:grid-cols-2">
            <Skeleton className="h-48" />
            <Skeleton className="h-48" />
          </div>
          <Skeleton className="h-32 w-full" />
        </div>
      )}

      {!loading && result && <DiffView data={result} />}

      {!loading && !result && (
        <EmptyState
          icon={GitCompareArrows}
          title="Run a research diff"
          description="Pick the older and newer documents above, then Run Diff to see what changed."
        />
      )}
    </div>
  );
}
