import { cn } from "@/lib/utils";

/** FinSight AI wordmark — minimal ascending-bars mark + monospace-ish wordmark. */
export function Logo({ className, showText = true }: { className?: string; showText?: boolean }) {
  return (
    <div className={cn("flex items-center gap-2.5", className)}>
      <svg width="26" height="26" viewBox="0 0 28 28" fill="none" aria-hidden>
        <rect width="28" height="28" rx="7" fill="#10b981" fillOpacity="0.12" />
        <rect x="6.5" y="15" width="3" height="6.5" rx="1.2" fill="#10b981" />
        <rect x="12.5" y="10" width="3" height="11.5" rx="1.2" fill="#10b981" />
        <rect x="18.5" y="6" width="3" height="15.5" rx="1.2" fill="#34d399" />
      </svg>
      {showText && (
        <span className="text-[15px] font-semibold tracking-tight">
          FinSight <span className="text-positive">AI</span>
        </span>
      )}
    </div>
  );
}
