"use client";

import { PageHeader } from "@/components/shared/page-header";
import { EmptyState, ErrorState, LoadingState } from "@/components/shared/states";
import { Card, CardContent } from "@/components/ui/card";
import { useApiQuery } from "@/hooks/use-api-query";
import { enumLabel, t } from "@/lib/i18n";
import { formatMoney, formatNumber } from "@/lib/utils/format";
import type { Lead, Page } from "@/types/api";

const STAGES = ["new", "contacted", "qualified", "viewing_scheduled", "negotiation", "won", "lost"];

export function LeadPipeline() {
  const { data, error, isPending, refetch } = useApiQuery<Page<Lead>>("leads?limit=100");
  return (
    <>
      <PageHeader title={t.nav.leads} description="صد سرنخ آخر بر اساس مرحله" />
      {isPending ? <LoadingState /> : error ? <ErrorState error={error} onRetry={() => void refetch()} /> : data.items.length === 0 ? <EmptyState /> : (
        <div className="flex gap-3 overflow-x-auto pb-3">
          {STAGES.map((stage) => {
            const leads = data.items.filter((l) => l.stage === stage);
            return (
              <section key={stage} className="w-60 shrink-0 rounded-lg bg-muted p-2">
                <h2 className="mb-2 px-1 text-sm font-semibold">{enumLabel(stage)} ({formatNumber(leads.length)})</h2>
                <div className="space-y-2">
                  {leads.map((lead) => (
                    <Card key={lead.id}>
                      <CardContent className="space-y-1 p-3 text-sm">
                        <p>منبع: {enumLabel(lead.source)}</p>
                        <p>بودجه: {formatMoney(lead.budget_max, lead.currency)}</p>
                        {lead.qualification_score != null && <p>امتیاز: {formatNumber(lead.qualification_score)}</p>}
                      </CardContent>
                    </Card>
                  ))}
                </div>
              </section>
            );
          })}
        </div>
      )}
    </>
  );
}
