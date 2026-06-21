import { Badge } from "@/components/ui/badge";
import { Spinner } from "@/components/ui/spinner";
import type { DocStatus } from "@/lib/types";

export function DocStatusBadge({ status }: { status: DocStatus }) {
  if (status === "ready") return <Badge variant="positive">Ready</Badge>;
  if (status === "failed") return <Badge variant="negative">Failed</Badge>;
  if (status === "processing")
    return (
      <Badge variant="warning">
        <Spinner className="size-3" /> Processing
      </Badge>
    );
  return <Badge>Pending</Badge>;
}
