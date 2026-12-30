import Link from "next/link";
import { ArrowRight, UserPlus } from "lucide-react";
import { ClientCreateForm } from "@/components/crm/client-create-form";

export default function NewClientPage() {
  return (
    <main dir="rtl" className="mx-auto max-w-4xl space-y-6">
      <Link href="/crm" className="inline-flex items-center gap-2 text-sm text-slate-500 hover:text-slate-900">
        <ArrowRight className="h-4 w-4" />
        بازگشت به مشتریان
      </Link>

      <section className="rounded-3xl bg-gradient-to-l from-slate-950 to-teal-950 p-7 text-white">
        <div className="flex items-center gap-3">
          <UserPlus className="h-8 w-8 text-teal-300" />
          <div>
            <h1 className="text-2xl font-bold">ثبت مشتری جدید</h1>
            <p className="mt-2 text-sm text-slate-300">
              اطلاعات مشتری را وارد کنید تا پرونده او در سیستم ایجاد شود.
            </p>
          </div>
        </div>
      </section>

      <section className="rounded-2xl border border-slate-200 bg-white p-6 shadow-sm sm:p-8">
        <ClientCreateForm />
      </section>
    </main>
  );
}
