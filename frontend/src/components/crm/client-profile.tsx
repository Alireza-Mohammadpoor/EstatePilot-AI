"use client";

import { PageHeader } from "@/components/shared/page-header";
import { ErrorState, LoadingState } from "@/components/shared/states";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useApiQuery } from "@/hooks/use-api-query";
import { enumLabel } from "@/lib/i18n";
import { formatDate, formatMoney } from "@/lib/utils/format";
import type { ClientProfile as Profile } from "@/types/api";

function Section({ title, items }: { title: string; items: { id: string; text: string }[] }) {
  return (
    <Card>
      <CardHeader><CardTitle>{title}</CardTitle></CardHeader>
      <CardContent>
        {items.length ? (
          <ul className="space-y-2 text-sm">{items.map((i) => <li key={i.id}>{i.text}</li>)}</ul>
        ) : <p className="text-sm text-muted-foreground">موردی ثبت نشده</p>}
      </CardContent>
    </Card>
  );
}

export function ClientProfile({ clientId }: { clientId: string }) {
  const { data, error, isPending, refetch } = useApiQuery<Profile>(`crm/clients/${encodeURIComponent(clientId)}/profile`);
  if (isPending) return <LoadingState />;
  if (error) return <ErrorState error={error} onRetry={() => void refetch()} />;
  const { client } = data;
  return (
    <>
      <PageHeader title={client.full_name} description={client.phone ?? undefined} />
      <div className="grid gap-4 lg:grid-cols-2">
        <Section title="نیازمندی‌ها" items={data.requirements.map((r) => ({
          id: r.id,
          text: `${enumLabel(r.listing_type)}، سقف ${formatMoney(r.listing_type === "sale" ? r.max_price : r.max_monthly_rent, r.currency)}`,
        }))} />
        <Section title="سرنخ‌ها" items={data.leads.map((l) => ({ id: l.id, text: `${enumLabel(l.stage)}، ${enumLabel(l.source)}` }))} />
        <Section title="سابقه تعامل" items={data.activities.map((a) => ({
          id: a.id, text: `${formatDate(a.occurred_at)}، ${enumLabel(a.type)}: ${a.subject ?? a.body ?? ""}`,
        }))} />
        <Section title="وظایف باز" items={data.open_tasks.map((task) => ({ id: task.id, text: `${task.title} (${formatDate(task.due_at)})` }))} />
      </div>
    </>
  );
}
