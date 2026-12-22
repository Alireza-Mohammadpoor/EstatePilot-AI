import { PageHeader } from "./page-header";

/** Honest placeholder for screens that are not built yet. */
export function PlannedModule({ title, planned }: { title: string; planned: string[] }) {
  return (
    <>
      <PageHeader title={title} description="این بخش هنوز پیاده‌سازی نشده است." />
      <div className="max-w-xl rounded-lg border bg-card p-5">
        <h2 className="mb-2 font-semibold">قابلیت‌های برنامه‌ریزی‌شده</h2>
        <ul className="list-inside list-disc space-y-1 text-sm">
          {planned.map((item) => <li key={item}>{item}</li>)}
        </ul>
      </div>
    </>
  );
}
