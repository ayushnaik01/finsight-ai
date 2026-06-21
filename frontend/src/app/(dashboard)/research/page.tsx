import { Suspense } from "react";
import ResearchClient from "./research-client";

export const metadata = { title: "Research — FinSight AI" };

export default function ResearchPage() {
  return (
    <Suspense fallback={null}>
      <ResearchClient />
    </Suspense>
  );
}
