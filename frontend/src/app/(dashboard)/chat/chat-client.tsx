"use client";

import { MessagesSquare, Plus, Send } from "lucide-react";
import Link from "next/link";
import { useSearchParams } from "next/navigation";
import { useCallback, useEffect, useRef, useState } from "react";
import { toast } from "sonner";
import { MessageBubble } from "@/components/chat/message-bubble";
import { EmptyState } from "@/components/empty-state";
import { PageHeader } from "@/components/page-header";
import { Button } from "@/components/ui/button";
import { Spinner } from "@/components/ui/spinner";
import { Textarea } from "@/components/ui/textarea";
import { api, ApiError } from "@/lib/api";
import type { ChatMessageItem, DocumentResponse } from "@/lib/types";

const SUGGESTIONS = [
  "Summarize the management discussion.",
  "What are the major risks?",
  "What changed compared to last year?",
  "Does management mention competition?",
  "Explain the revenue growth drivers.",
];

export default function ChatClient() {
  const params = useSearchParams();
  const [docs, setDocs] = useState<DocumentResponse[] | null>(null);
  const [docId, setDocId] = useState("");
  const [messages, setMessages] = useState<ChatMessageItem[]>([]);
  const [sessionId, setSessionId] = useState<string | null>(null);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const bottomRef = useRef<HTMLDivElement>(null);

  // Load ready documents and preselect.
  useEffect(() => {
    api
      .listDocuments()
      .then((r) => {
        const ready = r.documents.filter((d) => d.status === "ready");
        setDocs(ready);
        const requested = params.get("doc");
        const initial = ready.find((d) => d.id === requested)?.id || ready[0]?.id || "";
        setDocId(initial);
      })
      .catch((err) => {
        toast.error(err instanceof Error ? err.message : "Failed to load documents.");
        setDocs([]);
      });
  }, [params]);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, sending]);

  function resetChat() {
    setMessages([]);
    setSessionId(null);
  }

  const send = useCallback(
    async (text: string) => {
      const message = text.trim();
      if (!message) return;
      if (!docId) {
        toast.error("Select a document first.");
        return;
      }
      setInput("");
      setMessages((prev) => [
        ...prev,
        { id: crypto.randomUUID(), role: "user", content: message, citations: [], created_at: null },
      ]);
      setSending(true);
      try {
        const res = await api.chat({ message, document_id: docId, session_id: sessionId });
        setSessionId(res.session_id);
        setMessages((prev) => [
          ...prev,
          {
            id: crypto.randomUUID(),
            role: "assistant",
            content: res.answer,
            citations: res.citations,
            created_at: null,
          },
        ]);
      } catch (err) {
        const msg = err instanceof ApiError ? err.message : "Chat failed.";
        toast.error(msg);
        setMessages((prev) => [
          ...prev,
          {
            id: crypto.randomUUID(),
            role: "assistant",
            content: `⚠️ ${msg}`,
            citations: [],
            created_at: null,
          },
        ]);
      } finally {
        setSending(false);
      }
    },
    [docId, sessionId],
  );

  if (docs && docs.length === 0) {
    return (
      <div>
        <PageHeader title="Research Chat" description="Ask questions and get answers cited to the document." />
        <EmptyState
          icon={MessagesSquare}
          title="No processed documents yet"
          description="Upload a PDF and wait for it to finish processing, then come back to chat with it."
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
        title="Research Chat"
        description="Ask questions and get answers grounded in your document, with page citations."
      >
        <Button variant="secondary" size="sm" onClick={resetChat} disabled={messages.length === 0}>
          <Plus className="size-4" /> New chat
        </Button>
      </PageHeader>

      <div className="mb-4 max-w-md">
        <select
          value={docId}
          onChange={(e) => {
            setDocId(e.target.value);
            resetChat();
          }}
          className="h-9 w-full rounded-md border border-border bg-surface-2 px-3 text-sm text-foreground focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring/40"
        >
          {!docs && <option>Loading…</option>}
          {docs?.map((d) => (
            <option key={d.id} value={d.id}>
              {d.file_name}
              {d.fiscal_year ? ` · ${d.fiscal_year}` : ""}
            </option>
          ))}
        </select>
      </div>

      <div className="flex h-[calc(100vh-19rem)] min-h-[420px] flex-col rounded-xl border border-border bg-background">
        <div className="flex-1 space-y-4 overflow-y-auto p-4">
          {messages.length === 0 && (
            <div className="flex h-full flex-col items-center justify-center gap-5 text-center">
              <div className="flex size-12 items-center justify-center rounded-full bg-surface-2">
                <MessagesSquare className="size-6 text-faint" />
              </div>
              <div>
                <p className="text-sm font-medium">Ask anything about this document</p>
                <p className="mt-1 text-sm text-muted">Answers are grounded in the text and cite pages.</p>
              </div>
              <div className="flex max-w-lg flex-wrap justify-center gap-2">
                {SUGGESTIONS.map((s) => (
                  <button
                    key={s}
                    onClick={() => send(s)}
                    className="rounded-full border border-border bg-surface px-3 py-1.5 text-xs text-muted transition-colors hover:bg-surface-2 hover:text-foreground"
                  >
                    {s}
                  </button>
                ))}
              </div>
            </div>
          )}

          {messages.map((m) => (
            <MessageBubble key={m.id} message={m} />
          ))}

          {sending && (
            <div className="flex items-center gap-2 text-sm text-muted">
              <Spinner /> Analyzing the document…
            </div>
          )}
          <div ref={bottomRef} />
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            send(input);
          }}
          className="flex items-end gap-2 border-t border-border p-3"
        >
          <Textarea
            value={input}
            onChange={(e) => setInput(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && !e.shiftKey) {
                e.preventDefault();
                send(input);
              }
            }}
            placeholder="Ask a question… (Enter to send, Shift+Enter for a new line)"
            className="max-h-32 min-h-[44px] flex-1 resize-none"
            rows={1}
          />
          <Button type="submit" size="icon" disabled={sending || !input.trim()}>
            <Send className="size-4" />
          </Button>
        </form>
      </div>
    </div>
  );
}
