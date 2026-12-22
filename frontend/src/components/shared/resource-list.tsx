"use client";

import { useState } from "react";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import type { Resource } from "@/features/resources";
import { useApiQuery } from "@/hooks/use-api-query";
import { enumLabel, t } from "@/lib/i18n";
import { formatNumber } from "@/lib/utils/format";
import type { Page, Row } from "@/types/api";
import { DataTable } from "./data-table";
import { PageHeader } from "./page-header";
import { EmptyState, ErrorState, LoadingState } from "./states";

const LIMIT = 25;

export function ResourceList({ title, resource, rowHref }: { title: string; resource: Resource; rowHref?: (row: Row) => string }) {
  const [offset, setOffset] = useState(0);
  const [params, setParams] = useState<Record<string, string>>({});
  const query = new URLSearchParams({ limit: String(LIMIT), offset: String(offset) });
  Object.entries(params).forEach(([key, value]) => value && query.set(key, value));
  const { data, error, isPending, refetch } = useApiQuery<Page<Row>>(`${resource.endpoint}?${query}`);

  const update = (key: string, value: string) => {
    setOffset(0);
    setParams((current) => ({ ...current, [key]: value }));
  };

  return (
    <>
      <PageHeader title={title} />
      {(resource.searchable || resource.filters) && (
        <div className="mb-4 flex flex-wrap gap-3">
          {resource.searchable && (
            <Input className="max-w-xs" aria-label="جستجو" placeholder="جستجو" onChange={(e) => update("q", e.target.value)} />
          )}
          {resource.filters?.map((filter) => (
            <select key={filter.param} aria-label={filter.label} className="h-10 rounded-md border border-input bg-card px-3 text-sm"
              value={params[filter.param] ?? ""} onChange={(e) => update(filter.param, e.target.value)}>
              <option value="">{filter.label}: همه</option>
              {filter.options.map((o) => <option key={o} value={o}>{enumLabel(o)}</option>)}
            </select>
          ))}
        </div>
      )}
      {isPending ? <LoadingState /> : error ? <ErrorState error={error} onRetry={() => void refetch()} /> : data.items.length === 0 ? <EmptyState /> : (
        <>
          <DataTable columns={resource.columns} rows={data.items} rowHref={rowHref} />
          <div className="mt-3 flex items-center justify-between text-sm">
            <span className="text-muted-foreground">مجموع: {formatNumber(data.total)}</span>
            <div className="flex gap-2">
              <Button size="sm" variant="outline" disabled={offset === 0} onClick={() => setOffset(offset - LIMIT)}>{t.actions.previous}</Button>
              <Button size="sm" variant="outline" disabled={offset + LIMIT >= data.total} onClick={() => setOffset(offset + LIMIT)}>{t.actions.next}</Button>
            </div>
          </div>
        </>
      )}
    </>
  );
}
