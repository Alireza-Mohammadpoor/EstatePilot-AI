"use client";

import { useEffect, useMemo, useState } from "react";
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

interface ResourceListProps {
  title: string;
  resource: Resource;
  rowHref?: (row: Row) => string;
  showHeader?: boolean;
}

export function ResourceList({
  title,
  resource,
  rowHref,
  showHeader = true,
}: ResourceListProps) {
  const [offset, setOffset] = useState(0);
  const [params, setParams] = useState<Record<string, string>>({});
  const [search, setSearch] = useState("");
  const [debouncedSearch, setDebouncedSearch] = useState("");

  useEffect(() => {
    const timeout = window.setTimeout(() => {
      setDebouncedSearch(search.trim());
      setOffset(0);
    }, 350);

    return () => window.clearTimeout(timeout);
  }, [search]);

  const queryPath = useMemo(() => {
    const query = new URLSearchParams({
      limit: String(LIMIT),
      offset: String(offset),
    });

    Object.entries(params).forEach(([key, value]) => {
      if (value) query.set(key, value);
    });

    if (debouncedSearch) query.set("q", debouncedSearch);

    return `${resource.endpoint}?${query.toString()}`;
  }, [offset, params, debouncedSearch, resource.endpoint]);

  const {
    data,
    error,
    isPending,
    refetch,
  } = useApiQuery<Page<Row>>(queryPath);

  const updateFilter = (key: string, value: string) => {
    setOffset(0);
    setParams((current) => ({
      ...current,
      [key]: value,
    }));
  };

  const clearFilters = () => {
    setSearch("");
    setDebouncedSearch("");
    setParams({});
    setOffset(0);
  };

  const hasActiveFilters =
    search.trim().length > 0 ||
    Object.values(params).some(Boolean);

  return (
    <section className="space-y-4">
      {showHeader && <PageHeader title={title} />}

      {(resource.searchable || (resource.filters?.length ?? 0) > 0) && (
        <div className="flex flex-wrap items-center gap-3 rounded-xl border bg-card p-3">
          {resource.searchable && (
            <div className="w-full max-w-sm">
              <Input
                aria-label="جستجو"
                placeholder="جستجو در اطلاعات..."
                value={search}
                onChange={(event) => setSearch(event.target.value)}
              />
            </div>
          )}

          {resource.filters?.map((filter) => (
            <select
              key={filter.param}
              aria-label={filter.label}
              className="h-10 min-w-36 rounded-md border border-input bg-card px-3 text-sm outline-none focus:ring-2 focus:ring-ring"
              value={params[filter.param] ?? ""}
              onChange={(event) =>
                updateFilter(filter.param, event.target.value)
              }
            >
              <option value="">{filter.label}: همه</option>
              {filter.options.map((option) => (
                <option key={option} value={option}>
                  {enumLabel(option)}
                </option>
              ))}
            </select>
          ))}

          {hasActiveFilters && (
            <Button
              type="button"
              size="sm"
              variant="ghost"
              onClick={clearFilters}
            >
              پاک‌کردن فیلترها
            </Button>
          )}
        </div>
      )}

      {isPending ? (
        <LoadingState />
      ) : error ? (
        <ErrorState
          error={error}
          onRetry={() => void refetch()}
        />
      ) : !data ? (
        <EmptyState />
      ) : (
        <>
          {data.items.length === 0 ? (
            <EmptyState
              message={
                hasActiveFilters
                  ? "موردی با فیلترهای انتخاب‌شده پیدا نشد."
                  : undefined
              }
            />
          ) : (
            <DataTable
              columns={resource.columns}
              rows={data.items}
              rowHref={rowHref}
            />
          )}

          <div className="flex flex-wrap items-center justify-between gap-3 border-t pt-4 text-sm">
            <span className="text-muted-foreground">
              مجموع: {formatNumber(data.total)}
              {" · "}
              نمایش {formatNumber(data.items.length)} مورد
            </span>

            <div className="flex gap-2">
              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={offset === 0}
                onClick={() => setOffset((current) => Math.max(0, current - LIMIT))}
              >
                {t.actions.previous}
              </Button>

              <Button
                type="button"
                size="sm"
                variant="outline"
                disabled={offset + LIMIT >= data.total}
                onClick={() => setOffset((current) => current + LIMIT)}
              >
                {t.actions.next}
              </Button>
            </div>
          </div>
        </>
      )}
    </section>
  );
}
