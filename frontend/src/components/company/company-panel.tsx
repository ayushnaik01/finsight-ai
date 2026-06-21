import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import type { CompanyResponse } from "@/lib/types";
import { CompanyHeader } from "./company-header";
import { MetricsGrid } from "./metrics-grid";
import { RangeBar } from "./range-bar";

export function CompanyPanel({
  company,
  headerActions,
}: {
  company: CompanyResponse;
  headerActions?: React.ReactNode;
}) {
  const m = company.metrics;
  return (
    <div className="space-y-5">
      <Card>
        <CardContent className="p-5">
          <CompanyHeader company={company} actions={headerActions} />
        </CardContent>
      </Card>

      <MetricsGrid company={company} />

      <RangeBar
        low={m.week52_low}
        high={m.week52_high}
        current={m.current_price}
        currency={company.currency}
      />

      {company.summary && (
        <Card>
          <CardHeader>
            <CardTitle>Business Summary</CardTitle>
          </CardHeader>
          <CardContent>
            <p className="text-sm leading-relaxed text-muted">{company.summary}</p>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
