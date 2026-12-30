"use client";

import {
  Building2,
  CalendarDays,
  Handshake,
  MessageCircleQuestion,
  Target,
  Clock3,
  ArrowLeft,
} from "lucide-react";
import Link from "next/link";

import { ErrorState, LoadingState } from "@/components/shared/states";
import { Card, CardContent } from "@/components/ui/card";
import { useApiQuery } from "@/hooks/use-api-query";
import { formatNumber } from "@/lib/utils/format";
import type { DashboardSummary } from "@/types/api";

const metrics = [
  {
    key: "available_properties",
    label: "ملک‌های موجود",
    description: "ملک‌های آماده ارائه به مشتری",
    icon: Building2,
    href: "/properties",
    color: "text-blue-600",
    background: "bg-blue-50",
  },
  {
    key: "open_leads",
    label: "سرنخ‌های باز",
    description: "فرصت‌های در حال پیگیری",
    icon: Target,
    href: "/leads",
    color: "text-violet-600",
    background: "bg-violet-50",
  },
  {
    key: "active_deals",
    label: "معاملات فعال",
    description: "معاملات در جریان دفتر",
    icon: Handshake,
    href: "/deals",
    color: "text-emerald-600",
    background: "bg-emerald-50",
  },
  {
    key: "overdue_tasks",
    label: "وظایف عقب‌افتاده",
    description: "کارهایی که نیاز به رسیدگی دارند",
    icon: Clock3,
    href: "/tasks",
    color: "text-rose-600",
    background: "bg-rose-50",
  },
  {
    key: "viewings_next_7_days",
    label: "بازدیدهای پیش رو",
    description: "برنامه بازدید در هفت روز آینده",
    icon: CalendarDays,
    href: "/calendar",
    color: "text-amber-600",
    background: "bg-amber-50",
  },
  {
    key: "open_pending_questions",
    label: "پرسش‌های منتظر مدیر",
    description: "درخواست‌های نیازمند پاسخ انسانی",
    icon: MessageCircleQuestion,
    href: "/conversations",
    color: "text-cyan-700",
    background: "bg-cyan-50",
  },
] as const;

export function SummaryCards() {
  const { data, error, isPending, refetch } =
    useApiQuery<DashboardSummary>("dashboard/summary");

  if (isPending) {
    return <LoadingState rows={6} />;
  }

  if (error || !data) {
    return (
      <ErrorState
        error={error}
        onRetry={() => void refetch()}
      />
    );
  }

  return (
    <section aria-label="خلاصه عملکرد دفتر" className="space-y-5">
      <div className="flex flex-col gap-1">
        <h2 className="text-lg font-bold text-slate-800">
          نمای کلی دفتر
        </h2>
        <p className="text-sm text-slate-500">
          وضعیت فعلی املاک، مشتریان و فعالیت‌های مجموعه
        </p>
      </div>

      <div className="grid gap-4 sm:grid-cols-2 xl:grid-cols-3">
        {metrics.map((metric) => {
          const Icon = metric.icon;
          const value = data[metric.key];

          return (
            <Link
              key={metric.key}
              href={metric.href}
              className="group block rounded-2xl outline-none focus-visible:ring-2 focus-visible:ring-teal-600"
            >
              <Card className="h-full overflow-hidden rounded-2xl border-slate-200/80 bg-white shadow-sm transition-all duration-200 group-hover:-translate-y-1 group-hover:border-teal-200 group-hover:shadow-lg">
                <CardContent className="p-5">
                  <div className="flex items-start justify-between gap-3">
                    <div className={`flex h-12 w-12 items-center justify-center rounded-xl ${metric.background}`}>
                      <Icon className={`h-6 w-6 ${metric.color}`} />
                    </div>

                    <ArrowLeft className="h-4 w-4 text-slate-300 transition-all group-hover:-translate-x-1 group-hover:text-teal-600" />
                  </div>

                  <div className="mt-6">
                    <p className="text-sm font-medium text-slate-500">
                      {metric.label}
                    </p>

                    <p
                      className="mt-2 text-3xl font-extrabold tracking-tight text-slate-900"
                      dir="ltr"
                    >
                      {formatNumber(value)}
                    </p>

                    <p className="mt-2 text-xs leading-6 text-slate-400">
                      {metric.description}
                    </p>
                  </div>
                </CardContent>
              </Card>
            </Link>
          );
        })}
      </div>
    </section>
  );
}
