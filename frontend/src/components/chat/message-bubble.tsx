import { Badge } from "@/components/ui/badge";
import type { ChatMessageItem } from "@/lib/types";
import { cn } from "@/lib/utils";

export function MessageBubble({ message }: { message: ChatMessageItem }) {
  const isUser = message.role === "user";
  return (
    <div className={cn("flex", isUser ? "justify-end" : "justify-start")}>
      <div
        className={cn(
          "max-w-[85%] rounded-xl px-4 py-3 text-sm leading-relaxed",
          isUser ? "bg-surface-2 text-foreground" : "border border-border bg-surface",
        )}
      >
        <p className="whitespace-pre-wrap">{message.content}</p>

        {!isUser && message.citations?.length > 0 && (
          <div className="mt-3 space-y-1.5 border-t border-border pt-3">
            <p className="label-caps">Sources</p>
            {message.citations.map((c, i) => (
              <div key={i} className="flex gap-2 text-xs text-muted">
                <Badge variant="outline" className="h-fit shrink-0">
                  {c.page_number != null ? `p.${c.page_number}` : "—"}
                </Badge>
                <span className="line-clamp-2">{c.snippet}</span>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
