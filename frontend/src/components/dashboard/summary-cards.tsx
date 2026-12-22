"use client";

import { ErrorState, LoadingState } from "@/components/shared/states";
import { Card, CardContent } from "@/components/ui/card";
import { useApiQuery } from "@/hooks/use-api-query";
import { formatNumber } from "@/lib/utils/format";
import type { DashboardSummary } from "@/types/api";

const labels: Record<keyof DashboardSummary, string> = {
  available_properties: "ملک‌های موجود", open_leads: "سرنخ‌های باز", active_deals: "معاملات جاری",
  overdue_tasks: "وظایف عقب‌افتاده", viewings_next_7_days: "بازدیدهای هفت روز آینده", open_pending_questions: "پرسش‌های منتظر مدیر",
};

export function SummaryCards() {
  const { data, error, isPending, refetch } = useApiQuery<DashboardSummary>("dashboard/summary");
  if (isPending) return <LoadingState rows={3} />;
  if (error) return <ErrorState error={error} onRetry={() => void refetch()} />;
  return (
    <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
      {(Object.keys(labels) as (keyof DashboardSummary)[]).map((key) => (
        <Card key={key}>
          <CardContent className="flex items-center justify-between p-5">
            <span>{labels[key]}</span>
            <strong className="text-3xl">{formatNumber(data[key])}</strong>
          </CardContent>
        </Card>
      ))}
    </div>
  );
}
