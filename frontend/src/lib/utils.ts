import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

/** Merge Tailwind classes with conflict resolution (shadcn convention). */
export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

/** Tailwind text color for a signed value (positive emerald / negative red). */
export function signColor(v?: number | null): string {
  if (v === null || v === undefined || Number.isNaN(v) || v === 0) return "text-muted";
  return v > 0 ? "text-positive" : "text-negative";
}
