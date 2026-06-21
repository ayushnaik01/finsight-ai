import { cn } from "@/lib/utils";

export function MetricCard({
  label,
  value,
  sub,
  accent = "default",
}: {
  label: string;
  value: React.ReactNode;
  sub?: React.ReactNode;
  accent?: "default" | "positive" | "negative" | "warning";
}) {
  return (
    <div className="rounded-lg border border-border bg-surface p-4">
      <p className="label-caps">{label}</p>
      <p
        className={cn(
          "mt-1.5 text-numeric text-lg font-semibold",
          accent === "positive" && "text-positive",
          accent === "negative" && "text-negative",
          accent === "warning" && "text-warning",
        )}
      >
        {value}
      </p>
      {sub && <p className="mt-0.5 text-xs text-muted">{sub}</p>}
    </div>
  );
}
