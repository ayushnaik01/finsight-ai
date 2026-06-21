import { Suspense } from "react";
import CompareClient from "./compare-client";

export const metadata = { title: "Compare — FinSight AI" };

export default function ComparePage() {
  return (
    <Suspense fallback={null}>
      <CompareClient />
    </Suspense>
  );
}
