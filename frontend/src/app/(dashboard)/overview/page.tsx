import { Suspense } from "react";
import OverviewClient from "./overview-client";

export const metadata = { title: "Overview — FinSight AI" };

export default function OverviewPage() {
  return (
    <Suspense fallback={null}>
      <OverviewClient />
    </Suspense>
  );
}
