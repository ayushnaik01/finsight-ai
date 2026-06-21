"use client";

import { FileText, MessagesSquare, Trash2 } from "lucide-react";
import Link from "next/link";
import { useCallback, useEffect, useState } from "react";
import { toast } from "sonner";
import { DocStatusBadge } from "@/components/documents/doc-status-badge";
import { DOC_TYPE_LABEL } from "@/components/documents/doc-types";
import { UploadCard } from "@/components/documents/upload-card";
import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Skeleton } from "@/components/ui/skeleton";
import { api } from "@/lib/api";
import { fmtDate } from "@/lib/format";
import type { DocumentResponse } from "@/lib/types";

function DocRow({
  doc,
  onDelete,
}: {
  doc: DocumentResponse;
  onDelete: (id: string) => void;
}) {
  const meta = [
    DOC_TYPE_LABEL[doc.doc_type] || doc.doc_type,
    doc.ticker,
    doc.fiscal_year,
    doc.status === "ready" ? `${doc.num_pages} pages · ${doc.num_chunks} chunks` : null,
    fmtDate(doc.created_at),
  ]
    .filter(Boolean)
    .join(" · ");

  return (
    <Card className="flex items-center justify-between gap-3 p-4">
      <div className="flex min-w-0 items-start gap-3">
        <div className="mt-0.5 flex size-9 shrink-0 items-center justify-center rounded-md bg-surface-2">
          <FileText className="size-4 text-faint" />
        </div>
        <div className="min-w-0">
          <p className="truncate text-sm font-medium">{doc.file_name}</p>
          <p className="mt-0.5 text-xs text-muted">{meta}</p>
          {doc.status === "failed" && doc.error && (
            <p className="mt-1 text-xs text-negative">{doc.error}</p>
          )}
        </div>
      </div>
      <div className="flex shrink-0 items-center gap-2">
        <DocStatusBadge status={doc.status} />
        {doc.status === "ready" && (
          <Link href={`/chat?doc=${doc.id}`}>
            <Button size="sm" variant="secondary">
              <MessagesSquare className="size-4" />
              <span className="hidden sm:inline">Chat</span>
            </Button>
          </Link>
        )}
        <Button size="icon" variant="ghost" onClick={() => onDelete(doc.id)} aria-label="Delete document">
          <Trash2 className="size-4" />
        </Button>
      </div>
    </Card>
  );
}

export default function DocumentsClient() {
  const [docs, setDocs] = useState<DocumentResponse[] | null>(null);

  const load = useCallback(async () => {
    try {
      const r = await api.listDocuments();
      setDocs(r.documents);
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Failed to load documents.");
      setDocs([]);
    }
  }, []);

  useEffect(() => {
    load();
  }, [load]);

  // Poll while anything is still processing.
  useEffect(() => {
    if (!docs) return;
    const pending = docs.some((d) => d.status === "processing" || d.status === "pending");
    if (!pending) return;
    const id = setInterval(load, 4000);
    return () => clearInterval(id);
  }, [docs, load]);

  async function remove(id: string) {
    if (!confirm("Delete this document? This removes its embeddings and any chat history.")) return;
    try {
      await api.deleteDocument(id);
      setDocs((prev) => (prev || []).filter((d) => d.id !== id));
      toast("Document deleted");
    } catch (err) {
      toast.error(err instanceof Error ? err.message : "Delete failed.");
    }
  }

  return (
    <div>
      <PageHeader
        title="Documents"
        description="Upload annual reports, presentations, or transcripts to chat with them and run research diffs."
      />

      <div className="grid gap-6 lg:grid-cols-5">
        <div className="lg:col-span-2">
          <UploadCard onUploaded={(doc) => setDocs((prev) => [doc, ...(prev || [])])} />
        </div>
        <div className="space-y-3 lg:col-span-3">
          {docs === null && (
            <>
              <Skeleton className="h-[68px]" />
              <Skeleton className="h-[68px]" />
            </>
          )}
          {docs && docs.length === 0 && (
            <EmptyState
              icon={FileText}
              title="No documents yet"
              description="Upload a PDF on the left. Processing (text extraction + embeddings) runs in the background."
            />
          )}
          {docs?.map((d) => (
            <DocRow key={d.id} doc={d} onDelete={remove} />
          ))}
        </div>
      </div>
    </div>
  );
}
