"use client";

import {
  Contact,
  Users,
  ArrowLeft,
  ShieldCheck,
  Plus,
} from "lucide-react";
import Link from "next/link";
import { ResourceList } from "@/components/shared/resource-list";
import { resources } from "@/features/resources";

export default function Page() {
  return (
    <main dir="rtl" className="mx-auto max-w-[1600px] space-y-6">
      <section className="relative overflow-hidden rounded-3xl border border-slate-200 bg-gradient-to-l from-slate-950 via-slate-900 to-teal-950 p-6 text-white shadow-sm sm:p-8">
        <div className="pointer-events-none absolute -left-16 -top-20 h-64 w-64 rounded-full bg-teal-400/10 blur-3xl" />

        <div className="relative flex flex-col justify-between gap-6 sm:flex-row sm:items-center">
          <div className="max-w-2xl">
            <div className="mb-4 inline-flex items-center gap-2 rounded-full border border-white/15 bg-white/10 px-3 py-1.5 text-xs text-teal-100">
              <ShieldCheck className="h-4 w-4" />
              مدیریت ارتباط با مشتریان
            </div>

            <h1 className="text-2xl font-extrabold tracking-tight sm:text-3xl">
              مرکز مدیریت مشتریان
            </h1>

            <p className="mt-3 text-sm leading-7 text-slate-300 sm:text-base">
              اطلاعات مشتریان، سوابق ارتباط و نیازهای ملکی را از یک نقطه مدیریت و پیگیری کنید.
            </p>
          </div>

          <div className="flex h-16 w-16 shrink-0 items-center justify-center rounded-2xl border border-white/15 bg-white/10">
            <Contact className="h-8 w-8 text-teal-300" />
          </div>
        </div>
      </section>

      <section className="grid gap-4 sm:grid-cols-2">
        <div className="flex items-start gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="rounded-xl bg-teal-50 p-3 text-teal-700">
            <Users className="h-5 w-5" />
          </div>
          <div>
            <h2 className="font-bold text-slate-800">پرونده مشتریان</h2>
            <p className="mt-1 text-sm leading-6 text-slate-500">
              مشاهده اطلاعات تماس، نیازهای ملکی، سرنخ‌ها، فعالیت‌ها و وظایف هر مشتری.
            </p>
          </div>
        </div>

        <div className="flex items-start gap-4 rounded-2xl border border-slate-200 bg-white p-5 shadow-sm">
          <div className="rounded-xl bg-indigo-50 p-3 text-indigo-700">
            <ArrowLeft className="h-5 w-5" />
          </div>
          <div>
            <h2 className="font-bold text-slate-800">پیگیری ارتباطات</h2>
            <p className="mt-1 text-sm leading-6 text-slate-500">
              برای مشاهده جزئیات هر مشتری، روی نام او در فهرست زیر کلیک کنید.
            </p>
          </div>
        </div>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-4 shadow-sm sm:p-6">
        <div className="mb-5 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h2 className="text-lg font-bold text-slate-900">فهرست مشتریان</h2>
            <p className="mt-1 text-sm text-slate-500">
              جست‌وجو و مشاهده پرونده مشتریان ثبت‌شده در دفتر
            </p>
          </div>

          <div className="flex flex-wrap items-center gap-3">
            <span className="rounded-full bg-teal-50 px-3 py-1.5 text-xs font-medium text-teal-700">
              اطلاعات زنده از سامانه
            </span>

            <Link
              href="/crm/new"
              className="inline-flex h-10 items-center gap-2 rounded-lg bg-teal-700 px-4 text-sm font-medium text-white transition hover:bg-teal-800"
            >
              <Plus className="h-4 w-4" />
              ثبت مشتری جدید
            </Link>
          </div>
        </div>

        <ResourceList
          title="مشتریان"
          resource={resources.clients}
          rowHref={(row) => `/crm/${row.id}`}
        />
      </section>
    </main>
  );
}
