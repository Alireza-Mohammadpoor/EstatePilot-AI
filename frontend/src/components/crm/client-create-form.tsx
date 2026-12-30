"use client";

import { useState } from "react";
import { useMutation } from "@tanstack/react-query";
import { useRouter } from "next/navigation";
import { api } from "@/lib/api/client";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import type { Client } from "@/types/api";

const clientTypes = [
  ["buyer", "خریدار"],
  ["seller", "فروشنده"],
  ["tenant", "مستأجر"],
  ["landlord", "موجر"],
];

const sources = [
  ["telegram", "تلگرام"],
  ["instagram", "اینستاگرام"],
  ["divar", "دیوار"],
  ["sheypoor", "شیپور"],
  ["website", "وب‌سایت"],
  ["phone", "تماس تلفنی"],
  ["referral", "معرفی"],
  ["walk_in", "مراجعه حضوری"],
  ["other", "سایر"],
];

export function ClientCreateForm() {
  const router = useRouter();
  const [types, setTypes] = useState<string[]>([]);
  const [errorMessage, setErrorMessage] = useState("");

  const mutation = useMutation({
    mutationFn: (payload: Record<string, unknown>) =>
      api<Client>("clients", {
        method: "POST",
        body: JSON.stringify(payload),
      }),
    onSuccess: () => router.push("/crm"),
    onError: (error: Error) => setErrorMessage(error.message),
  });

  function submit(event: React.FormEvent<HTMLFormElement>) {
    event.preventDefault();
    setErrorMessage("");

    const form = new FormData(event.currentTarget);

    mutation.mutate({
      full_name: String(form.get("full_name") || "").trim(),
      phone: String(form.get("phone") || "").trim() || null,
      email: String(form.get("email") || "").trim() || null,
      client_types: types,
      preferred_language: "fa",
      source: String(form.get("source") || "") || null,
      notes: String(form.get("notes") || "").trim() || null,
    });
  }

  return (
    <form onSubmit={submit} dir="rtl" className="space-y-6">
      <div className="grid gap-5 sm:grid-cols-2">
        <div>
          <label className="mb-2 block text-sm font-medium">نام و نام خانوادگی *</label>
          <Input name="full_name" required minLength={2} maxLength={200} placeholder="مثلاً علی رضایی" />
        </div>

        <div>
          <label className="mb-2 block text-sm font-medium">شماره تماس</label>
          <Input name="phone" type="tel" placeholder="+989121234567" dir="ltr" />
        </div>

        <div>
          <label className="mb-2 block text-sm font-medium">ایمیل</label>
          <Input name="email" type="email" placeholder="name@example.com" dir="ltr" />
        </div>

        <div>
          <label className="mb-2 block text-sm font-medium">نحوه آشنایی</label>
          <select name="source" defaultValue="" className="h-10 w-full rounded-md border border-input bg-card px-3 text-sm">
            <option value="">انتخاب کنید</option>
            {sources.map(([value, label]) => (
              <option key={value} value={value}>{label}</option>
            ))}
          </select>
        </div>
      </div>

      <div>
        <label className="mb-3 block text-sm font-medium">نوع مشتری</label>
        <div className="flex flex-wrap gap-3">
          {clientTypes.map(([value, label]) => (
            <label key={value} className="flex cursor-pointer items-center gap-2 rounded-xl border border-slate-200 px-4 py-3 text-sm">
              <input
                type="checkbox"
                checked={types.includes(value)}
                onChange={(event) =>
                  setTypes((current) =>
                    event.target.checked
                      ? [...current, value]
                      : current.filter((item) => item !== value)
                  )
                }
              />
              {label}
            </label>
          ))}
        </div>
      </div>

      <div>
        <label className="mb-2 block text-sm font-medium">یادداشت‌ها</label>
        <textarea
          name="notes"
          rows={4}
          maxLength={5000}
          placeholder="توضیحات یا نکات مهم درباره مشتری..."
          className="w-full rounded-xl border border-input bg-card p-3 text-sm outline-none focus:ring-2 focus:ring-ring"
        />
      </div>

      {errorMessage && (
        <p role="alert" className="rounded-lg bg-red-50 p-3 text-sm text-red-700">
          ثبت مشتری ناموفق بود: {errorMessage}
        </p>
      )}

      <div className="flex flex-wrap gap-3">
        <Button type="submit" disabled={mutation.isPending}>
          {mutation.isPending ? "در حال ثبت..." : "ثبت مشتری"}
        </Button>
        <Button type="button" variant="outline" onClick={() => router.push("/crm")}>
          انصراف
        </Button>
      </div>
    </form>
  );
}
